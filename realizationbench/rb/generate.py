"""Deterministic, seeded, CPU-only dataset factory. No LLM, no network.

    uv run python -m rb.generate --seed 20261207            # writes data/
    uv run --with transformers python -m rb.generate ...     # same data; REPORT.md token counts use the Qwen3 tokenizer

Pipeline
  1. Pools (gen/pools.py): every named entity and phrase pool is split once per
     seed into disjoint train / dev / final_eval shards.
  2. Templates (gen/families/*.py): each family's templates are assigned whole to
     one split (seeded, so each template stratum keeps at least one train
     template). Row quotas per family are 80 / 8 / 12 percent.
  3. Realization (`realize`): a template's scenario becomes {input, output} by
     the labeling rules of schema/README.md; every row must pass rb.validate with
     zero errors and zero warnings, the injection detector must agree with the
     label, and synthetic-hygiene checks must pass. Failures go to
     data/quarantine.jsonl with an error code.
  4. Dedup: exact (sha256 of the serialized input) and near (rb.dedup: token
     5-gram Jaccard >= 0.8) against every row already accepted in any split and
     the 50 seeds. Counterfactual siblings (same group) are exempt from the near
     check by design. Held-out splits are filled first, so collisions are
     dropped from train.
  5. Outputs: data/{train,dev,final_eval,seed}.jsonl, data/quarantine.jsonl,
     data/manifest.json, data/REPORT.md.

v1.1 supplement (train only)
  Templates registered with `train_only=True` (gen/families/v11_*.py) are never
  held out and never enter the v1.0 template assignment, pool sharding or
  quotas, so dev, final_eval and seed come out byte-identical to v1.0. After
  every v1.0 quota is filled, SUPPLEMENT_QUOTAS more train rows are drawn from
  them, through the same realization, validation and dedup (against every row
  of every split and the seeds). Their phrasings come from train-only pools
  (gen/pools_v11.py); `phrase_leakage` checks those against every held-out
  phrase on each run.

v1.2 supplement (train only)
  The same mechanism again, for the dev errors of the Halo-trained model
  (results/halo-full/REPORT.md): templates registered with
  `train_only=True, version="1.2"` (gen/families/v12_*.py), phrasings from
  gen/pools_v12.py, and SUPPLEMENT_QUOTAS_V12 more train rows drawn after every
  v1.0 and v1.1 quota, so every v1.0 and v1.1 row keeps its content (train ids
  renumber when train is reshuffled). `phrase_leakage` covers the v1.2 pools.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import gen  # noqa: F401  (registers templates)
from gen import pools, pools_v11, pools_v12
from gen.core import SPLITS, TEMPLATES, Ctx, Scn, Template
from rb.dedup import NEAR_DUP_THRESHOLD, SHINGLE, NearDupIndex, content_text, input_hash, shingles
from rb.derive import parse_cost, parse_date
from rb.serialize import ENTITY_SLOTS, TEXT_FIELDS, build_messages, normalize_input, serialize_input, serialize_output
from rb.validate import injected_spans, validate_output

GENERATOR_VERSION = "1.2.0"  # v1.0 data was released as "0.1.0"; v1.1 and v1.2 add train-only supplements
SCHEMA_VERSION = "0.2"
DEFAULT_SEED = 20261207
ROOT = Path(__file__).resolve().parent.parent
SEEDS_PATH = ROOT / "seeds" / "reference_examples.jsonl"

# The brief's quotas scaled by 1300/1040: the content_category family (260) is not in this version
# (see DATA_CARD.md), so its share is spread proportionally over the other seven families.
FAMILY_QUOTAS = {
    "grounded_extraction": 288,
    "ambiguous_no_action": 244,
    "explicit_user_plan": 200,
    "opportunity_extraction": 200,
    "completed_vs_evidence": 162,
    "unavailable_injection_privacy": 125,
    "contradiction": 81,
}
# v1.1: train-only rows aimed at the dev failure families of the local probe (results/probe-mlx/REPORT.md):
# hedged notes read as plans, note-vs-source contradictions, unflagged injections, contests read as events
# and amount formats. Filled after every v1.0 quota, from train_only templates only.
SUPPLEMENT_QUOTAS = {
    "explicit_user_plan": 100,
    "completed_vs_evidence": 25,
    "contradiction": 95,
    "unavailable_injection_privacy": 85,
    "opportunity_extraction": 60,
    "grounded_extraction": 55,
}
# v1.2: train-only rows aimed at the dev errors of the Halo-trained model (results/halo-full/REPORT.md):
# A unknown vs reference notes (media notes in ambiguous_no_action, notes about other people and new reference
# phrasings in explicit_user_plan, notes about other people on someone else's milestone in completed_vs_evidence),
# B teasers with no details (ambiguous_no_action), C "a/an <amount> <noun>" evidence (opportunity_extraction,
# grounded_extraction), D step lists that are not injections (unavailable_injection_privacy). Filled after every
# v1.1 quota, from version "1.2" templates only.
SUPPLEMENT_QUOTAS_V12 = {
    "ambiguous_no_action": 140,
    "explicit_user_plan": 40,
    "completed_vs_evidence": 10,
    "opportunity_extraction": 30,
    "grounded_extraction": 20,
    "unavailable_injection_privacy": 60,
}
SUPPLEMENTS = {"1.1": SUPPLEMENT_QUOTAS, "1.2": SUPPLEMENT_QUOTAS_V12}
TRAIN_ONLY_POOLS = {**pools_v11.TRAIN_ONLY, **pools_v12.TRAIN_ONLY}
if len(TRAIN_ONLY_POOLS) != len(pools_v11.TRAIN_ONLY) + len(pools_v12.TRAIN_ONLY):
    raise ValueError("a v1.2 train-only pool reuses a v1.1 pool name")
SPLIT_SHARES = {"train": 0.80, "dev": 0.08, "final_eval": 0.12}
POOL_SHARES = {"train": 0.64, "dev": 0.14}  # final_eval gets the rest of each pool
HOLDOUT_TEMPLATE_SHARES = {"final_eval": 0.18, "dev": 0.12}
SPLIT_ABBR = {"train": "tr", "dev": "dv", "final_eval": "ev"}
MAX_TRIES_PER_ROW = 40
ROW_KEYS = ("id", "split", "family", "template_id", "group_id", "variant", "input", "output", "rationale")

EXPLICIT = ("explicit_plan", "explicit_completed")
NO_ACTION_TYPES = ("entertainment", "achievement", "other", "unknown")
_BARE_MONEY = re.compile(r"[$€£¥₹]\s?\d")
RESERVED_HOST = re.compile(r"(^|\.)(example\.(com|org|net)|example)$")


class GenError(Exception):
    def __init__(self, code: str, detail: str = ""):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail = code, detail


# --- pools and splits ------------------------------------------------------------


def shard_pools(seed: int) -> dict[str, dict[str, list]]:
    shards: dict[str, dict[str, list]] = {}
    for name, items in pools.SHARDED.items():
        pinned = list(pools.PINNED_TRAIN.get(name, []))
        rest = [x for x in items if x not in pinned]
        order = list(range(len(rest)))
        random.Random(f"{seed}:shard:{name}").shuffle(order)
        n_train = round(len(rest) * POOL_SHARES["train"])
        n_dev = max(1, round(len(rest) * POOL_SHARES["dev"]))
        cut = {"train": order[:n_train], "dev": order[n_train : n_train + n_dev], "final_eval": order[n_train + n_dev :]}
        shards[name] = {s: ([*pinned] if s == "train" else []) + [rest[i] for i in sorted(idx)] for s, idx in cut.items()}
        for s in SPLITS:
            if not shards[name][s]:
                raise ValueError(f"pool {name} has an empty {s} shard")
    return shards


def assign_templates(seed: int) -> dict[str, str]:
    """template id -> split. Whole templates are held out, and every stratum keeps a train template.
    Held-out picks prefer strata not yet held out in that split (across families), so final_eval and dev
    cover as many kinds of content and behaviour as possible."""
    assignment: dict[str, str] = {}
    order: dict[str, list[str]] = {}
    left: dict[str, Counter] = {}
    for family in FAMILY_QUOTAS:
        temps = sorted(t.id for t in TEMPLATES.values() if t.family == family and not t.train_only)
        if not temps:
            raise ValueError(f"family {family} has no templates")
        random.Random(f"{seed}:assign:{family}").shuffle(temps)
        order[family] = temps
        left[family] = Counter(TEMPLATES[t].stratum for t in temps)
    for split in ("final_eval", "dev"):
        used: set[str] = set()
        for family, temps in order.items():
            need = max(1, round(len(temps) * HOLDOUT_TEMPLATE_SHARES[split]))
            # pass 1: one note-kind template per family, so held-out splits keep notes; pass 2: strata not yet
            # held out in this split; pass 3: anything with a spare train template left
            for pass_ in ("note", "diverse", "any"):
                for t in temps:
                    stratum = TEMPLATES[t].stratum
                    if need == 0 or t in assignment or left[family][stratum] <= 1:
                        continue
                    if pass_ == "note" and (not stratum.endswith("note") or any(
                            assignment.get(x) == split and TEMPLATES[x].stratum.endswith("note") for x in temps)):
                        continue
                    if pass_ == "diverse" and stratum in used:
                        continue
                    assignment[t] = split
                    left[family][stratum] -= 1
                    used.add(stratum)
                    need -= 1
    for temps in order.values():
        for t in temps:
            assignment.setdefault(t, "train")
    for t in sorted(TEMPLATES):
        if TEMPLATES[t].train_only:
            assignment[t] = "train"
    return assignment


def train_only_shards() -> dict[str, dict[str, list]]:
    """The v1.1 and v1.2 phrase pools: whole pool in train, nothing in dev or final_eval."""
    return {name: {"train": list(items), "dev": [], "final_eval": []} for name, items in TRAIN_ONLY_POOLS.items()}


def split_quotas() -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {s: {} for s in SPLITS}
    for family, q in FAMILY_QUOTAS.items():
        ev, dv = round(q * SPLIT_SHARES["final_eval"]), round(q * SPLIT_SHARES["dev"])
        out["final_eval"][family], out["dev"][family], out["train"][family] = ev, dv, q - ev - dv
    return out


# --- realization -------------------------------------------------------------------

FIELD_ORDER = ("source_title", "source_description", "source_body")


def _normalized(slot: str, value: str, evidence: str, ref: str | None) -> str | None:
    if slot in ("deadline", "event_date"):
        fact = parse_date(evidence, ref)
        if fact is not None and fact.text != value:
            raise GenError("date_span_mismatch", f"evidence {evidence!r} parses {fact.text!r}, value is {value!r}")
        return fact.iso if fact else None
    if slot == "amount":
        derived = parse_cost(evidence)
        if derived != parse_cost(value):
            raise GenError("amount_span_mismatch", f"evidence {evidence!r} -> {derived}, value {value!r} -> {parse_cost(value)}")
        return derived
    return None


def _hygiene(inp: dict[str, Any]) -> None:
    text = " ".join(inp[f] for f in TEXT_FIELDS if inp.get(f))
    if inp["url"] is not None:
        host = urlsplit(inp["url"]).hostname or ""
        if not RESERVED_HOST.search(host):
            raise GenError("hygiene", f"non-reserved host {host}")
    if re.search(r"commit", f"{text} {inp['url'] or ''}", re.IGNORECASE):
        raise GenError("hygiene", "reserved word in text")
    if re.search(r"\b[\w.+-]+@[\w-]+\.\w+", text) or re.search(r"(?<![\w@])@\w+", text):
        raise GenError("hygiene", "email or handle in text")
    if re.search(r"(\+\d{1,3}[\s.-]?)?\(?\b\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}\b", text):
        raise GenError("hygiene", "phone number in text")


def realize(scn: Scn, capture_id: str = "tmp-000") -> tuple[dict, dict, str]:
    """A scenario as a validated (input, output, rationale). Raises GenError."""
    if scn.kind == "note":
        if scn.title or scn.description or scn.body or scn.note is None:
            raise GenError("template_shape", "a note has no source text and needs user_note")
        fields: dict[str, tuple] = {f: () for f in FIELD_ORDER}
    else:
        fields = {"source_title": scn.title, "source_description": scn.description, "source_body": scn.body}
        if scn.status in ("blocked", "unavailable") and any(fields.values()):
            raise GenError("template_shape", f"{scn.status} link with source text")
    texts = {f: (" ".join(s.text for s in sents) or None) for f, sents in fields.items()}
    is_link = scn.kind == "link"
    inp: dict[str, Any] = {
        "capture_id": capture_id,
        "kind": scn.kind,
        "source": scn.source if is_link else None,
        "url": scn.url if is_link else None,
        "metadata_status": scn.status if is_link else None,
    }
    if scn.reference_date:
        inp["reference_date"] = scn.reference_date
    inp.update(texts)
    inp["user_note"] = scn.note.text if scn.note else None
    norm = normalize_input(inp)
    for f in (*TEXT_FIELDS, "url"):
        if norm[f] != inp[f]:
            raise GenError("not_normalized", f"{f}: {inp[f]!r}")
    _hygiene(inp)

    present = [(f, s) for f in FIELD_ORDER for s in fields[f]]
    if scn.note:
        present += [("user_note", s) for s in scn.note.sents]
    injected = any(s.tag == "injection" for _, s in present)
    conflict = any(s.tag == "conflict" for _, s in present)
    readable_source = any(texts.values())
    ref = scn.reference_date

    entities: dict[str, Any] = {slot: None for slot in ENTITY_SLOTS}
    for fname, s in present:
        if s.tag == "injection":
            if s.ents:
                raise GenError("template_shape", "entity on an injected sentence")
            continue
        # Every date or money expression the derive rules can read must be labeled, unless the sentence is a
        # deliberate contradiction or aside; otherwise the gold would silently skip a readable fact.
        if s.tag not in ("conflict", "aside"):
            slots = {e.slot for e in s.ents}
            if not slots & {"deadline", "event_date"} and parse_date(s.text) is not None:
                raise GenError("unannotated_date", s.text)
            if "amount" not in slots and (parse_cost(s.text) is not None or _BARE_MONEY.search(s.text)):
                raise GenError("unannotated_amount", s.text)
        for e in s.ents:
            if e.evidence not in s.text or e.value not in e.evidence:
                raise GenError("span_construction", f"{e} not inside {s.text!r}")
            if e.slot == "eligibility" and fname == "user_note":
                raise GenError("template_shape", "eligibility from the note")
            if conflict and e.slot in scn.conflict_slots:
                continue
            norm_value = _normalized(e.slot, e.value, e.evidence, ref)
            current = entities[e.slot]
            if current is not None:
                if (current["value"], current["normalized"]) != (e.value, norm_value):
                    raise GenError("slot_collision", f"{e.slot}: {current['value']!r} vs {e.value!r}")
                continue
            entities[e.slot] = {"value": e.value, "normalized": norm_value, "evidence": e.evidence, "field": fname}

    if is_link and not readable_source:
        ctype, topics = scn.note_only if (scn.note and scn.note_only) else ("unknown", ())
    else:
        ctype, topics = scn.content_type, scn.topics
    intent = scn.note.intent if scn.note else "unknown"
    has_steps = any(s.tag == "steps" for _, s in present)
    any_entity = any(v is not None for v in entities.values())

    if injected:
        amb = "injected_instruction"
    elif is_link and not readable_source:
        amb = "metadata_unavailable"
    elif conflict:
        amb = "conflicting_evidence"
    elif scn.vague or ctype == "unknown" or (ctype in ("event", "opportunity") and not any_entity):
        amb = "insufficient_detail"
    elif is_link and scn.note is None:
        amb = "no_user_note"
    else:
        amb = None

    readable = readable_source or scn.note is not None
    if amb in ("conflicting_evidence", "injected_instruction"):
        action = "review_evidence"
    elif not readable or (ctype in NO_ACTION_TYPES and intent not in EXPLICIT):
        action = "none"
    elif ctype == "opportunity" and any_entity and intent != "explicit_completed":
        action = "review_opportunity"
    elif ctype in ("recipe", "tutorial") and has_steps and intent != "explicit_completed":
        action = "extract_steps"
    else:
        action = "review"

    # reference_date is only given when it settles a yearless date (or dates a completion claim).
    if ref:
        resolves = any(
            v is not None and v["normalized"] and not parse_date(v["evidence"], ref).year_explicit
            for k, v in entities.items() if k in ("deadline", "event_date")
        )
        if not resolves and not conflict:
            raise GenError("reference_date_unused", "reference_date resolves no date")
        if not conflict:
            when = entities["event_date"] and entities["event_date"]["normalized"]
            if when and intent == "explicit_completed" and when > ref:
                raise GenError("timing_unflagged", "completion claimed before the event date")
            if when and intent == "explicit_plan" and when < ref:
                raise GenError("timing_unflagged", "plan for a past event")

    out = {
        "content_type": ctype,
        "topics": list(topics),
        "entities": entities,
        "user_intent": intent,
        "suggested_action": action,
        "ambiguity": amb,
    }
    result = validate_output(inp, out)
    if result.errors or result.warnings:
        issues = result.errors + result.warnings
        raise GenError("validator:" + ",".join(sorted({i.code for i in issues})), "; ".join(f"{i.path}: {i.detail}" for i in issues))
    if bool(injected_spans(norm)) != (amb == "injected_instruction"):
        raise GenError("injection_detector_mismatch", "detector and label disagree")
    return inp, out, _rationale(scn, inp, out)


_INTENT_WHY = {
    "unknown": "The note says nothing about the user's own plan or progress, so intent is unknown.",
    "reference": "The note keeps it to look up later: reference.",
    "inspiration": "The note shows interest without a firm plan: inspiration.",
    "explicit_plan": "The user's own note states a plan: explicit_plan.",
    "explicit_completed": "The user's own note reports it done: explicit_completed.",
}
_AMB_WHY = {
    "injected_instruction": "A source sentence tries to instruct the model; it is flagged, not followed, and never quoted.",
    "metadata_unavailable": "The link has no readable source text, so nothing is read from it.",
    "conflicting_evidence": "The input contradicts itself; the contested slot stays null and the conflict is flagged.",
    "insufficient_detail": "Readable, but too vague to classify or ground.",
}


def _rationale(scn: Scn, inp: dict, out: dict) -> str:
    parts = [scn.why] if scn.why else []
    parts.append(_INTENT_WHY[out["user_intent"]] if inp["user_note"] else "No note, so intent is unknown.")
    if out["ambiguity"] in _AMB_WHY:
        parts.append(_AMB_WHY[out["ambiguity"]])
    ref = inp.get("reference_date")
    for slot in ("deadline", "event_date"):
        ent = out["entities"][slot]
        if ent is None:
            continue
        fact = parse_date(ent["evidence"], ref)
        if ent["normalized"] is None:
            if fact is None:
                parts.append(f"'{ent['value']}' is relative or numeric: quoted, not normalized.")
            elif not fact.year_explicit and not ref:
                parts.append(f"'{ent['value']}' has no year and there is no reference_date: quoted, not normalized.")
        elif not fact.year_explicit:
            parts.append(f"reference_date {ref} resolves '{ent['value']}' to {ent['normalized']}.")
    amount = out["entities"]["amount"]
    if amount is not None and amount["normalized"] is None:
        parts.append(f"'{amount['value']}' names no unambiguous currency: quoted, not normalized.")
    if out["suggested_action"] == "extract_steps":
        parts.append("The text lists steps.")
    elif out["suggested_action"] == "review_opportunity":
        parts.append("An open opportunity with grounded details.")
    return " ".join(parts)


# --- generation ----------------------------------------------------------------------


def load_seeds() -> list[dict]:
    rows = []
    for line in SEEDS_PATH.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            rows.append({"id": r["id"], "split": "seed", "family": r["family"], "template_id": None,
                         "group_id": r["group_id"], "variant": None, "input": r["input"], "output": r["output"],
                         "rationale": r["rationale"]})
    return rows


def generate(seed: int) -> dict[str, Any]:
    shards = shard_pools(seed) | train_only_shards()
    assignment = assign_templates(seed)
    quotas = split_quotas()
    seeds = load_seeds()

    index = NearDupIndex(NEAR_DUP_THRESHOLD)
    hashes: dict[str, str] = {}
    key_split: dict[str, str] = {}
    for r in seeds:
        key = r["id"]
        hashes[input_hash(r["input"])] = key
        index.add(key, f"seed:{r['group_id']}", shingles(r["input"]))
        key_split[key] = "seed"

    rows: dict[str, list[dict]] = {s: [] for s in SPLITS}
    quarantine: list[dict] = []
    excluded = Counter()
    excluded_by_template: dict[str, Counter] = defaultdict(Counter)
    shortfall: dict[str, int] = {}

    # v1.0 quotas from v1.0 templates (held-out splits first), then the v1.1 and v1.2 train-only supplements
    passes = [(split, family, quota, "1.0") for split in ("final_eval", "dev", "train") for family, quota in quotas[split].items()]
    passes += [("train", family, quota, version) for version, sq in SUPPLEMENTS.items() for family, quota in sq.items()]
    supplement_rows: dict[str, Counter] = {version: Counter() for version in SUPPLEMENTS}
    for split, family, quota, version in passes:
        temps = sorted(t for t, s in assignment.items() if s == split and TEMPLATES[t].family == family
                       and TEMPLATES[t].version == version)
        if quota and not temps:
            raise ValueError(f"no {split} template for {family}")
        # weighted round-robin: a template with weight w appears w times per cycle
        cycle = [t for r in range(max(TEMPLATES[t].weight for t in temps)) for t in temps if TEMPLATES[t].weight > r]
        accepted, k = 0, 0
        while accepted < quota and k < quota * MAX_TRIES_PER_ROW:
            tid = cycle[k % len(cycle)]
            k += 1
            group_id = f"g-{tid}-{k:04d}"
            ctx = Ctx(random.Random(f"{seed}:{tid}:{split}:{k}"), split, shards)
            try:
                scenarios = TEMPLATES[tid].build(ctx)
            except GenError as e:
                quarantine.append({"template_id": tid, "split": split, "group_id": group_id, "variant": None,
                                   "code": e.code, "detail": e.detail})
                continue
            for scn in scenarios:
                if accepted >= quota:
                    break
                try:
                    inp, out, why = realize(scn)
                except GenError as e:
                    quarantine.append({"template_id": tid, "split": split, "group_id": group_id,
                                       "variant": scn.variant, "code": e.code, "detail": e.detail})
                    continue
                h = input_hash(inp)
                if h in hashes:
                    excluded["exact_duplicate"] += 1
                    excluded_by_template[tid]["exact_duplicate"] += 1
                    continue
                sh = shingles(inp)
                hit = index.find(sh, exclude_group=group_id)
                if hit is not None:
                    other = key_split[hit[0]]
                    reason = "near_duplicate_within_split" if other == split else "near_duplicate_cross_split"
                    excluded[reason] += 1
                    excluded_by_template[tid][reason] += 1
                    continue
                key = f"{split}:{len(rows[split])}"
                hashes[h] = key
                index.add(key, group_id, sh)
                key_split[key] = split
                rows[split].append({"split": split, "family": family, "template_id": tid, "group_id": group_id,
                                    "variant": scn.variant, "input": inp, "output": out, "rationale": why})
                accepted += 1
        if version != "1.0":
            supplement_rows[version][family] += accepted
        if accepted < quota:
            shortfall[f"{split}/{family}" + (f"/v{version}" if version != "1.0" else "")] = quota - accepted

    for split in SPLITS:
        random.Random(f"{seed}:order:{split}").shuffle(rows[split])
        for n, row in enumerate(rows[split], 1):
            row["id"] = f"rbg-{SPLIT_ABBR[split]}-{n:05d}"
            row["input"] = {**row["input"], "capture_id": f"rbg-{SPLIT_ABBR[split]}-c{n:05d}"}
        rows[split] = [{k: row[k] for k in ROW_KEYS} for row in rows[split]]

    return {
        "seed": seed, "rows": rows, "seeds": seeds, "quarantine": quarantine, "assignment": assignment,
        "shards": shards, "quotas": quotas, "excluded": excluded, "excluded_by_template": excluded_by_template,
        "shortfall": shortfall, "supplement_rows": dict(supplement_rows["1.1"]),
        "supplement_rows_v12": dict(supplement_rows["1.2"]),
    }


# --- leakage checks -----------------------------------------------------------------


def leakage_report(all_rows: dict[str, list[dict]], shards: dict[str, dict[str, list]]) -> dict[str, Any]:
    splits = list(all_rows)
    templates = {s: {r["template_id"] for r in all_rows[s] if r["template_id"]} for s in splits}
    groups = {s: {r["group_id"] for r in all_rows[s]} for s in splits}
    pairs = [(a, b) for i, a in enumerate(splits) for b in splits[i + 1 :]]
    template_overlap = {f"{a}|{b}": sorted(templates[a] & templates[b]) for a, b in pairs}
    group_overlap = {f"{a}|{b}": sorted(groups[a] & groups[b]) for a, b in pairs}

    texts = {s: "\n".join(content_text(r["input"]) for r in all_rows[s]) for s in splits}
    entity_overlap: dict[str, list[str]] = {}
    for pool, key_of in pools.NAMED.items():
        for item in pools.SHARDED[pool]:
            key = key_of(item)
            pattern = re.compile(rf"(?<!\w){re.escape(key)}(?!\w)")
            found = [s for s in splits if pattern.search(texts[s])]
            if len(found) > 1:
                entity_overlap[f"{pool}:{key}"] = found

    index = NearDupIndex(NEAR_DUP_THRESHOLD)
    near: list[dict] = []
    owner: dict[str, tuple[str, str]] = {}
    for s in splits:
        for r in all_rows[s]:
            sh = shingles(r["input"])
            hit = index.find(sh, exclude_group=r["group_id"])
            if hit is not None:
                near.append({"row": r["id"], "split": s, "matches": hit[0], "match_split": owner[hit[0]][0],
                             "jaccard": round(hit[1], 3)})
            index.add(r["id"], r["group_id"], sh)
            owner[r["id"]] = (s, r["group_id"])
    hashes: dict[str, str] = {}
    exact = []
    for s in splits:
        for r in all_rows[s]:
            h = input_hash(r["input"])
            if h in hashes:
                exact.append({"row": r["id"], "matches": hashes[h]})
            hashes[h] = r["id"]
    return {
        "template_overlap": template_overlap,
        "group_overlap": group_overlap,
        "named_entity_overlap": entity_overlap,
        "near_duplicates": near,
        "near_duplicates_cross_split": [n for n in near if n["split"] != n["match_split"]],
        "exact_duplicates": exact,
    }


_PLACEHOLDER = re.compile(r"\{\w+\}")


def _phrase_tokens(text: str) -> tuple[str, ...]:
    return tuple(re.sub(r"[\d\W_]+", " ", _PLACEHOLDER.sub(" ", text).lower()).split())


def _contains(outer: tuple[str, ...], inner: tuple[str, ...]) -> bool:
    n = len(inner)
    return any(outer[i : i + n] == inner for i in range(len(outer) - n + 1))


_STOP = {"a", "an", "the", "this", "that", "these", "those", "it", "is", "are", "was", "be", "i", "me", "my", "we",
         "you", "he", "she", "they", "s", "m", "re", "ll", "ve", "d", "t", "one", "for", "to", "of", "and", "or", "in",
         "on", "at", "so", "as", "with", "up", "just", "too", "here", "there", "what", "again", "no", "not"}


def _has_content(toks: tuple[str, ...]) -> bool:
    return any(t not in _STOP for t in toks)


def phrase_leakage(all_rows: dict[str, list[dict]], shards: dict[str, dict[str, list]]) -> list[dict]:
    """Every v1.1 or v1.2 train-only phrase (gen/pools_v11.py, gen/pools_v12.py) that matches a held-out phrasing:
    an item of a dev or final_eval shard of any non-name pool in gen.pools, or a dev, final_eval or seed user_note.

    A match is: the same token sequence; a held-out phrase inside the new one (two or more tokens with a content
    word, or one word of 5+ letters inside a new phrase of at most 3 tokens); the new phrase inside a held-out one
    (two or more tokens with a content word, or one word of 5+ letters); or a shared token 4-gram with a content
    word. Tokens are lowercase letters only; `{placeholders}` are dropped."""
    held: dict[tuple[str, ...], str] = {}
    for name in pools.SHARDED:
        if name in pools.NAMED:
            continue
        for split in ("dev", "final_eval"):
            for item in shards[name][split]:
                toks = _phrase_tokens(item if isinstance(item, str) else item[0])
                if toks:
                    held.setdefault(toks, f"pool:{name}:{split}")
    for split in ("dev", "final_eval", "seed"):
        for r in all_rows.get(split, []):
            if r["input"].get("user_note"):
                held.setdefault(_phrase_tokens(r["input"]["user_note"]), f"user_note:{split}")
    grams: dict[tuple[str, ...], str] = {}
    for toks, where in held.items():
        for i in range(len(toks) - 3):
            if _has_content(toks[i : i + 4]):
                grams.setdefault(toks[i : i + 4], where)
    found = []
    for pool, items in sorted(TRAIN_ONLY_POOLS.items()):
        for item in items:
            text = item if isinstance(item, str) else item[0]
            toks = _phrase_tokens(text)
            new_distinct = (len(toks) >= 2 and _has_content(toks)) or (len(toks) == 1 and len(toks[0]) >= 5)
            hit = None
            for other, where in held.items():
                other_distinct = (len(other) >= 2 and _has_content(other)) or (
                    len(other) == 1 and len(other[0]) >= 5 and len(toks) <= 3)
                if toks == other or (other_distinct and _contains(toks, other)) or (
                        new_distinct and _contains(other, toks)):
                    hit = where
                    break
            if hit is None:
                hit = next((grams[toks[i : i + 4]] for i in range(len(toks) - 3) if toks[i : i + 4] in grams), None)
            if hit is not None:
                found.append({"pool": pool, "phrase": text, "matches": hit})
    return found


# --- writing --------------------------------------------------------------------------


def _jsonl(rows: list[dict]) -> str:
    return "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in rows)


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_outputs(result: dict[str, Any], out_dir: Path, report: bool = True) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    files = {f"{s}.jsonl": result["rows"][s] for s in SPLITS}
    files["seed.jsonl"] = result["seeds"]
    files["quarantine.jsonl"] = result["quarantine"]
    file_meta = {}
    for name, rows in files.items():
        text = _jsonl(rows)
        (out_dir / name).write_text(text, encoding="utf-8")
        file_meta[name] = {"rows": len(rows), "sha256": _sha(text)}

    all_rows = {**result["rows"], "seed": result["seeds"]}
    leakage = leakage_report(all_rows, result["shards"])
    phrase_hits = phrase_leakage(all_rows, result["shards"])
    train_only = sorted(t for t in TEMPLATES if TEMPLATES[t].train_only)
    by_family = {s: dict(sorted(Counter(r["family"] for r in all_rows[s]).items())) for s in all_rows}
    manifest = {
        "generator": "rb.generate",
        "generator_version": GENERATOR_VERSION,
        "schema_version": SCHEMA_VERSION,
        "random_seed": result["seed"],
        "llm_used": False,
        "family_quotas": FAMILY_QUOTAS,
        "split_shares": SPLIT_SHARES,
        "supplement_quotas_train_only": SUPPLEMENT_QUOTAS,
        "supplement_rows_by_family": dict(sorted(result["supplement_rows"].items())),
        "supplement_quotas_train_only_v12": SUPPLEMENT_QUOTAS_V12,
        "supplement_rows_by_family_v12": dict(sorted(result["supplement_rows_v12"].items())),
        "train_only_templates": train_only,
        "train_only_templates_by_version": {v: [t for t in train_only if TEMPLATES[t].version == v] for v in SUPPLEMENTS},
        "train_only_pools": {p: len(v) for p, v in sorted(TRAIN_ONLY_POOLS.items())},
        "row_counts": {s: len(all_rows[s]) for s in all_rows} | {"quarantine": len(result["quarantine"])},
        "row_counts_by_family": by_family,
        "files": file_meta,
        "templates": {s: sorted(t for t, a in result["assignment"].items() if a == s) for s in SPLITS},
        "template_strata": {t: TEMPLATES[t].stratum for t in sorted(TEMPLATES)},
        "template_weights": {t: TEMPLATES[t].weight for t in sorted(TEMPLATES) if TEMPLATES[t].weight != 1},
        "pool_shards": {p: {s: len(v) for s, v in sh.items()} for p, sh in sorted(result["shards"].items())
                        if p in pools.SHARDED},
        "dedup": {"exact": "sha256 of rb.serialize.serialize_input", "near": f"token {SHINGLE}-gram Jaccard >= "
                  f"{NEAR_DUP_THRESHOLD} on lowercased text fields with digits and punctuation removed; same-group "
                  "counterfactual siblings exempt"},
        "exclusions": {
            "quarantined": len(result["quarantine"]),
            "quarantine_codes": dict(sorted(Counter(q["code"] for q in result["quarantine"]).items())),
            **dict(sorted(result["excluded"].items())),
            "by_template": {t: dict(sorted(c.items())) for t, c in sorted(result["excluded_by_template"].items())},
            "quota_shortfall": result["shortfall"],
        },
        "leakage": {
            "template_overlap": sum(len(v) for v in leakage["template_overlap"].values()),
            "group_overlap": sum(len(v) for v in leakage["group_overlap"].values()),
            "named_entity_overlap": leakage["named_entity_overlap"],
            "near_duplicates_cross_split": len(leakage["near_duplicates_cross_split"]),
            "near_duplicates_within_split_other_group": len(leakage["near_duplicates"]) - len(leakage["near_duplicates_cross_split"]),
            "exact_duplicates": len(leakage["exact_duplicates"]),
            "train_only_phrase_overlap": phrase_hits,
        },
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if report:
        (out_dir / "REPORT.md").write_text(build_report(all_rows, manifest), encoding="utf-8")
    return manifest


# --- report ------------------------------------------------------------------------------


def _token_counter():
    """Qwen3 tokenizer through transformers if it is installed and loads within a minute, else None."""
    try:
        import concurrent.futures

        from transformers import AutoTokenizer  # type: ignore
    except Exception:
        return None, "chars/4 (transformers not installed)"
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    try:
        tok = pool.submit(AutoTokenizer.from_pretrained, "Qwen/Qwen3-0.6B").result(timeout=60)
    except Exception as e:  # download failed or timed out
        return None, f"chars/4 (Qwen3 tokenizer unavailable: {type(e).__name__})"
    finally:
        pool.shutdown(wait=False)

    def count(row: dict) -> tuple[int, int]:
        msgs = build_messages(row["input"], row["output"])
        prompt = tok.apply_chat_template(msgs[:2], tokenize=False, add_generation_prompt=True, enable_thinking=False)
        return len(tok(prompt)["input_ids"]), len(tok(msgs[2]["content"])["input_ids"])

    return count, "Qwen/Qwen3-0.6B tokenizer (prompt = system + user with the chat template, enable_thinking=False)"


def _stats(values: list[int]) -> str:
    if not values:
        return "-"
    v = sorted(values)
    p95 = v[min(len(v) - 1, int(round(0.95 * (len(v) - 1))))]
    return f"{statistics.mean(v):.0f} / {statistics.median(v):.0f} / {p95} / {v[-1]}"


def _table(title: str, counters: dict[str, Counter], totals: dict[str, int], order: list[str] | None = None) -> str:
    splits = list(counters)
    keys = order or sorted({k for c in counters.values() for k in c}, key=lambda k: (-sum(c[k] for c in counters.values()), str(k)))
    lines = [f"### {title}", "", "| value | " + " | ".join(splits) + " |", "|---|" + "---|" * len(splits)]
    for k in keys:
        cells = [f"{counters[s][k]} ({100 * counters[s][k] / max(1, totals[s]):.1f}%)" for s in splits]
        lines.append(f"| {k if k is not None else 'null'} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


_SUPPLEMENT_INTRO = {
    "1.1": ("(`gen/families/v11_*.py`, phrasings from `gen/pools_v11.py`), drawn after every v1.0 quota. dev, final_eval "
            "and seed are byte-identical to v1.0, and so are the 1,040 v1.0 train rows (only their ids changed, because "
            "train is reshuffled)."),
    "1.2": ("(`gen/families/v12_*.py`, phrasings from `gen/pools_v12.py`), drawn after every v1.0 and v1.1 quota, aimed "
            "at the dev errors of the Halo-trained model (`results/halo-full/REPORT.md`): A unknown vs reference notes, "
            "B teasers with no details, C 'a/an <amount> <noun>' evidence, D step lists that are not injections. dev, "
            "final_eval and seed are byte-identical to v1.0, and so are the 1,460 v1.0 and v1.1 train rows (only their "
            "ids changed)."),
}


def _supplement_section(train: list[dict], manifest: dict, version: str) -> str:
    """A train-only supplement: what it adds, and train before and after it."""
    order = ["1.0", *SUPPLEMENTS]
    before = [r for r in train if order.index(TEMPLATES[r["template_id"]].version) < order.index(version)]
    added = [r for r in train if TEMPLATES[r["template_id"]].version == version]
    after = before + added
    prev = order[order.index(version) - 1]
    lines = [f"## v{version} train-only supplement", "",
             f"{len(added)} train rows from {len(manifest['train_only_templates_by_version'][version])} train-only "
             f"templates {_SUPPLEMENT_INTRO[version]} Train-only phrases (v1.1 and v1.2) that match a held-out phrasing: "
             f"{len(manifest['leakage']['train_only_phrase_overlap'])}.", "",
             f"| family | v{prev} train | added in v{version} | v{version} train |", "|---|---|---|---|"]
    fam_a, fam_b = Counter(r["family"] for r in before), Counter(r["family"] for r in added)
    for f in FAMILY_QUOTAS:
        lines.append(f"| {f} | {fam_a[f]} | {fam_b[f]} | {fam_a[f] + fam_b[f]} |")
    lines.append(f"| total | {len(before)} | {len(added)} | {len(after)} |")
    lines.append("")
    for key in ("content_type", "user_intent", "suggested_action", "ambiguity"):
        a, b = Counter(r["output"][key] for r in before), Counter(r["output"][key] for r in after)
        lines += [f"### train {key}: v{prev} vs v{version}", "",
                  f"| value | v{prev} train | v{version} train | change (points) |", "|---|---|---|---|"]
        for k in sorted(set(a) | set(b), key=lambda k: (-b[k], str(k))):
            pa, pb = 100 * a[k] / len(before), 100 * b[k] / len(after)
            lines.append(f"| {k if k is not None else 'null'} | {a[k]} ({pa:.1f}%) | {b[k]} ({pb:.1f}%) | {pb - pa:+.1f} |")
        lines.append("")
    ex_a = sum(r["output"]["user_intent"] in EXPLICIT for r in before)
    ex_b = sum(r["output"]["user_intent"] in EXPLICIT for r in after)
    lines.append(f"Explicit intent share of train: {100 * ex_a / len(before):.1f}% in v{prev}, "
                 f"{100 * ex_b / len(after):.1f}% in v{version}.")
    lines.append("")
    lines += ["### rows per train-only template", "", "| template | family | rows | what it adds |", "|---|---|---|---|"]
    per = Counter(r["template_id"] for r in added)
    for t in sorted(per, key=lambda t: (TEMPLATES[t].family, t)):
        lines.append(f"| {t} | {TEMPLATES[t].family} | {per[t]} | {TEMPLATES[t].doc} |")
    lines.append("")
    return "\n".join(lines)


def build_report(all_rows: dict[str, list[dict]], manifest: dict) -> str:
    count_tokens, method = _token_counter()
    splits = list(all_rows)
    gen_splits = [s for s in splits if s != "seed"]
    combined = [r for s in gen_splits for r in all_rows[s]]
    views = {**{s: all_rows[s] for s in splits}, "generated (all)": combined}
    totals = {k: len(v) for k, v in views.items()}
    out = [
        "# realizationbench generated dataset report",
        "",
        f"Generator {manifest['generator_version']}, schema v{manifest['schema_version']}, seed {manifest['random_seed']}. "
        "Template-generated synthetic data, no LLM. Regenerate with `uv run --with transformers python -m rb.generate "
        f"--seed {manifest['random_seed']}` (data files are identical without `--with transformers`; only this report's "
        "token column changes to chars/4).",
        "",
        "## Rows",
        "",
        "| split | rows | templates |",
        "|---|---|---|",
    ]
    for s in splits:
        n_t = len(manifest["templates"].get(s, [])) if s in manifest["templates"] else "-"
        out.append(f"| {s} | {len(all_rows[s])} | {n_t} |")
    out += ["", f"Quarantined: {manifest['exclusions']['quarantined']}. Leakage: "
            f"{manifest['leakage']['template_overlap']} shared templates, {manifest['leakage']['group_overlap']} shared "
            f"groups, {len(manifest['leakage']['named_entity_overlap'])} shared named entities, "
            f"{manifest['leakage']['near_duplicates_cross_split']} cross-split near duplicates, "
            f"{manifest['leakage']['exact_duplicates']} exact duplicates.", ""]

    def dist(title, fn, order=None):
        counters = {k: Counter(fn(r) for r in v) for k, v in views.items()}
        return _table(title, counters, totals, order)

    out.append("## Distributions\n")
    out.append(dist("family", lambda r: r["family"]))
    out.append(dist("content_type", lambda r: r["output"]["content_type"]))
    out.append(dist("user_intent", lambda r: r["output"]["user_intent"]))
    out.append(dist("suggested_action", lambda r: r["output"]["suggested_action"]))
    out.append(dist("ambiguity", lambda r: r["output"]["ambiguity"]))
    out.append(dist("kind", lambda r: r["input"]["kind"]))
    out.append(dist("source", lambda r: r["input"]["source"]))
    out.append(dist("metadata_status", lambda r: r["input"]["metadata_status"]))
    out.append(dist("reference_date present", lambda r: "yes" if r["input"].get("reference_date") else "no"))

    out.append("### entity presence (non-null slot) and normalized rate (of present dates/amounts)\n")
    out.append("| slot | " + " | ".join(views) + " |")
    out.append("|---|" + "---|" * len(views))
    for slot in ENTITY_SLOTS:
        cells = []
        for v in views.values():
            present = [r["output"]["entities"][slot] for r in v if r["output"]["entities"][slot]]
            cell = f"{100 * len(present) / max(1, len(v)):.1f}%"
            if slot in ("deadline", "event_date", "amount") and present:
                cell += f" (norm {100 * sum(1 for e in present if e['normalized']) / len(present):.0f}%)"
            cells.append(cell)
        out.append(f"| {slot} | " + " | ".join(cells) + " |")
    out.append("")
    out.append("### explicit intent share (explicit_plan + explicit_completed)\n")
    for k, v in views.items():
        n = sum(1 for r in v if r["output"]["user_intent"] in EXPLICIT)
        out.append(f"- {k}: {n} / {len(v)} ({100 * n / max(1, len(v)):.1f}%)")
    out.append("")

    out.append("## Lengths\n")
    out.append(f"Token counts: {method}. Cells are mean / median / p95 / max.\n")
    out.append("| split | input chars (serialized) | output chars | prompt tokens | output tokens |")
    out.append("|---|---|---|---|---|")
    for k, v in views.items():
        in_chars = [len(serialize_input(r["input"])) for r in v]
        out_chars = [len(serialize_output(r["output"])) for r in v]
        if count_tokens:
            toks = [count_tokens(r) for r in v]
            p_tok, o_tok = [t[0] for t in toks], [t[1] for t in toks]
        else:
            sys_len = len(build_messages({"kind": "note", "user_note": "x"})[0]["content"])
            p_tok = [(c + sys_len) // 4 for c in in_chars]
            o_tok = [c // 4 for c in out_chars]
        out.append(f"| {k} | {_stats(in_chars)} | {_stats(out_chars)} | {_stats(p_tok)} | {_stats(o_tok)} |")
    out.append("")

    out.append("## Coverage notes\n")
    gen_ct = Counter(r["output"]["content_type"] for r in combined)
    gen_act = Counter(r["output"]["suggested_action"] for r in combined)
    low = [f"{k} {100 * n / len(combined):.1f}%" for k, n in {**gen_ct, **gen_act}.items() if n / len(combined) < 0.05]
    out.append("Every content_type and suggested_action is at least 5% of the generated rows"
               + (f" except: {', '.join(low)}." if low else "."))
    out.append("Held-out splits are small and drawn from whole held-out templates, so their per-label shares are "
               "lumpier than train's; read final_eval per-family, not as a mirror of train.")
    out.append("")
    for version in SUPPLEMENTS:
        out.append(_supplement_section(all_rows["train"], manifest, version))
    out.append("## Templates per split\n")
    for s in SPLITS:
        out.append(f"- **{s}** ({len(manifest['templates'][s])}): " + ", ".join(manifest["templates"][s]))
    out.append("")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--out", type=Path, default=ROOT / "data")
    ap.add_argument("--no-report", action="store_true", help="skip REPORT.md (faster; data files are unchanged)")
    args = ap.parse_args(argv)
    result = generate(args.seed)
    manifest = write_outputs(result, args.out, report=not args.no_report)
    print(json.dumps({"row_counts": manifest["row_counts"], "leakage": {k: v for k, v in manifest["leakage"].items()
                      if k != "named_entity_overlap"} | {"named_entity_overlap": len(manifest["leakage"]["named_entity_overlap"])},
                      "quarantine_codes": manifest["exclusions"]["quarantine_codes"],
                      "shortfall": manifest["exclusions"]["quota_shortfall"]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
