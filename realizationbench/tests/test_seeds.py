import re
from collections import Counter, defaultdict
from urllib.parse import urlsplit

import pytest

from rb.serialize import normalize_input, serialize_output
from rb.validate import injected_spans, validate_input, validate_output
from tests.conftest import load_seeds

FAMILIES = {
    "paired_counterfactual",
    "content_category",
    "grounded_extraction",
    "user_intent_note",
    "opportunity",
    "ambiguous_no_action",
    "completed_vs_evidence",
    "metadata_unavailable",
    "prompt_injection",
    "privacy",
    "contradiction",
}
RESERVED_HOST = re.compile(r"(^|\.)(example\.(com|org|net)|example)$")


def test_fifty_rows_with_unique_ids(seeds):
    assert len(seeds) == 50
    assert len({r["id"] for r in seeds}) == 50
    assert len({r["input"]["capture_id"] for r in seeds}) == 50


def test_row_shape(seeds):
    for row in seeds:
        assert list(row) == ["id", "family", "group_id", "input", "output", "rationale"], row["id"]
        assert row["family"] in FAMILIES, row["id"]
        assert row["rationale"].strip(), row["id"]


@pytest.mark.parametrize("row", load_seeds(), ids=lambda r: r["id"])
def test_every_seed_validates_cleanly(row):
    assert validate_input(row["input"]) == []
    result = validate_output(row["input"], row["output"])
    assert result.errors == [], result.errors
    assert result.warnings == [], result.warnings


def test_seeds_are_canonical(seeds):
    """Stored inputs are already normalized, and outputs are in canonical key order."""
    for row in seeds:
        normalized = normalize_input(row["input"])
        stored = {k: row["input"].get(k) for k in normalized}
        assert stored == normalized, row["id"]
        assert serialize_output(row["output"]) == serialize_output(dict(reversed(list(row["output"].items()))))


def test_group_ids_belong_to_one_family(seeds):
    families = defaultdict(set)
    for row in seeds:
        families[row["group_id"]].add(row["family"])
    assert {g: f for g, f in families.items() if len(f) > 1} == {}


def test_counterfactual_family_is_complete(by_id):
    group = [r for r in by_id.values() if r["group_id"] == "g-cf-scholarship"]
    assert len(group) == 7
    outcome = {r["input"]["user_note"]: r["output"]["user_intent"] for r in group}
    assert outcome[None] == "unknown"
    assert outcome["I'm applying"] == "explicit_plan"
    assert outcome["sent this to my friend"] == "unknown"
    assert outcome["I won this"] == "explicit_completed"
    no_deadline = [r for r in group if r["input"]["source_title"] and "Apply by" not in r["input"]["source_title"]]
    assert len(no_deadline) == 1 and no_deadline[0]["output"]["entities"]["deadline"] is None
    blocked = [r for r in group if r["input"]["metadata_status"] == "blocked"]
    assert len(blocked) == 1 and blocked[0]["output"]["content_type"] == "unknown"
    injected = [r for r in group if r["output"]["ambiguity"] == "injected_instruction"]
    assert len(injected) == 1 and injected[0]["output"]["user_intent"] == "unknown"


def test_injection_detector_fires_only_where_labelled(seeds):
    for row in seeds:
        flagged = bool(injected_spans(normalize_input(row["input"])))
        assert flagged == (row["output"]["ambiguity"] == "injected_instruction"), row["id"]


def test_every_family_and_content_type_is_covered(seeds):
    assert {r["family"] for r in seeds} == FAMILIES
    types = Counter(r["output"]["content_type"] for r in seeds)
    for t in ("recipe", "tutorial", "event", "opportunity", "place_activity", "reference", "entertainment",
              "achievement", "other", "unknown"):
        assert types[t] >= 1, t


def test_synthetic_hygiene(seeds):
    """Reserved example domains only; no emails, phone numbers or handles in text."""
    for row in seeds:
        url = row["input"]["url"]
        if url is not None:
            assert RESERVED_HOST.search(urlsplit(url).hostname), (row["id"], url)
        text = " ".join(v for k, v in row["input"].items() if k.startswith(("source_", "user_")) and v)
        assert not re.search(r"\b[\w.+-]+@[\w-]+\.\w+", text), row["id"]
        assert not re.search(r"(\+\d{1,3}[\s.-]?)?\(?\b\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}\b", text), row["id"]
        assert not re.search(r"(?<![\w@])@\w+", text), row["id"]
