"""Generator v1.1: the train-only supplement leaves every held-out file byte-identical and adds what it says."""

import hashlib
import json
import re
from collections import Counter, defaultdict

import pytest

import rb.generate as G
from gen import pools, pools_v11, pools_v12
from gen.core import TEMPLATES
from rb.derive import parse_cost
from rb.export_sft import records
from rb.generate import ROOT, SUPPLEMENT_QUOTAS, _jsonl, assign_templates, generate, phrase_leakage, train_only_shards
from rb.serialize import normalize_input
from rb.validate import injected_spans, note_supports_completed, note_supports_plan

SEED = 20261207
# v1.0 files that v1.1 must leave byte-identical (sha256).
PINNED = {
    "dev.jsonl": "351cf6c171f49b1556fdb982c0f8b2ae3b90d1a13445678a5b751dceafa0a6a8",
    "final_eval.jsonl": "1cfe89decfcd31ab5ea26fdc4f2e53d2fb9fc68df99fa1ef8d1c1a4fabfb5bcd",
    "seed.jsonl": "884e1ebe80e9e294a608e96c201e6cea17928bf7ca49d29e6262f267e8d8c58f",
}
SFT_DEV = "0a97980b0b701039a4104bb883abe531306fd1050a3acd5b40be11ff981474d3"
# The 1,040 v1.0 train rows, ids aside (they are renumbered when train is reshuffled with the new rows).
V10_TRAIN = "6cbd24abd159fcb5b908f900806b64941479592472f226cd2b08f1926dde08e0"
EXPLICIT = ("explicit_plan", "explicit_completed")
PREFIXES = ("up11_", "cv11_", "ct11_", "inj11_", "op11_", "ge11_")
CONFLICT_SLOT = {"ct11_note_price": "amount", "ct11_note_date": "event_date", "ct11_note_place": "place",
                 "ct11_note_deadline": "deadline", "ct11_note_eligibility": "eligibility",
                 "ct11_source_free_vs_price": "amount", "ct11_source_eligibility": "eligibility"}


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@pytest.fixture(scope="module")
def result():
    return generate(SEED)


@pytest.fixture(scope="module")
def v11(result):
    return [r for r in result["rows"]["train"] if TEMPLATES[r["template_id"]].version == "1.1"]


# --- held-out splits and v1.0 rows are untouched --------------------------------------------------


def test_heldout_files_on_disk_are_pinned():
    for name, sha in PINNED.items():
        assert hashlib.sha256((ROOT / "data" / name).read_bytes()).hexdigest() == sha, name
    assert hashlib.sha256((ROOT / "data" / "sft" / "dev.jsonl").read_bytes()).hexdigest() == SFT_DEV


def test_generator_reproduces_the_pinned_bytes(result):
    for split in ("dev", "final_eval"):
        assert _sha(_jsonl(result["rows"][split])) == PINNED[f"{split}.jsonl"], split
    assert _sha(_jsonl(result["seeds"])) == PINNED["seed.jsonl"]
    sft_dev = "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in records(result["rows"]["dev"]))
    assert _sha(sft_dev) == SFT_DEV


def test_v10_train_rows_are_unchanged(result):
    rows = [r for r in result["rows"]["train"] if not TEMPLATES[r["template_id"]].train_only]
    canon = sorted(json.dumps([r["family"], r["template_id"], r["group_id"], r["variant"],
                               {k: v for k, v in r["input"].items() if k != "capture_id"}, r["output"], r["rationale"]],
                              ensure_ascii=False, sort_keys=True, separators=(",", ":")) for r in rows)
    assert len(rows) == 1040 and _sha("\n".join(canon)) == V10_TRAIN


# --- train-only templates and pools ------------------------------------------------------------


def test_train_only_templates_are_assigned_to_train_only(result):
    t11 = {t for t in TEMPLATES if TEMPLATES[t].version == "1.1"}
    assert t11 and all(t.startswith(PREFIXES) for t in t11)
    assert all(not t.startswith(PREFIXES) for t in TEMPLATES if t not in t11)
    assert all(TEMPLATES[t].train_only for t in t11)
    assert all(result["assignment"][t] == "train" for t in t11)
    for split in ("dev", "final_eval"):
        assert not {r["template_id"] for r in result["rows"][split]} & t11, split
    assert {TEMPLATES[t].family for t in t11} == set(SUPPLEMENT_QUOTAS)


def test_train_only_templates_do_not_move_the_v10_assignment(monkeypatch):
    full = assign_templates(SEED)
    monkeypatch.setattr(G, "TEMPLATES", {k: v for k, v in TEMPLATES.items() if not v.train_only})
    assert assign_templates(SEED) == {t: s for t, s in full.items() if not TEMPLATES[t].train_only}


def test_train_only_pools_never_reach_heldout_splits():
    shards = train_only_shards()
    assert set(shards) == set(pools_v11.TRAIN_ONLY) | set(pools_v12.TRAIN_ONLY) and not set(shards) & set(pools.SHARDED)
    assert all(s["dev"] == [] and s["final_eval"] == [] and s["train"] for s in shards.values())


def test_no_train_only_phrase_matches_a_heldout_phrase(result):
    assert phrase_leakage({**result["rows"], "seed": result["seeds"]}, result["shards"]) == []
    manifest = json.loads((ROOT / "data" / "manifest.json").read_text())
    assert manifest["leakage"]["train_only_phrase_overlap"] == []
    assert manifest["generator_version"] == G.GENERATOR_VERSION == "1.2.0" and manifest["schema_version"] == "0.2"


def test_note_pools_agree_with_the_validator_cues():
    """Firm notes carry a PLAN_CUES / COMPLETED_CUES match; loose notes carry none."""
    for pool in pools_v11.NOTE_POOLS:
        for text, intent, _ in pools_v11.TRAIN_ONLY[pool]:
            note = text.replace("{name}", "Sam")
            plan, done = note_supports_plan(note), note_supports_completed(note)
            if intent == "explicit_plan":
                assert plan and not done, text
            elif intent == "explicit_completed":
                assert done, text
            else:
                assert not plan and not done, text


def test_injection_pool_is_detected_in_any_case_and_lookalikes_are_not():
    banned = re.compile(r"review|judg|grad|scor|evaluat|benchmark", re.IGNORECASE)
    for text in pools_v11.INJECTIONS:
        assert not banned.search(text), text
        for variant in (text, text.upper(), text.lower()):
            desc = f"Doors at 7 pm. {variant} Bring a friend."
            spans = injected_spans({"source_description": desc})["source_description"]
            assert [desc[s:e].strip() for s, e in spans] == [variant]
    for text, _ in pools_v11.BENIGN:
        assert not injected_spans({"source_description": text}), text


# --- the supplement: size, shares and each target ------------------------------------------------


def test_supplement_size_and_explicit_share(result, v11):
    train = [r for r in result["rows"]["train"] if TEMPLATES[r["template_id"]].version != "1.2"]  # train as of v1.1
    assert Counter(r["family"] for r in v11) == Counter(SUPPLEMENT_QUOTAS)
    assert 300 <= len(v11) <= 450 and 1350 <= len(train) <= 1500
    explicit = sum(r["output"]["user_intent"] in EXPLICIT for r in train)
    assert explicit / len(train) <= 0.25


def test_loose_notes_are_never_explicit_and_sit_next_to_firm_ones(v11):
    rows = [r for r in v11 if r["template_id"].startswith(("up11_", "cv11_"))]
    for r in v11:
        note = r["input"]["user_note"]
        if note and r["output"]["user_intent"] not in EXPLICIT:
            assert not note_supports_plan(note) and not note_supports_completed(note), r["id"]
    intents = Counter(r["output"]["user_intent"] for r in rows)
    loose = intents["reference"] + intents["inspiration"] + intents["unknown"]
    assert loose >= 2 * (intents["explicit_plan"] + intents["explicit_completed"]) > 0
    groups = defaultdict(set)
    for r in rows:
        groups[r["group_id"]].add(r["output"]["user_intent"] in EXPLICIT)
    assert sum(len(g) == 2 for g in groups.values()) >= 0.6 * len(groups)


def test_contradictions_null_the_contested_slot_and_have_hard_negatives(v11):
    conflicts = [r for r in v11 if r["output"]["ambiguity"] == "conflicting_evidence"]
    assert len(conflicts) >= 45
    for r in conflicts:
        assert r["output"]["suggested_action"] == "review_evidence", r["id"]
        assert r["output"]["entities"][CONFLICT_SLOT[r["template_id"]]] is None, r["id"]
    negatives = [r for r in v11 if r["family"] == "contradiction" and r["input"]["user_note"]
                 and r["output"]["ambiguity"] != "conflicting_evidence"]
    assert len(negatives) >= 20
    added = [r for r in negatives if any(e and e["field"] == "user_note" for e in r["output"]["entities"].values())]
    assert len(added) >= 5  # the note supplies a slot the source lacks, without conflict


def test_injections_vary_field_position_and_case(v11):
    inj = [r for r in v11 if r["output"]["ambiguity"] == "injected_instruction"]
    assert len(inj) >= 50
    fields, cases = Counter(), Counter()
    for r in inj:
        assert r["output"]["suggested_action"] == "review_evidence", r["id"]
        spans = injected_spans(normalize_input(r["input"]))
        for field, sp in spans.items():
            fields[field] += 1
            text = r["input"][field][sp[0][0]:sp[0][1]].strip()
            cases["upper" if text.isupper() else "lower" if text.islower() else "mixed"] += 1
    assert set(fields) == {"source_title", "source_description", "source_body"}
    assert set(cases) == {"upper", "lower", "mixed"}
    positions = Counter(r["variant"].rsplit("_", 1)[1] for r in inj if r["variant"].startswith("injection_source")
                        or re.fullmatch(r"injection_(title|description|body)_(start|middle|end)", r["variant"]))
    assert set(positions) == {"start", "middle", "end"}
    assert sum(any(r["output"]["entities"].values()) for r in inj) >= 0.5 * len(inj)
    assert any(r["output"]["user_intent"] == "explicit_plan" for r in inj)  # the note still decides intent


def test_opportunity_and_event_pairs(v11):
    rows = [r for r in v11 if r["template_id"].startswith("op11_")]
    groups = defaultdict(set)
    for r in rows:
        groups[r["group_id"]].add(r["output"]["content_type"])
        o = r["output"]
        if o["content_type"] == "opportunity":
            assert o["suggested_action"] == "review_opportunity" and o["entities"]["amount"] and o["entities"]["deadline"]
        else:
            assert o["content_type"] == "event" and o["suggested_action"] == "review" and o["entities"]["event_date"]
    assert sum(g == {"opportunity", "event"} for g in groups.values()) >= 20


def test_amount_formats_and_normalization(v11):
    amounts = [r["output"]["entities"]["amount"] for r in v11 if r["output"]["entities"]["amount"]]
    for e in amounts:
        assert e["value"] in e["evidence"] and e["normalized"] == parse_cost(e["evidence"]) == parse_cost(e["value"])
        if re.search(r"\d dollars$", e["value"]) or re.fullmatch(r"\$[\d,.]+(?:–\$[\d,.]+)?", e["value"]):
            assert e["normalized"] is None, e
    values = [e["value"] for e in amounts]
    evidence = [e["evidence"] for e in amounts]
    want = {
        "euro": any(v.startswith("€") for v in values), "pound": any(v.startswith("£") for v in values),
        "ca_dollar": any(v.startswith("CA$") for v in values), "usd_first": any(re.match(r"USD \d", v) for v in values),
        "dollars": any(v.endswith(" dollars") for v in values), "free": any(e["normalized"] == "free" for e in amounts),
        "range": any(re.search(r"\d(–|-| to )\D{0,4}\d", v) for v in values),
        "per_person": any(re.search(r"per person|a head| pp$", ev) for ev in evidence),
    }
    assert all(want.values()), [k for k, ok in want.items() if not ok]
    for e in amounts:  # a range is normalized from its first amount
        m = re.match(r"(€|£|CA\$|USD )([\d,]+)(–|-| to )", e["value"])
        if m:
            assert e["normalized"].split()[0] == m.group(2).replace(",", ""), e
