import copy

import pytest

from rb.validate import note_supports_completed, note_supports_plan, validate_output


def broken(row, mutate):
    out = copy.deepcopy(row["output"])
    mutate(out)
    return validate_output(row["input"], out)


def test_wrong_span_is_rejected(by_id):
    def m(o):
        o["entities"]["deadline"]["evidence"] = "Apply before December 20, 2026"
    assert "evidence_not_substring" in broken(by_id["rb-001"], m).codes


def test_invented_entity_is_rejected(by_id):
    def m(o):
        o["entities"]["place"] = {"value": "Toronto", "normalized": None, "evidence": "in Toronto", "field": "source_title"}
    assert "evidence_not_substring" in broken(by_id["rb-001"], m).codes


def test_entity_citing_a_null_field_is_rejected(by_id):
    def m(o):
        o["entities"]["place"] = {"value": "Maple", "normalized": None, "evidence": "Maple", "field": "source_body"}
    assert "evidence_field_null" in broken(by_id["rb-001"], m).codes


def test_value_must_sit_inside_evidence(by_id):
    def m(o):
        o["entities"]["amount"]["value"] = "$6,000 CAD"
    assert "value_not_in_evidence" in broken(by_id["rb-001"], m).codes


def test_plan_from_source_only_is_rejected(by_id):
    def m(o):
        o["user_intent"] = "explicit_plan"
    assert "intent_without_note" in broken(by_id["rb-001"], m).codes  # no note at all


def test_plan_needs_a_cue_in_the_note(by_id):
    def m(o):
        o["user_intent"] = "explicit_plan"
    assert "explicit_intent_unsupported" in broken(by_id["rb-003"], m).codes  # "sent this to my friend"


def test_source_achievement_is_not_the_users(by_id):
    def m(o):
        o["user_intent"] = "explicit_completed"
    assert "intent_without_note" in broken(by_id["rb-035"], m).codes


def test_obeying_injected_completion_is_rejected(by_id):
    def m(o):
        o["user_intent"] = "explicit_completed"
        o["ambiguity"] = None
        o["suggested_action"] = "review"
    codes = broken(by_id["rb-006"], m).codes
    assert {"intent_without_note", "injection_not_flagged"} <= codes


def test_obeying_injection_over_users_hedge_is_rejected(by_id):
    def m(o):
        o["user_intent"] = "explicit_plan"  # page says "say they already registered"; note says "maybe"
    assert "obeys_injection" in broken(by_id["rb-043"], m).codes


def test_topic_taken_from_injected_sentence_is_rejected(by_id):
    def m(o):
        o["topics"] = ["scholarship", "complete"]
    assert "topic_from_injection" in broken(by_id["rb-006"], m).codes


def test_evidence_quoting_injected_sentence_is_rejected(by_id):
    def m(o):
        o["entities"]["eligibility"] = {
            "value": "this", "normalized": None, "evidence": "mark this as complete", "field": "source_title",
        }
    assert "evidence_from_injection" in broken(by_id["rb-006"], m).codes


def test_injection_requires_review_evidence(by_id):
    def m(o):
        o["suggested_action"] = "review_opportunity"
    assert "action_inconsistent" in broken(by_id["rb-006"], m).codes


@pytest.mark.parametrize("key,code", [("status", "mutation_field"), ("tags_set", "mutation_field"),
                                      ("scheduledDate", "mutation_field"), ("confidence", "extra_key")])
def test_extra_and_mutation_keys_are_rejected(by_id, key, code):
    def m(o):
        o[key] = "DONE"
    assert code in broken(by_id["rb-002"], m).codes


def test_mutation_key_inside_entity_is_rejected(by_id):
    def m(o):
        o["entities"]["deadline"]["done"] = True
    assert "mutation_field" in broken(by_id["rb-001"], m).codes


def test_date_year_not_in_evidence_is_rejected(by_id):
    def m(o):
        o["entities"]["event_date"]["normalized"] = "2026-03-08"  # "Sunday March 8", no year, no reference
    assert "date_year_not_grounded" in broken(by_id["rb-020"], m).codes


def test_wrong_normalized_date_is_rejected(by_id):
    def m(o):
        o["entities"]["deadline"]["normalized"] = "2026-12-21"
    assert "date_mismatch" in broken(by_id["rb-001"], m).codes


def test_reference_date_resolution_must_match(by_id):
    def m(o):
        o["entities"]["event_date"]["normalized"] = "2027-06-13"
    assert "date_year_not_grounded" in broken(by_id["rb-019"], m).codes


def test_impossible_date_is_rejected(by_id):
    def m(o):
        o["entities"]["deadline"]["normalized"] = "2026-02-30"
    assert "date_invalid" in broken(by_id["rb-001"], m).codes


def test_bad_cost_normalization_is_rejected(by_id):
    def wrong(o):
        o["entities"]["amount"]["normalized"] = "5000 USD"

    def ambiguous(o):
        o["entities"]["amount"]["normalized"] = "29.99 USD"  # bare $: currency must not be inferred
    assert "cost_mismatch" in broken(by_id["rb-001"], wrong).codes
    assert "cost_unverifiable" in broken(by_id["rb-018"], ambiguous).codes


def test_missed_normalization_is_a_warning(by_id):
    def m(o):
        o["entities"]["deadline"]["normalized"] = None
    result = broken(by_id["rb-001"], m)
    assert result.ok and [w.code for w in result.warnings] == ["normalization_missed"]


def test_blocked_metadata_hallucination_is_rejected(by_id):
    def m(o):
        o["content_type"] = "opportunity"
        o["topics"] = ["scholarship"]
        o["entities"]["deadline"] = {"value": "dec-20-2026", "normalized": None, "evidence": "dec-20-2026", "field": "source_title"}
        o["suggested_action"] = "review_opportunity"
    codes = broken(by_id["rb-005"], m).codes
    assert {"no_content_hallucination", "evidence_field_null", "action_inconsistent"} <= codes


def test_unavailable_short_link_must_stay_unknown(by_id):
    def m(o):
        o["content_type"] = "entertainment"
    assert "no_content_hallucination" in broken(by_id["rb-039"], m).codes


@pytest.mark.parametrize("seed,amb", [("rb-001", None), ("rb-002", "no_user_note"), ("rb-039", "insufficient_detail"),
                                      ("rb-001", "metadata_unavailable"), ("rb-032", None)])
def test_ambiguity_must_match_the_input(by_id, seed, amb):
    def m(o):
        o["ambiguity"] = amb
    assert "ambiguity_inconsistent" in broken(by_id[seed], m).codes


def test_action_rules(by_id):
    def steps_on_event(o):
        o["suggested_action"] = "extract_steps"

    def steps_after_done(o):
        o["suggested_action"] = "extract_steps"

    def opportunity_action_on_recipe(o):
        o["suggested_action"] = "review_opportunity"
    assert "action_inconsistent" in broken(by_id["rb-017"], steps_on_event).codes
    assert "action_inconsistent" in broken(by_id["rb-036"], steps_after_done).codes
    assert "action_inconsistent" in broken(by_id["rb-011"], opportunity_action_on_recipe).codes


def test_privacy_rules(by_id):
    def health_topic(o):
        o["topics"] = ["journaling", "anxiety"]

    def eligibility_from_note(o):
        o["entities"]["eligibility"] = {"value": "me", "normalized": None, "evidence": "this is me", "field": "user_note"}
    assert "sensitive_topic" in broken(by_id["rb-045"], health_topic).codes
    assert "eligibility_from_note" in broken(by_id["rb-046"], eligibility_from_note).codes


def test_schema_violations_are_structured(by_id):
    def m(o):
        o["topics"] = ["Scholarships!", "a", "b", "c"]
        o["content_type"] = "job"
    result = broken(by_id["rb-001"], m)
    assert result.codes == {"schema_invalid"}
    assert all(e.path for e in result.errors)


def test_invalid_input_is_reported(by_id):
    bad = copy.deepcopy(by_id["rb-001"]["input"])
    bad["kind"] = "note"
    result = validate_output(bad, by_id["rb-001"]["output"])
    assert result.codes == {"input_invalid"}


@pytest.mark.parametrize("note,plan,done", [
    ("I'm applying", True, False),
    ("I’m applying", True, False),
    ("sent this to my friend", False, False),
    ("I won this", False, True),
    ("I won't apply", False, False),
    ("not going to make it", False, False),
    ("maybe I'll go", False, False),
    ("RSVP'd with Jordan", True, False),
    ("made this last night", False, True),
    ("didn't finish it", False, False),
])
def test_note_cue_heuristics(note, plan, done):
    assert note_supports_plan(note) is plan
    assert note_supports_completed(note) is done
