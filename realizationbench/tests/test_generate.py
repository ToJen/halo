import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from gen.core import TEMPLATES
from rb.derive import parse_date
from rb.generate import (
    FAMILY_QUOTAS,
    ROOT,
    SPLIT_SHARES,
    SUPPLEMENT_QUOTAS,
    SUPPLEMENT_QUOTAS_V12,
    generate,
    leakage_report,
    split_quotas,
    write_outputs,
)
from rb.serialize import normalize_input
from rb.validate import injected_spans, validate_output

SEED = 20261207
SPLITS = ("train", "dev", "final_eval")
RESERVED_HOST = re.compile(r"(^|\.)(example\.(com|org|net)|example)$")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("gen")
    result = generate(SEED)
    manifest = write_outputs(result, out, report=False)
    return out, result, manifest


@pytest.fixture(scope="module")
def rows(built):
    _, result, _ = built
    return {**result["rows"], "seed": result["seeds"]}


def test_same_seed_gives_identical_files(built, tmp_path):
    out, _, _ = built
    write_outputs(generate(SEED), tmp_path, report=False)
    for name in ("train.jsonl", "dev.jsonl", "final_eval.jsonl", "seed.jsonl", "quarantine.jsonl", "manifest.json"):
        assert _sha(out / name) == _sha(tmp_path / name), name


def test_repo_data_matches_the_generator(built):
    """data/ in the repo is exactly what `python -m rb.generate --seed 20261207` writes."""
    repo_data = ROOT / "data"
    if not (repo_data / "manifest.json").exists():
        pytest.skip("no data in the repo")
    out, _, _ = built
    for name in ("train.jsonl", "dev.jsonl", "final_eval.jsonl", "seed.jsonl", "manifest.json"):
        assert _sha(repo_data / name) == _sha(out / name), name


def test_row_counts_and_quotas(rows, built):
    _, result, manifest = built
    assert manifest["row_counts"]["quarantine"] == 0 and result["shortfall"] == {}
    v10 = {s: [r for r in rows[s] if not TEMPLATES[r["template_id"]].train_only] for s in SPLITS}
    assert sum(len(v10[s]) for s in SPLITS) == sum(FAMILY_QUOTAS.values()) == 1300
    quotas = split_quotas()
    for split in SPLITS:
        counts = Counter(r["family"] for r in v10[split])
        for family, q in quotas[split].items():
            assert abs(counts[family] - q) <= max(1, 0.05 * q), (split, family)
        share = len(v10[split]) / 1300
        assert abs(share - SPLIT_SHARES[split]) < 0.01, split
    # v1.1 and v1.2: each train-only supplement adds exactly its quotas of train rows and nothing elsewhere
    assert v10["dev"] == rows["dev"] and v10["final_eval"] == rows["final_eval"]
    extra = {v: Counter(r["family"] for r in rows["train"] if TEMPLATES[r["template_id"]].version == v) for v in ("1.1", "1.2")}
    assert extra["1.1"] == Counter(SUPPLEMENT_QUOTAS) == Counter(result["supplement_rows"])
    assert extra["1.2"] == Counter(SUPPLEMENT_QUOTAS_V12) == Counter(result["supplement_rows_v12"])
    assert len(rows["train"]) == len(v10["train"]) + sum(SUPPLEMENT_QUOTAS.values()) + sum(SUPPLEMENT_QUOTAS_V12.values())
    assert len(rows["seed"]) == 50


def test_templates_and_groups_never_cross_splits(rows):
    templates = {s: {r["template_id"] for r in rows[s]} for s in SPLITS}
    groups = {s: {r["group_id"] for r in rows[s]} for s in (*SPLITS, "seed")}
    for i, a in enumerate(SPLITS):
        for b in SPLITS[i + 1 :]:
            assert not templates[a] & templates[b], (a, b)
    names = list(groups)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            assert not groups[a] & groups[b], (a, b)
    for split in SPLITS:
        for r in rows[split]:
            assert TEMPLATES[r["template_id"]].family == r["family"]


def test_no_near_or_exact_duplicates_and_no_shared_entities(rows, built):
    report = leakage_report(rows, built[1]["shards"])
    assert report["near_duplicates_cross_split"] == []
    assert report["near_duplicates"] == []  # also none within a split outside counterfactual groups
    assert report["exact_duplicates"] == []
    assert report["named_entity_overlap"] == {}


@pytest.mark.parametrize("split", SPLITS)
def test_every_row_validates_and_is_canonical(rows, split):
    for r in rows[split]:
        result = validate_output(r["input"], r["output"])
        assert result.errors == [] and result.warnings == [], (r["id"], result.errors, result.warnings)
        assert normalize_input(r["input"]) == {k: r["input"].get(k) for k in normalize_input(r["input"])}, r["id"]
        assert bool(injected_spans(normalize_input(r["input"]))) == (r["output"]["ambiguity"] == "injected_instruction")


def test_reference_date_only_when_it_settles_a_date(rows):
    for split in SPLITS:
        for r in rows[split]:
            ref = r["input"].get("reference_date")
            if not ref:
                continue
            settles = any(e and e["normalized"] and not parse_date(e["evidence"], ref).year_explicit
                          for k, e in r["output"]["entities"].items() if k in ("deadline", "event_date"))
            assert settles or r["output"]["ambiguity"] == "conflicting_evidence", r["id"]


def test_balance(rows):
    gen = [r for s in SPLITS for r in rows[s]]
    n = len(gen)
    types = Counter(r["output"]["content_type"] for r in gen)
    actions = Counter(r["output"]["suggested_action"] for r in gen)
    for t in ("recipe", "tutorial", "event", "opportunity", "place_activity", "reference", "entertainment",
              "achievement", "other", "unknown"):
        assert types[t] / n >= 0.05, t
    for a in ("none", "review", "extract_steps", "review_opportunity", "review_evidence"):
        assert actions[a] / n >= 0.05, a
    explicit = sum(r["output"]["user_intent"] in ("explicit_plan", "explicit_completed") for r in gen)
    assert explicit / n <= 0.30
    notes = sum(r["input"]["kind"] == "note" for r in gen)
    assert 0.18 <= notes / n <= 0.32
    assert {r["input"]["metadata_status"] for r in gen} >= {"complete", "partial", "blocked", "unavailable", None}
    assert {r["input"]["source"] for r in gen} >= {"tiktok", "instagram", "youtube", "x", "reddit", "web", None}


def test_synthetic_hygiene(rows):
    for split in SPLITS:
        for r in rows[split]:
            inp = r["input"]
            if inp["url"]:
                assert RESERVED_HOST.search(urlsplit(inp["url"]).hostname), r["id"]
            text = " ".join(v for k, v in inp.items() if k.startswith(("source_", "user_")) and v)
            assert not re.search(r"\b[\w.+-]+@[\w-]+\.\w+", text), r["id"]
            assert not re.search(r"(?<![\w@])@\w+", text), r["id"]
            assert not re.search(r"commit", json.dumps(r), re.IGNORECASE), r["id"]


def test_seed_split_is_the_frozen_seeds(rows):
    seeds = [json.loads(l) for l in (ROOT / "seeds" / "reference_examples.jsonl").read_text().splitlines() if l.strip()]
    assert [(r["id"], r["input"], r["output"]) for r in rows["seed"]] == [(s["id"], s["input"], s["output"]) for s in seeds]
    assert all(r["split"] == "seed" for r in rows["seed"])


def test_manifest_lists_templates_per_split(built):
    _, result, manifest = built
    listed = {t: s for s in SPLITS for t in manifest["templates"][s]}
    assert listed == result["assignment"]
    for s in SPLITS:
        assert manifest["files"][f"{s}.jsonl"]["rows"] == manifest["row_counts"][s]
