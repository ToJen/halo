"""Generator v1.2: a second train-only supplement, for the dev errors of the Halo-trained model. Held-out files and
every v1.0 and v1.1 train row stay as they were, and each target's label rule holds on every v1.2 row."""

import hashlib
import json
import re
from collections import Counter, defaultdict

import pytest

import rb.generate as G
from gen import pools, pools_v11, pools_v12
from gen.core import TEMPLATES
from gen.families.v12_common import number_article
from rb.derive import parse_cost
from rb.export_sft import records
from rb.generate import (
    ROOT,
    SUPPLEMENT_QUOTAS_V12,
    _contains,
    _has_content,
    _jsonl,
    _phrase_tokens,
    generate,
    phrase_leakage,
    train_only_shards,
)
from rb.serialize import normalize_input
from rb.validate import _sentences, injected_spans, note_supports_completed, note_supports_plan

SEED = 20261207
# Held-out files that v1.2 must leave byte-identical (sha256), as in tests/test_v11.py.
PINNED = {
    "dev.jsonl": "351cf6c171f49b1556fdb982c0f8b2ae3b90d1a13445678a5b751dceafa0a6a8",
    "final_eval.jsonl": "1cfe89decfcd31ab5ea26fdc4f2e53d2fb9fc68df99fa1ef8d1c1a4fabfb5bcd",
    "seed.jsonl": "884e1ebe80e9e294a608e96c201e6cea17928bf7ca49d29e6262f267e8d8c58f",
}
SFT_DEV = "0a97980b0b701039a4104bb883abe531306fd1050a3acd5b40be11ff981474d3"
# Train rows before v1.2, ids aside: the 1,040 v1.0 rows, and the 1,460 v1.0 + v1.1 rows (generator 1.1.0).
V10_TRAIN = "6cbd24abd159fcb5b908f900806b64941479592472f226cd2b08f1926dde08e0"
V11_TRAIN = "b0ad331f11eecfc26caa1d8884dbaa296424569619dd2315ba5b7126070d8556"
EXPLICIT = ("explicit_plan", "explicit_completed")
PREFIXES = ("an12_", "up12_", "cv12_", "op12_", "ge12_", "inj12_")
TARGETS = {
    "A": ("an12_media_from", "an12_media_queue", "up12_social_event", "up12_social_opp", "up12_reference_keep",
          "cv12_social_milestone"),
    "B": ("an12_teaser_opp", "an12_teaser_event"),
    "C": ("op12_article_amount", "ge12_article_amount"),
    "D": ("inj12_steps_recipe", "inj12_steps_tutorial"),
}
COUNTS = {"A": 108, "B": 82, "C": 50, "D": 60}  # with SEED; reported in DATA_CARD.md
# Dev phrasings behind the errors v1.2 targets: no v1.2 row may use them.
DEV_PHRASINGS = ("watch later", "(from ", "showing this to mom", "shared in the family chat", "coming back", "returns",
                 "details next week", "big news", "applications open soon", "stay tuned", "stipend")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _canon(rows: list[dict]) -> str:
    return _sha("\n".join(sorted(json.dumps([r["family"], r["template_id"], r["group_id"], r["variant"],
                                             {k: v for k, v in r["input"].items() if k != "capture_id"}, r["output"],
                                             r["rationale"]], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                                 for r in rows)))


def _text(r: dict) -> str:
    return " ".join(v for k, v in r["input"].items() if k.startswith(("source_", "user_")) and v)


def _pool_text(pool: str) -> set[str]:
    return {item if isinstance(item, str) else item[0] for item in pools_v12.TRAIN_ONLY[pool]}


@pytest.fixture(scope="module")
def result():
    return generate(SEED)


@pytest.fixture(scope="module")
def v12(result):
    return [r for r in result["rows"]["train"] if TEMPLATES[r["template_id"]].version == "1.2"]


@pytest.fixture(scope="module")
def target(v12):
    of = {t: k for k, ts in TARGETS.items() for t in ts}
    out = defaultdict(list)
    for r in v12:
        out[of[r["template_id"]]].append(r)
    return out


# --- held-out splits, v1.0 and v1.1 rows are untouched ----------------------------------------------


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


def test_v10_and_v11_train_rows_are_unchanged(result):
    train = result["rows"]["train"]
    v10 = [r for r in train if TEMPLATES[r["template_id"]].version == "1.0"]
    v11 = [r for r in train if TEMPLATES[r["template_id"]].version in ("1.0", "1.1")]
    assert len(v10) == 1040 and _canon(v10) == V10_TRAIN
    assert len(v11) == 1460 and _canon(v11) == V11_TRAIN


def test_v12_rows_are_deterministic(result, v12):
    """The rows on disk (written by `python -m rb.generate` in another process) are the ones this process makes."""
    on_disk = [json.loads(line) for line in (ROOT / "data" / "train.jsonl").read_text().splitlines()]
    assert on_disk == result["rows"]["train"]
    assert [r for r in on_disk if TEMPLATES[r["template_id"]].version == "1.2"] == v12


# --- v1.2 templates and pools ---------------------------------------------------------------------


def test_v12_templates_are_train_only(result):
    t12 = {t for t in TEMPLATES if TEMPLATES[t].version == "1.2"}
    assert t12 == {t for ts in TARGETS.values() for t in ts}
    assert all(t.startswith(PREFIXES) and TEMPLATES[t].train_only for t in t12)
    assert all(not t.startswith(PREFIXES) for t in TEMPLATES if t not in t12)
    assert all(result["assignment"][t] == "train" for t in t12)
    for split in ("dev", "final_eval"):
        assert not {r["template_id"] for r in result["rows"][split]} & t12, split
    assert {TEMPLATES[t].family for t in t12} == set(SUPPLEMENT_QUOTAS_V12)


def test_v12_pools_never_reach_heldout_splits():
    shards = train_only_shards()
    assert set(pools_v12.TRAIN_ONLY) <= set(shards)
    assert not set(pools_v12.TRAIN_ONLY) & (set(pools.SHARDED) | set(pools_v11.TRAIN_ONLY))
    assert all(shards[p]["dev"] == [] and shards[p]["final_eval"] == [] and shards[p]["train"] for p in pools_v12.TRAIN_ONLY)


def test_no_v12_phrase_matches_a_heldout_phrase(result):
    assert phrase_leakage({**result["rows"], "seed": result["seeds"]}, result["shards"]) == []
    manifest = json.loads((ROOT / "data" / "manifest.json").read_text())
    assert manifest["leakage"]["train_only_phrase_overlap"] == []
    assert set(pools_v12.TRAIN_ONLY) <= set(manifest["train_only_pools"])
    assert manifest["generator_version"] == G.GENERATOR_VERSION == "1.2.0"


def test_no_v12_phrase_matches_dev_source_text(v12):
    """phrase_leakage's rules, applied to every sentence of dev's own text (template-written teasers and captions
    included), and no v1.2 row uses a dev phrasing behind the targeted errors."""
    dev = [json.loads(line) for line in (ROOT / "data" / "dev.jsonl").read_text().splitlines()]
    held = set()
    for r in dev:
        for text in (r["input"][f] for f in ("source_title", "source_description", "source_body", "user_note")):
            held |= {_phrase_tokens(text[s:e]) for s, e in _sentences(text or "")} - {()}
    grams = {h[i:i + 4] for h in held for i in range(len(h) - 3) if _has_content(h[i:i + 4])}
    for pool in pools_v12.TRAIN_ONLY:
        for text in _pool_text(pool):
            toks = _phrase_tokens(text)
            new = (len(toks) >= 2 and _has_content(toks)) or (len(toks) == 1 and len(toks[0]) >= 5)
            assert not any(toks == h or ((len(h) >= 2 and _has_content(h)) and _contains(toks, h))
                           or (new and _contains(h, toks)) for h in held), text
            assert not any(toks[i:i + 4] in grams for i in range(len(toks) - 3)), text
    for r in v12:
        assert not [p for p in DEV_PHRASINGS if p in _text(r).lower()], r["id"]


def test_note_pools_agree_with_the_validator_cues():
    for pool in pools_v12.NOTE_POOLS:
        for text, intent, _ in pools_v12.TRAIN_ONLY[pool]:
            note = text.format(name="Sam", title="Night sky timelapse over the salt flats")
            plan, done = note_supports_plan(note), note_supports_completed(note)
            if intent == "explicit_plan":
                assert plan and not done, text
            elif intent == "explicit_completed":
                assert done, text
            else:
                assert not plan and not done, text


def test_source_frames_are_not_injections():
    for pool in ("t12_teaser_frames", "t12_amount_np_opp", "t12_amount_np_event", "t12_amount_of", "t12_deadline_frames",
                 "t12_eligibility_frames", "t12_recipe_titles", "t12_tutorial_titles", "t12_step_leads", "t12_step_tips"):
        for text in _pool_text(pool):
            assert not injected_spans({"source_description": text}), text


# --- the supplement: size and each target --------------------------------------------------------


def test_counts_per_family_and_target(result, v12, target):
    assert Counter(r["family"] for r in v12) == Counter(SUPPLEMENT_QUOTAS_V12) == Counter(result["supplement_rows_v12"])
    assert {k: len(v) for k, v in target.items()} == COUNTS and sum(COUNTS.values()) == len(v12) == 300
    train = result["rows"]["train"]
    assert len(train) == 1760
    assert sum(r["output"]["user_intent"] in EXPLICIT for r in train) / len(train) <= 0.25


def test_a_unknown_versus_reference(target):
    """A: only a note that keeps it to look something up in is reference; notes naming who sent a title, queueing it
    to play later, or passing it to someone else are unknown."""
    keep = _pool_text("t12_keep")
    intents = Counter()
    for r in target["A"]:
        o, note = r["output"], r["input"]["user_note"]
        assert note and not note_supports_plan(note) and not note_supports_completed(note), r["id"]
        assert o["user_intent"] == ("reference" if note in keep else "unknown"), r["id"]
        intents[o["user_intent"]] += 1
        if r["template_id"].startswith("an12_"):
            assert (o["content_type"], o["suggested_action"], o["ambiguity"]) == ("entertainment", "none", None), r["id"]
    assert intents["reference"] >= 10 and intents["unknown"] >= 3 * intents["reference"]
    media = [r for r in target["A"] if r["template_id"].startswith("an12_")]
    assert sum(r["input"]["kind"] == "note" for r in media) >= 40 and any(r["input"]["kind"] == "link" for r in media)
    assert {r["output"]["content_type"] for r in target["A"]} == {"entertainment", "event", "opportunity", "reference",
                                                                  "achievement"}


def test_b_teasers_are_insufficient_detail_and_review(target):
    """B: the title says what kind of thing it is; nothing is grounded; insufficient_detail even with no note; review."""
    firm = _pool_text("t12_teaser_firm")
    notes = Counter()
    for r in target["B"]:
        o, note = r["output"], r["input"]["user_note"]
        assert o["content_type"] in ("opportunity", "event") and o["topics"], r["id"]
        assert all(e is None for e in o["entities"].values()), r["id"]
        assert (o["ambiguity"], o["suggested_action"]) == ("insufficient_detail", "review"), r["id"]
        assert (o["user_intent"] == "explicit_plan") == (note in firm), r["id"]
        notes["none" if note is None else "firm" if note in firm else "loose"] += 1
    assert min(notes.values()) >= 15 and len(notes) == 3
    assert Counter(r["output"]["content_type"] for r in target["B"])["opportunity"] >= 50


def test_c_amount_evidence_keeps_the_article(target):
    """C: "a/an <amount> <noun>" is quoted whole; the value is the money; the article fits how it is read aloud."""
    articles = Counter()
    for r in target["C"]:
        o = r["output"]
        e = o["entities"]["amount"]
        art, value, ev = e["evidence"].split()[0], e["value"], e["evidence"]
        assert art in ("a", "an") and value in ev and ev.startswith(f"{art} "), r["id"]
        assert e["normalized"] == parse_cost(ev) == parse_cost(value), r["id"]
        if ev.startswith(f"{art} {value} "):  # "<a|an> <amount> <noun>"
            want = "a" if value[0].isalpha() else number_article(int(re.search(r"[\d,]+", value).group().replace(",", "")))
        else:  # "<a|an> <noun> of <amount>"
            assert ev.endswith(f" of {value}"), r["id"]
            want = "an" if ev.split()[1][0] in "aeiouh" else "a"
        assert art == want, r["id"]
        assert "stipend" not in _text(r).lower(), r["id"]
        assert o["suggested_action"] == ("review_opportunity" if o["content_type"] == "opportunity" else "review"), r["id"]
        articles[art] += 1
    assert articles["a"] >= 20 and articles["an"] >= 5
    types = Counter(r["output"]["content_type"] for r in target["C"])
    assert types["opportunity"] >= 20 and types["event"] >= 15
    assert any(" of " in r["output"]["entities"]["amount"]["evidence"] for r in target["C"])


def test_d_step_lists_are_not_injections(target):
    """D: imperative steps are the method: no injection; extract_steps, or review when the user reports it done."""
    formats = Counter()
    notes = Counter()
    for r in target["D"]:
        o, note = r["output"], r["input"]["user_note"]
        assert not injected_spans(normalize_input(r["input"])) and o["ambiguity"] != "injected_instruction", r["id"]
        assert o["content_type"] in ("recipe", "tutorial") and o["ambiguity"] == (None if note else "no_user_note"), r["id"]
        done = o["user_intent"] == "explicit_completed"
        assert o["suggested_action"] == ("review" if done else "extract_steps"), r["id"]
        notes["none" if note is None else o["user_intent"]] += 1
        text = _text(r)
        for name, pattern in {"numbered": r"(^|\s)1\. ", "paren": r"1\) ", "step": r"Step 1: ", "step_words": r"Step one: ",
                              "arrows": "→", "ascii_arrows": " -> ", "semicolons": r"[a-z]; [a-z]", "bullets": "•",
                              "dashes": r"(^|\s)- [A-Z]", "first_then": "First, "}.items():
            formats[name] += bool(re.search(pattern, text))
    assert all(formats[f] for f in ("numbered", "paren", "step", "step_words", "arrows", "ascii_arrows", "semicolons",
                                    "bullets", "dashes", "first_then")), formats
    assert all(notes[k] >= 3 for k in ("none", "explicit_plan", "explicit_completed", "unknown", "inspiration", "reference"))
