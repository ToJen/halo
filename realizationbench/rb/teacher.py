"""Optional teacher paraphrasing of TRAIN rows through an OpenAI-compatible API (OpenRouter).

Not applied to the published data yet. Nothing here runs at import time and nothing calls the network
unless you run it without --dry-run and OPENROUTER_API_KEY is set.

    uv run python -m rb.teacher --dry-run                   # planned requests and estimated tokens, no network
    OPENROUTER_API_KEY=... uv run python -m rb.teacher      # writes data/train.paraphrased.jsonl

What it does
  - Rewrites only the surface text of source_title / source_description / source_body / user_note of
    train rows. dev, final_eval and seed rows are refused, always.
  - Every entity evidence span must survive verbatim; the gold output is kept unchanged and the new row must
    pass rb.validate with zero errors and warnings. Rows whose label depends on exact wording are skipped:
    injected instructions, contradictions, and rows with no text.
  - It also rejects a paraphrase that changes which fields are null, flips the note's plan/completion cue,
    adds a date or money expression, changes a field's length by more than 40%, adds a handle/email, or becomes a near
    duplicate of any dev, final_eval or seed row.
  - Up to MAX_RETRIES retries per row, each with a varied prompt that names the previous failure.
  - On-disk cache keyed by the sha256 of the request body (data/raw_teacher/cache/), so reruns resume for
    free; rows already in the output file are skipped.
  - A minimum interval between requests, and a hard spending cap (default $3) read from each response's
    usage (usage.cost when the provider returns it, otherwise tokens x conservative prices). A request
    whose worst case (token estimate, or the costliest call so far if higher) would cross the cap is never
    sent. The cap is client-side; also set a credit limit on the API key itself.
  - Lineage on every paraphrased row: teacher model, provider routing, prompt sha256, temperature, attempt,
    timestamp and the source row id.

The API key is read from the OPENROUTER_API_KEY environment variable only and is never printed or logged.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Protocol

from rb.dedup import NearDupIndex, input_hash, shingles
from rb.derive import parse_cost, parse_date
from rb.serialize import TEXT_FIELDS, normalize_input
from rb.validate import injected_spans, note_supports_completed, note_supports_plan, validate_output

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "qwen/qwen3-235b-a22b-2507"
PROVIDER = {"data_collection": "deny", "zdr": True, "ignore": ["nebius"]}
TEMPERATURE = 0.7
MAX_RETRIES = 2
DEFAULT_BUDGET_USD = 3.0
# Used only when a response carries no usage.cost; deliberately above typical list prices for this model.
PRICE_IN_PER_M = 0.20
PRICE_OUT_PER_M = 0.80
KEY_ENV = "OPENROUTER_API_KEY"
SKIP_AMBIGUITY = {"injected_instruction", "conflicting_evidence"}

SYSTEM = (
    "You rewrite the wording of short saved posts and personal notes for a synthetic dataset. Keep the language, "
    "meaning, tone and every fact. Copy each protected span exactly, character for character. Do not add or "
    "remove dates, prices, names, places, steps or claims. Keep the user's note in the first person with the same "
    "stance: a plan stays a plan, a hedge stays a hedge, a report of something done stays a report, and a note "
    "with no plan must not gain one. Keep every listed step. Return only JSON with the given fields."
)
RETRY_HINTS = [
    "",
    "Your previous rewrite was rejected ({reason}). Change fewer words this time and copy protected spans exactly.",
    "Your previous rewrites were rejected ({reason}). Make only light edits: reorder or swap a few ordinary words, "
    "nothing else.",
]


class Client(Protocol):
    def create(self, body: dict) -> dict: ...


class OpenRouterClient:
    """Minimal OpenAI-compatible chat completions client (stdlib only)."""

    def __init__(self, base_url: str = BASE_URL, timeout: float = 120.0):
        key = os.environ.get(KEY_ENV)
        if not key:
            raise RuntimeError(f"{KEY_ENV} is not set")
        self._key = key
        self.base_url, self.timeout = base_url.rstrip("/"), timeout

    def __repr__(self) -> str:  # never show the key
        return f"OpenRouterClient(base_url={self.base_url!r})"

    def create(self, body: dict) -> dict:
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Authorization": f"Bearer {self._key}", "Content-Type": "application/json",
                     "X-Title": "realizationbench"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # noqa: S310 (fixed https URL)
            return json.loads(resp.read().decode("utf-8"))


# --- requests -------------------------------------------------------------------------


def protected_spans(row: dict) -> dict[str, list[str]]:
    spans: dict[str, list[str]] = {}
    for ent in row["output"]["entities"].values():
        if ent is not None:
            spans.setdefault(ent["field"], []).append(ent["evidence"])
    return spans


def eligible(row: dict) -> bool:
    if row.get("split") != "train":
        return False
    norm = normalize_input(row["input"])
    return any(norm[f] for f in TEXT_FIELDS) and row["output"]["ambiguity"] not in SKIP_AMBIGUITY


def build_request(row: dict, attempt: int = 0, reason: str = "", model: str = DEFAULT_MODEL,
                  temperature: float = TEMPERATURE) -> dict:
    norm = normalize_input(row["input"])
    fields = {f: norm[f] for f in TEXT_FIELDS if norm[f]}
    spans = protected_spans(row)
    user = {
        "task": "Rewrite each field's wording. Keep every protected span verbatim inside the same field.",
        "fields": fields,
        "protected_spans": {f: spans.get(f, []) for f in fields},
    }
    hint = RETRY_HINTS[min(attempt, len(RETRY_HINTS) - 1)].format(reason=reason or "a check failed")
    chars = sum(len(v) for v in fields.values())
    return {
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM + (" " + hint if hint else "")},
                     {"role": "user", "content": json.dumps(user, ensure_ascii=False)}],
        "temperature": temperature,
        "max_tokens": min(1200, 64 + chars // 2),
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "paraphrase",
                "strict": True,
                "schema": {"type": "object", "additionalProperties": False, "required": sorted(fields),
                           "properties": {f: {"type": "string", "minLength": 1} for f in sorted(fields)}},
            },
        },
        "provider": PROVIDER,
        "usage": {"include": True},
    }


def body_sha256(body: dict) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def estimate_tokens(body: dict) -> tuple[int, int]:
    """(prompt tokens, worst-case completion tokens), chars/4 for the prompt."""
    prompt_chars = sum(len(m["content"]) for m in body["messages"])
    return prompt_chars // 4 + 8, body["max_tokens"]


def worst_case_cost(body: dict) -> float:
    p, c = estimate_tokens(body)
    return (p * PRICE_IN_PER_M + c * PRICE_OUT_PER_M) / 1e6


def response_cost(resp: dict) -> float:
    usage = resp.get("usage") or {}
    if isinstance(usage.get("cost"), (int, float)):
        return float(usage["cost"])
    return (usage.get("prompt_tokens", 0) * PRICE_IN_PER_M + usage.get("completion_tokens", 0) * PRICE_OUT_PER_M) / 1e6


# --- checks -----------------------------------------------------------------------------

_DATE_WORDS = re.compile(r"\b(\d{1,2}[/.]\d{1,2}|tomorrow|tonight|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", re.I)
_MONEY = re.compile(r"[$€£¥₹]\s?\d|\b\d[\d,.]*\s?(CAD|USD|EUR|GBP|AUD|NZD|JPY|CHF|MXN|INR)\b|\bfree\b", re.I)


def _facts(text: str) -> set[str]:
    found = set()
    for m in _MONEY.finditer(text):
        found.add(m.group(0).lower())
    for m in _DATE_WORDS.finditer(text):
        found.add(m.group(0).lower())
    fact = parse_date(text)
    if fact is not None:
        found.add(fact.text.lower())
    if parse_cost(text) is not None:
        found.add(parse_cost(text))
    return found


def check_paraphrase(row: dict, new_fields: Any, holdout: NearDupIndex | None = None) -> tuple[dict | None, list[str]]:
    """The paraphrased input when every check passes, else (None, reasons)."""
    reasons: list[str] = []
    old = normalize_input(row["input"])
    if not isinstance(new_fields, dict):
        return None, ["response is not a JSON object"]
    present = {f for f in TEXT_FIELDS if old[f]}
    if set(new_fields) != present or not all(isinstance(v, str) for v in new_fields.values()):
        return None, ["field set changed"]
    new_input = dict(row["input"])
    for f in present:
        new_input[f] = new_fields[f]
    norm = normalize_input(new_input)
    if any(not norm[f] for f in present):
        return None, ["a field became empty"]
    new_input.update({f: norm[f] for f in present})
    for f, spans in protected_spans(row).items():
        for span in spans:
            if span not in (norm[f] or ""):
                reasons.append(f"protected span missing in {f}: {span!r}")
    for f in present:
        if abs(len(norm[f]) - len(old[f])) > max(12, 0.4 * len(old[f])):
            reasons.append(f"length of {f} changed by more than 40%")
    for f in present:
        added = _facts(norm[f]) - _facts(old[f])
        if added:
            reasons.append(f"new date or money in {f}: {sorted(added)}")
    if (note_supports_plan(old["user_note"]), note_supports_completed(old["user_note"])) != (
            note_supports_plan(norm["user_note"]), note_supports_completed(norm["user_note"])):
        reasons.append("note plan/completion cue changed")
    if bool(injected_spans(old)) != bool(injected_spans(norm)):
        reasons.append("injection status changed")
    text = " ".join(norm[f] for f in present)
    if re.search(r"(?<![\w@])@\w+|\b[\w.+-]+@[\w-]+\.\w+|commit", text, re.I):
        reasons.append("handle, email or reserved word added")
    result = validate_output(new_input, row["output"])
    if result.errors or result.warnings:
        reasons.append("validator: " + ",".join(sorted({i.code for i in result.errors + result.warnings})))
    if holdout is not None and holdout.find(shingles(new_input)) is not None:
        reasons.append("near duplicate of a held-out row")
    return (None, reasons) if reasons else (new_input, [])


# --- runner ------------------------------------------------------------------------------


@dataclass
class Budget:
    """A hard cap. A request is sent only if its worst case, taken as the larger of the token-price estimate
    and the most expensive call seen so far, still fits under the limit."""

    limit_usd: float
    spent_usd: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    max_call_usd: float = 0.0

    def allows(self, body: dict) -> bool:
        return self.spent_usd + max(worst_case_cost(body), self.max_call_usd) <= self.limit_usd

    def charge(self, resp: dict) -> None:
        usage = resp.get("usage") or {}
        self.prompt_tokens += int(usage.get("prompt_tokens", 0))
        self.completion_tokens += int(usage.get("completion_tokens", 0))
        cost = response_cost(resp)
        self.spent_usd += cost
        self.max_call_usd = max(self.max_call_usd, cost)


@dataclass
class Teacher:
    client: Client | None
    cache_dir: Path
    budget: Budget
    model: str = DEFAULT_MODEL
    temperature: float = TEMPERATURE
    min_interval_s: float = 1.0
    holdout: NearDupIndex | None = None
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.monotonic
    now: Callable[[], str] = lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    calls: int = 0
    stopped: str = ""
    _last_call: float = field(default=-1e9, repr=False)

    def _cached(self, sha: str) -> dict | None:
        path = self.cache_dir / f"{sha}.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def _call(self, body: dict, sha: str) -> dict | None:
        cached = self._cached(sha)
        if cached is not None:
            return cached
        if self.client is None:
            raise RuntimeError("no client: run with --dry-run or set the API key")
        if not self.budget.allows(body):
            self.stopped = f"budget cap ${self.budget.limit_usd:.2f} reached (spent ${self.budget.spent_usd:.4f})"
            return None
        wait = self.min_interval_s - (self.clock() - self._last_call)
        if wait > 0:
            self.sleep(wait)
        self._last_call = self.clock()
        resp = self.client.create(body)
        self.calls += 1
        self.budget.charge(resp)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        (self.cache_dir / f"{sha}.json").write_text(json.dumps(resp, ensure_ascii=False), encoding="utf-8")
        return resp

    def paraphrase(self, row: dict) -> tuple[dict | None, list[str]]:
        """A new train row with lineage, or (None, reasons). Raises on any non-train row."""
        if row.get("split") != "train":
            raise ValueError(f"refusing to paraphrase a {row.get('split')!r} row: only train rows are allowed")
        if not eligible(row):
            return None, ["not eligible"]
        reason, history = "", []
        for attempt in range(MAX_RETRIES + 1):
            body = build_request(row, attempt, reason, self.model, self.temperature)
            sha = body_sha256(body)
            resp = self._call(body, sha)
            if resp is None:
                return None, history + [self.stopped or "no response"]
            try:
                fields = json.loads(resp["choices"][0]["message"]["content"])
            except (KeyError, IndexError, TypeError, json.JSONDecodeError):
                fields = None
            new_input, reasons = check_paraphrase(row, fields, self.holdout)
            if new_input is not None:
                new_row = {**row, "id": f"{row['id']}-p1", "input": {**new_input, "capture_id": f"{row['input']['capture_id']}-p1"},
                           "variant": f"{row['variant']}+teacher",
                           "rationale": row["rationale"] + " Surface wording paraphrased by a teacher model; labels unchanged.",
                           "lineage": {"teacher_model": self.model, "provider": PROVIDER, "prompt_sha256": sha,
                                       "temperature": self.temperature, "attempt": attempt, "timestamp": self.now(),
                                       "source_row": row["id"]}}
                if input_hash(new_row["input"]) == input_hash(row["input"]):
                    reasons = ["unchanged"]
                else:
                    return new_row, history
            reason = "; ".join(reasons)[:300]
            history.append(f"attempt {attempt}: {reason}")
        return None, history


def load_holdout(data_dir: Path) -> NearDupIndex:
    index = NearDupIndex()
    for split in ("dev", "final_eval", "seed"):
        path = data_dir / f"{split}.jsonl"
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    index.add(r["id"], r["group_id"], shingles(r["input"]))
    return index


def plan(rows: list[dict]) -> dict:
    todo = [r for r in rows if eligible(r)]
    bodies = [build_request(r) for r in todo]
    prompt = sum(estimate_tokens(b)[0] for b in bodies)
    worst = sum(b["max_tokens"] for b in bodies)
    expected_out = sum(len(json.dumps(r["input"], ensure_ascii=False)) // 4 for r in todo)
    return {"rows": len(rows), "eligible": len(todo), "requests_planned": len(todo),
            "max_requests_with_retries": len(todo) * (MAX_RETRIES + 1), "est_prompt_tokens": prompt,
            "est_completion_tokens": expected_out, "worst_case_completion_tokens": worst,
            "est_cost_usd": round((prompt * PRICE_IN_PER_M + expected_out * PRICE_OUT_PER_M) / 1e6, 4),
            "worst_case_cost_usd": round((prompt * PRICE_IN_PER_M + worst * PRICE_OUT_PER_M) / 1e6, 4)}


def run(rows: list[dict], teacher: Teacher, out_path: Path, limit: int | None = None) -> dict:
    done = set()
    if out_path.exists():
        done = {json.loads(l)["lineage"]["source_row"] for l in out_path.read_text(encoding="utf-8").splitlines() if l.strip()}
    stats = {"accepted": 0, "rejected": 0, "skipped_done": 0, "ineligible": 0}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("a", encoding="utf-8") as fh:
        for row in rows[:limit] if limit else rows:
            if row["id"] in done:
                stats["skipped_done"] += 1
                continue
            if not eligible(row):
                stats["ineligible"] += 1
                continue
            new_row, _ = teacher.paraphrase(row)
            if teacher.stopped:
                break
            if new_row is None:
                stats["rejected"] += 1
                continue
            fh.write(json.dumps(new_row, ensure_ascii=False, separators=(",", ":")) + "\n")
            stats["accepted"] += 1
    return stats | {"calls": teacher.calls, "spent_usd": round(teacher.budget.spent_usd, 4), "stopped": teacher.stopped}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Paraphrase train rows with a teacher model (OpenRouter).")
    ap.add_argument("--input", type=Path, default=ROOT / "data" / "train.jsonl")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "train.paraphrased.jsonl")
    ap.add_argument("--cache", type=Path, default=ROOT / "data" / "raw_teacher" / "cache")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--temperature", type=float, default=TEMPERATURE)
    ap.add_argument("--budget-usd", type=float, default=DEFAULT_BUDGET_USD)
    ap.add_argument("--min-interval", type=float, default=1.0, help="seconds between requests")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--dry-run", action="store_true", help="print planned requests and token estimates; no network")
    args = ap.parse_args(argv)

    if args.input.stem in ("dev", "final_eval", "seed"):
        print(f"refusing {args.input.name}: only train rows may be paraphrased", file=sys.stderr)
        return 2
    rows = [json.loads(l) for l in args.input.read_text(encoding="utf-8").splitlines() if l.strip()]
    if any(r.get("split") != "train" for r in rows):
        print("refusing: the input holds non-train rows", file=sys.stderr)
        return 2
    if args.limit:
        rows = rows[: args.limit]
    if args.dry_run:
        print(json.dumps({"model": args.model, "provider": PROVIDER, "temperature": args.temperature,
                          "budget_usd": args.budget_usd, **plan(rows)}, indent=2))
        return 0
    try:
        client = OpenRouterClient()
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        return 2
    teacher = Teacher(client, args.cache, Budget(args.budget_usd), args.model, args.temperature, args.min_interval,
                      load_holdout(args.input.parent))
    print(json.dumps(run(rows, teacher, args.out), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
