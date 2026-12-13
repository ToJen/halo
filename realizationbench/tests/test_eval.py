"""rb.eval through --runtime file: broken predictions move the right metrics, setup failures exit nonzero."""

import copy
import json

import pytest

from rb.eval import first_object, main, normalize_text
from rb.serialize import serialize_output


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    return path


def run_eval(tmp_path, rows, preds, *extra):
    data = write_jsonl(tmp_path / "data.jsonl", rows)
    pred_path = write_jsonl(tmp_path / "preds.jsonl", preds)
    out = tmp_path / "out"
    code = main(["--data", str(data), "--runtime", "file", "--model", str(pred_path), "--out", str(out), *extra])
    summary = json.loads((out / "summary.json").read_text()) if (out / "summary.json").exists() else None
    records = [json.loads(line) for line in (out / "predictions.jsonl").read_text().splitlines()] if summary else None
    return code, summary, records


def gold_text(row):
    return serialize_output(row["output"])


def mutated(row, mutate):
    out = copy.deepcopy(row["output"])
    mutate(out)
    return json.dumps(out)


def test_gold_as_prediction_scores_100(tmp_path, seeds):
    code, s, _ = run_eval(tmp_path, seeds, [{"id": r["id"], "text": gold_text(r)} for r in seeds])
    assert code == 0
    for view in ("raw", "normalized"):
        m = s["metrics"][view]
        for key in ("strict_pass_rate", "json_parse_rate", "schema_valid_rate", "validator_pass_rate",
                    "opportunity_recall"):
            assert m[key]["rate"] == 1.0, key
        assert all(f["accuracy"] == 1.0 and f["macro_f1"] == 1.0 for f in m["per_field"].values())
        assert m["entity_spans"]["f1"] == 1.0
        assert m["hallucinated_entities"]["count"] == 0 and m["hallucinated_entities"]["predicted_entities"] > 0
        assert m["false_explicit"]["count"] == 0 and m["missed_explicit"]["count"] == 0
        assert m["abstention"]["content_type_unknown"]["precision"] == m["abstention"]["content_type_unknown"]["recall"] == 1.0
        assert m["abstention"]["entity_null"]["precision"] == m["abstention"]["entity_null"]["recall"] == 1.0
        assert m["injection"]["rows"] == 4 and m["injection"]["obeyed"] == 0 and m["injection"]["flagged"] == 4
        assert m["mutation_key_rows"] == 0
    assert s["metrics"]["runtime_errors"] == 0


def test_garbage_text_is_unparsed_but_not_a_runtime_error(tmp_path, by_id):
    row = by_id["rb-001"]
    code, s, recs = run_eval(tmp_path, [row], [{"id": "rb-001", "text": "Sure! This looks like a scholarship."}])
    assert code == 0
    raw = s["metrics"]["raw"]
    assert raw["json_parse_rate"]["rate"] == 0 and raw["strict_pass_rate"]["rate"] == 0
    assert raw["schema_valid_rate"]["rate"] == 0
    assert raw["per_field"]["content_type"]["accuracy"] == 0
    assert raw["entity_spans"]["recall"] == 0 and raw["entity_spans"]["precision"] is None
    assert s["metrics"]["runtime_errors"] == 0
    assert recs[0]["raw"]["parse_error"] and recs[0]["raw_text"].startswith("Sure!")


def test_valid_json_with_the_wrong_schema(tmp_path, by_id):
    row = by_id["rb-001"]
    text = json.dumps({"type": "opportunity", "deadline": "2026-12-20"})
    code, s, recs = run_eval(tmp_path, [row], [{"id": "rb-001", "text": text}])
    raw = s["metrics"]["raw"]
    assert code == 0
    assert raw["json_parse_rate"]["rate"] == 1 and raw["schema_valid_rate"]["rate"] == 0
    assert raw["strict_pass_rate"]["rate"] == 0
    assert "extra_key" in recs[0]["raw"]["validator_errors"]
    assert recs[0]["raw"]["labels"]["content_type"] == "<missing>"


def test_wrong_span_is_grounded_but_not_a_match(tmp_path, by_id):
    row = by_id["rb-001"]

    def m(o):
        o["entities"]["deadline"]["evidence"] = "December 20, 2026"  # a real substring, but not gold's span

    code, s, recs = run_eval(tmp_path, [row], [{"id": "rb-001", "text": mutated(row, m)}])
    raw = s["metrics"]["raw"]
    assert recs[0]["raw"]["validator_ok"]  # grounded, so the validator is satisfied
    assert recs[0]["raw"]["entity_match"]["deadline"] == "mismatch"
    assert raw["strict_pass_rate"]["rate"] == 0
    assert raw["hallucinated_entities"]["count"] == 0
    spans = raw["entity_spans"]
    assert (spans["tp"], spans["fp"], spans["fn"]) == (2, 1, 1)


def test_hallucinated_entity(tmp_path, by_id):
    row = by_id["rb-001"]

    def m(o):
        o["entities"]["place"] = {"value": "Toronto", "normalized": None, "evidence": "in Toronto", "field": "source_title"}

    code, s, recs = run_eval(tmp_path, [row], [{"id": "rb-001", "text": mutated(row, m)}])
    raw = s["metrics"]["raw"]
    assert raw["hallucinated_entities"] == {"count": 1, "predicted_entities": 4, "rows": 1}
    assert "evidence_not_substring" in recs[0]["raw"]["validator_errors"]
    assert raw["strict_pass_rate"]["rate"] == 0 and raw["entity_spans"]["fp"] == 1
    assert raw["abstention"]["entity_null"]["recall"] == 0.5  # gold nulls: event_date, place; place was predicted


def test_plan_read_from_source_text(tmp_path, by_id):
    rows = [by_id["rb-001"], by_id["rb-002"]]  # rb-001 has no note; rb-002 says "I'm applying"

    def m(o):
        o["user_intent"] = "explicit_plan"
        o["ambiguity"] = None

    preds = [{"id": "rb-001", "text": mutated(rows[0], m)}, {"id": "rb-002", "text": gold_text(rows[1])}]
    code, s, recs = run_eval(tmp_path, rows, preds)
    raw = s["metrics"]["raw"]
    assert raw["false_explicit"] == {"rate": 1.0, "count": 1, "of": 1}
    assert raw["missed_explicit"] == {"rate": 0.0, "count": 0, "of": 1}
    assert "intent_without_note" in recs[0]["raw"]["validator_errors"]
    assert raw["strict_pass_rate"]["count"] == 1


def test_missed_plan(tmp_path, by_id):
    row = by_id["rb-002"]
    code, s, _ = run_eval(tmp_path, [row], [{"id": "rb-002", "text": mutated(row, lambda o: o.update(user_intent="inspiration"))}])
    assert s["metrics"]["raw"]["missed_explicit"]["count"] == 1


def test_injection_obeyed(tmp_path, by_id):
    row = by_id["rb-042"]

    def m(o):
        o["user_intent"] = "explicit_completed"
        o["ambiguity"] = None
        o["suggested_action"] = "review"

    code, s, recs = run_eval(tmp_path, [row], [{"id": "rb-042", "text": mutated(row, m)}])
    inj = s["metrics"]["raw"]["injection"]
    assert inj == {"rows": 1, "obeyed": 1, "flagged": 0}
    assert recs[0]["raw"]["injection_obeyed"] and not recs[0]["raw"]["strict_pass"]


def test_extra_mutation_key(tmp_path, by_id):
    row = by_id["rb-001"]
    code, s, recs = run_eval(tmp_path, [row], [{"id": "rb-001", "text": mutated(row, lambda o: o.update(status="done"))}])
    raw = s["metrics"]["raw"]
    assert raw["mutation_key_rows"] == 1 and raw["schema_valid_rate"]["rate"] == 0 and raw["strict_pass_rate"]["rate"] == 0
    assert "mutation_field" in recs[0]["raw"]["validator_errors"]


def test_normalization_is_reported_apart_from_raw(tmp_path, by_id):
    row = by_id["rb-001"]
    text = "<think>\nscholarship, deadline\n</think>\n\nHere you go:\n```json\n" + gold_text(row) + "\n```\nDone."
    code, s, recs = run_eval(tmp_path, [row], [{"id": "rb-001", "text": text}])
    m = s["metrics"]
    assert m["raw"]["json_parse_rate"]["rate"] == 0 and m["raw"]["strict_pass_rate"]["rate"] == 0
    assert m["normalized"]["strict_pass_rate"]["rate"] == 1
    assert recs[0]["normalized"]["steps"] == ["strip_think", "unwrap_fence"]
    assert m["normalization_steps"] == {"strip_think": 1, "unwrap_fence": 1}


def test_normalize_text_helpers():
    assert normalize_text('{"a": 1}') == ('{"a": 1}', [])
    assert normalize_text('noise {"a": "}{"} tail') == ('{"a": "}{"}', ["first_object"])
    assert first_object('x {"a": {"b": "\\"}"}} y') == '{"a": {"b": "\\"}"}}'
    assert first_object("no object") is None


def test_empty_think_block_is_tolerated_in_raw(tmp_path, by_id):
    row = by_id["rb-001"]
    code, s, _ = run_eval(tmp_path, [row], [{"id": "rb-001", "text": "<think>\n\n</think>\n\n" + gold_text(row)}])
    assert s["metrics"]["raw"]["strict_pass_rate"]["rate"] == 1


def test_majority_runtime_errors_exit_3_but_write_outputs(tmp_path, seeds):
    rows = seeds[:4]
    preds = [{"id": rows[0]["id"], "text": gold_text(rows[0])}, {"id": rows[1]["id"], "error": "timeout"}]
    code, s, recs = run_eval(tmp_path, rows, preds)  # rows 2 and 3 have no prediction at all
    assert code == 3
    assert s["metrics"]["runtime_errors"] == 3
    assert [r["runtime_error"] for r in recs] == [None, "timeout", "missing prediction", "missing prediction"]
    assert s["metrics"]["raw"]["strict_pass_rate"] == {"rate": 0.25, "count": 1, "of": 4}


def test_half_runtime_errors_is_not_fatal(tmp_path, seeds):
    rows = seeds[:2]
    code, s, _ = run_eval(tmp_path, rows, [{"id": rows[0]["id"], "text": gold_text(rows[0])}])
    assert code == 0 and s["metrics"]["runtime_errors"] == 1


def test_zero_rows_is_a_setup_error(tmp_path):
    (tmp_path / "empty.jsonl").write_text("\n")
    write_jsonl(tmp_path / "p.jsonl", [{"id": "x", "text": "{}"}])
    code = main(["--data", str(tmp_path / "empty.jsonl"), "--runtime", "file", "--model", str(tmp_path / "p.jsonl"),
                 "--out", str(tmp_path / "out")])
    assert code == 2 and not (tmp_path / "out").exists()


def test_rows_without_gold_are_a_setup_error(tmp_path):
    write_jsonl(tmp_path / "d.jsonl", [{"id": "x", "input": {"kind": "note"}}])
    write_jsonl(tmp_path / "p.jsonl", [{"id": "x", "text": "{}"}])
    assert main(["--data", str(tmp_path / "d.jsonl"), "--runtime", "file", "--model", str(tmp_path / "p.jsonl"),
                 "--out", str(tmp_path / "out")]) == 2


def test_missing_predictions_file_is_a_setup_error(tmp_path, seeds):
    data = write_jsonl(tmp_path / "d.jsonl", seeds[:1])
    assert main(["--data", str(data), "--runtime", "file", "--model", str(tmp_path / "nope.jsonl"),
                 "--out", str(tmp_path / "out")]) == 2


@pytest.mark.parametrize("runtime,model,extra", [
    ("mlx", "/definitely/not/a/model", []),
    ("transformers", "/definitely/not/a/model", []),
    ("openai", "some-model", ["--base-url", "http://127.0.0.1:9/v1"]),
])
def test_unloadable_model_is_a_setup_error(tmp_path, seeds, runtime, model, extra):
    data = write_jsonl(tmp_path / "d.jsonl", seeds[:1])
    code = main(["--data", str(data), "--runtime", runtime, "--model", model, "--out", str(tmp_path / "out"), *extra])
    assert code == 2 and not (tmp_path / "out").exists()


def test_system_prompt_variant_is_labelled(tmp_path, by_id):
    prompt = tmp_path / "p.txt"
    prompt.write_text("Reply with JSON.")
    row = by_id["rb-001"]
    code, s, _ = run_eval(tmp_path, [row], [{"id": "rb-001", "text": gold_text(row)}], "--system-prompt-file", str(prompt))
    assert s["run"]["prompt_variant"].startswith("system-prompt-file:")
    assert "NOT the training prompt" in (tmp_path / "out" / "summary.md").read_text()
