"""v1.4: teacher rewrites of TRAIN rows that also reword the eligibility and place phrases.

rb.teacher (v1.3) keeps every entity evidence span verbatim, so the ways a post says who can apply or where it
happens never vary beyond the generator's phrase pools. Here the teacher may rephrase the eligibility and place
evidence (the cue around the value: "open to X", "X can apply", "held at X") and, for eligibility, the group's own
wording; dates and amounts stay protected verbatim. The gold output is the source row's with only those entities'
value and evidence replaced (normalized stays null for both slots).

    uv run python -m rb.teacher_entities --dry-run
    OPENROUTER_API_KEY=... uv run python -m rb.teacher_entities      # writes data/train.entity_rewrites.jsonl

Every check of rb.teacher.check_paraphrase applies to the rewritten row against its new gold (protected spans,
length, no new date or money, same plan/completion cue and injection status, the validator with zero errors and
warnings, no near duplicate of dev, final_eval or seed). On top: each rewritten entity stays in its field, its
evidence changes and contains more than the value, a place keeps its name, and a value carries no cue word.
Same cache, budget cap, retries and lineage as rb.teacher; dev, final_eval and seed rows are refused.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from rb import teacher as T
from rb.serialize import TEXT_FIELDS, normalize_input

REWRITE_SLOTS = ("eligibility", "place")
SYSTEM = (
    "You rewrite short saved posts for a synthetic dataset. Keep the language, meaning, tone and every fact. Copy each "
    "protected span exactly, character for character. Do not add or remove dates, prices, names, places, steps or "
    "claims. Keep any user note in the first person with the same stance. For each entity to rephrase, say the same "
    "thing with a different sentence pattern from the original: for who can apply, patterns such as 'open to X', "
    "'X can apply', 'only X are eligible', 'applicants must be X', 'X welcome', 'eligibility: X', 'if you are X'; for "
    "a place, patterns such as 'held at X', 'at X', 'X hosts it', 'venue: X', 'meet at X', 'drop by X'. Then report, "
    "for that entity, `evidence`: the exact phrase in your rewritten field that states it (the cue words plus the "
    "value), and `value`: the exact part of evidence that names the people or the place, without cue words or a "
    "leading 'the'. A place keeps its exact name as value. Return only JSON with the given fields."
)
HINTS = ["", "Your previous rewrite was rejected ({reason}). Fix exactly that, and copy protected spans exactly."]
_CUE_START = re.compile(r"^(for|at|in|on|to|the|a|an|open|only|reserved|applicants?|must|eligible|eligibility|who|"
                        r"held|venue|meet|drop|if|you|are|is)\b", re.I)
_CUE_END = re.compile(r"\b(only|can apply|may apply|welcome|are eligible|is eligible|eligible|hosts?)$", re.I)


def rewritable(row: dict) -> dict[str, dict]:
    return {s: e for s, e in row["output"]["entities"].items() if s in REWRITE_SLOTS and e is not None}


def eligible(row: dict) -> bool:
    return T.eligible(row) and bool(rewritable(row))


def build_request(row: dict, attempt: int = 0, reason: str = "", model: str = T.DEFAULT_MODEL,
                  temperature: float = T.TEMPERATURE) -> dict:
    norm = normalize_input(row["input"])
    fields = {f: norm[f] for f in TEXT_FIELDS if norm[f]}
    spans: dict[str, list[str]] = {}
    for slot, ent in row["output"]["entities"].items():
        if ent is not None and slot not in REWRITE_SLOTS:
            spans.setdefault(ent["field"], []).append(ent["evidence"])
    targets = {s: {"field": e["field"], "current_evidence": e["evidence"], "current_value": e["value"]}
               for s, e in rewritable(row).items()}
    user = {"task": "Rewrite each field's wording; rephrase each listed entity with a new sentence pattern in the same "
                    "field; keep every protected span verbatim inside the same field.",
            "fields": fields, "protected_spans": {f: spans.get(f, []) for f in fields}, "rephrase_entities": targets}
    hint = HINTS[min(attempt, len(HINTS) - 1)].format(reason=reason or "a check failed")
    ent_schema = {"type": "object", "additionalProperties": False, "required": ["evidence", "value"],
                  "properties": {"evidence": {"type": "string", "minLength": 1}, "value": {"type": "string", "minLength": 1}}}
    chars = sum(len(v) for v in fields.values())
    return {
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM + (" " + hint if hint else "")},
                     {"role": "user", "content": json.dumps(user, ensure_ascii=False)}],
        "temperature": temperature,
        "max_tokens": min(1400, 160 + chars // 2),
        "response_format": {"type": "json_schema", "json_schema": {"name": "entity_rewrite", "strict": True, "schema": {
            "type": "object", "additionalProperties": False, "required": ["fields", "entities"],
            "properties": {
                "fields": {"type": "object", "additionalProperties": False, "required": sorted(fields),
                           "properties": {f: {"type": "string", "minLength": 1} for f in sorted(fields)}},
                "entities": {"type": "object", "additionalProperties": False, "required": sorted(targets),
                             "properties": {s: ent_schema for s in sorted(targets)}}}}}},
        "provider": T.PROVIDER,
        "usage": {"include": True},
    }


def check_rewrite(row: dict, reply, holdout=None) -> tuple[dict | None, dict | None, list[str]]:
    """(new input, new output, []) when every check passes, else (None, None, reasons)."""
    if not isinstance(reply, dict) or not isinstance(reply.get("fields"), dict) or not isinstance(reply.get("entities"), dict):
        return None, None, ["response is not the expected JSON object"]
    targets = rewritable(row)
    if set(reply["entities"]) != set(targets):
        return None, None, ["entity set changed"]
    reasons: list[str] = []
    new_entities = dict(row["output"]["entities"])
    changed = False
    for slot, old in targets.items():
        got = reply["entities"][slot]
        if not isinstance(got, dict) or not isinstance(got.get("evidence"), str) or not isinstance(got.get("value"), str):
            return None, None, [f"{slot}: missing evidence or value"]
        ev, val = got["evidence"].strip(), got["value"].strip()
        if val not in ev:
            reasons.append(f"{slot}: value is not inside evidence")
        if ev == val:
            reasons.append(f"{slot}: evidence has no cue words around the value")
        if _CUE_START.search(val) or _CUE_END.search(val):
            reasons.append(f"{slot}: value carries cue words ({val!r})")
        if slot == "place" and val != old["value"]:
            reasons.append("place: the name changed")
        if ev != old["evidence"]:
            changed = True
        new_entities[slot] = {**old, "value": val, "evidence": ev}
    if not changed:
        reasons.append("no entity phrase was rephrased")
    if reasons:
        return None, None, reasons
    new_output = {**row["output"], "entities": new_entities}
    new_input, more = T.check_paraphrase({**row, "output": new_output}, reply["fields"], holdout)
    if new_input is None:
        return None, None, more
    return new_input, new_output, []


class EntityTeacher(T.Teacher):
    def paraphrase(self, row: dict) -> tuple[dict | None, list[str]]:
        if row.get("split") != "train":
            raise ValueError(f"refusing to rewrite a {row.get('split')!r} row: only train rows are allowed")
        if not eligible(row):
            return None, ["not eligible"]
        reason, history = "", []
        for attempt in range(len(HINTS)):
            body = build_request(row, attempt, reason, self.model, self.temperature)
            sha = T.body_sha256(body)
            resp = self._call(body, sha)
            if resp is None:
                return None, history + [self.stopped or "no response"]
            try:
                reply = json.loads(resp["choices"][0]["message"]["content"])
            except (KeyError, IndexError, TypeError, json.JSONDecodeError):
                reply = None
            new_input, new_output, reasons = check_rewrite(row, reply, self.holdout)
            if new_input is not None:
                return {**row, "id": f"{row['id']}-e1", "input": {**new_input, "capture_id": f"{row['input']['capture_id']}-e1"},
                        "output": new_output, "variant": f"{row['variant']}+teacher-entities",
                        "rationale": row["rationale"] + " Wording, including the eligibility/place phrase, rewritten by a "
                                     "teacher model; those entities' value and evidence follow the new text, other labels unchanged.",
                        "lineage": {"teacher_model": self.model, "provider": T.PROVIDER, "prompt_sha256": sha,
                                    "temperature": self.temperature, "attempt": attempt, "timestamp": self.now(),
                                    "source_row": row["id"], "mode": "entity_rewrite"}}, history
            reason = "; ".join(reasons)[:300]
            history.append(f"attempt {attempt}: {reason}")
        return None, history


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Rewrite train rows, eligibility and place phrases included (OpenRouter).")
    ap.add_argument("--input", type=Path, default=T.ROOT / "data" / "train.jsonl")
    ap.add_argument("--out", type=Path, default=T.ROOT / "data" / "train.entity_rewrites.jsonl")
    ap.add_argument("--cache", type=Path, default=T.ROOT / "data" / "raw_teacher" / "cache")
    ap.add_argument("--model", default=T.DEFAULT_MODEL)
    ap.add_argument("--budget-usd", type=float, default=1.0)
    ap.add_argument("--min-interval", type=float, default=1.0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    if args.input.stem in ("dev", "final_eval", "seed"):
        print(f"refusing {args.input.name}: only train rows may be rewritten", file=sys.stderr)
        return 2
    rows = [json.loads(l) for l in args.input.read_text(encoding="utf-8").splitlines() if l.strip()]
    if any(r.get("split") != "train" for r in rows):
        print("refusing: the input holds non-train rows", file=sys.stderr)
        return 2
    if args.dry_run:
        todo = [r for r in rows if eligible(r)]
        print(json.dumps({"rows": len(rows), "eligible": len(todo),
                          "by_slot": {s: sum(1 for r in todo if s in rewritable(r)) for s in REWRITE_SLOTS}}, indent=2))
        return 0
    try:
        client = T.OpenRouterClient()
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        return 2
    teacher = EntityTeacher(client, args.cache, T.Budget(args.budget_usd), args.model, T.TEMPERATURE, args.min_interval,
                            T.load_holdout(args.input.parent))
    stats = {"accepted": 0, "rejected": 0, "skipped_done": 0, "ineligible": 0}
    done = set()
    if args.out.exists():
        done = {json.loads(l)["lineage"]["source_row"] for l in args.out.read_text(encoding="utf-8").splitlines() if l.strip()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("a", encoding="utf-8") as fh:
        for row in rows:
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
    print(json.dumps(stats | {"calls": teacher.calls, "spent_usd": round(teacher.budget.spent_usd, 4),
                              "stopped": teacher.stopped}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
