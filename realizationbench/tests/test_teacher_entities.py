import json

import pytest

from rb import teacher as T
from rb import teacher_entities as E
from tests.test_teacher import _row

FIELDS = {"source_title": "Library knitting evening",
          "source_description": "Thursday, March 4, 2027, 7 pm, held in Lantern Hall. Tickets CA$12. Needles are not provided.",
          "user_note": "would like to try this"}
PLACE = {"evidence": "held in Lantern Hall", "value": "Lantern Hall"}


def test_accepts_a_rephrased_place_and_updates_only_its_evidence():
    new_input, new_output, reasons = E.check_rewrite(_row(), {"fields": FIELDS, "entities": {"place": PLACE}})
    assert reasons == []
    assert new_output["entities"]["place"] == {**_row()["output"]["entities"]["place"], "evidence": "held in Lantern Hall"}
    assert new_output["entities"]["amount"] == _row()["output"]["entities"]["amount"]
    assert new_input["source_description"] == FIELDS["source_description"]


@pytest.mark.parametrize("place, reason", [
    ({"evidence": "held in Lantern Hall", "value": "Lantern Hall Annex"}, "value is not inside evidence"),
    ({"evidence": "held in Lantern Hall", "value": "held in Lantern Hall"}, "no cue words"),
    ({"evidence": "at Lantern Hall", "value": "Lantern Hall"}, "no entity phrase was rephrased"),
])
def test_rejects_bad_entity_rewrites(place, reason):
    fields = FIELDS if place["evidence"] != "at Lantern Hall" else {**FIELDS, "source_description": _row()["input"]["source_description"]}
    _, _, reasons = E.check_rewrite(_row(), {"fields": fields, "entities": {"place": place}})
    assert any(reason in r for r in reasons), reasons


def test_place_name_must_stay():
    fields = {**FIELDS, "source_description": FIELDS["source_description"].replace("Lantern Hall", "Lantern House")}
    _, _, reasons = E.check_rewrite(_row(), {"fields": fields, "entities": {"place": {"evidence": "held in Lantern House", "value": "Lantern House"}}})
    assert "place: the name changed" in reasons


def test_protected_amount_still_checked():
    fields = {**FIELDS, "source_description": FIELDS["source_description"].replace("Tickets CA$12", "Twelve dollars")}
    _, _, reasons = E.check_rewrite(_row(), {"fields": fields, "entities": {"place": PLACE}})
    assert any("protected span missing" in r for r in reasons)


def test_request_lists_targets_and_protects_the_rest():
    body = E.build_request(_row())
    user = json.loads(body["messages"][1]["content"])
    assert set(user["rephrase_entities"]) == {"place"}
    assert "at Lantern Hall" not in user["protected_spans"]["source_description"]
    assert "Tickets CA$12" in user["protected_spans"]["source_description"]
    assert body["provider"] == T.PROVIDER


def test_refuses_held_out_rows(tmp_path):
    t = E.EntityTeacher(None, tmp_path, T.Budget(1.0), min_interval_s=0, sleep=lambda s: None)
    for split in ("dev", "final_eval", "seed"):
        with pytest.raises(ValueError):
            t.paraphrase(_row(split=split))
