import json

import pytest

from rb.serialize import (
    CHAT_TEMPLATE_KWARGS,
    FIELD_LIMITS,
    INPUT_KEYS,
    OUTPUT_KEYS,
    build_messages,
    clean_text,
    normalize_input,
    parse_output,
    serialize_input,
    serialize_output,
    to_training_record,
)


def test_input_serialization_is_deterministic_and_order_independent(seeds):
    for row in seeds:
        shuffled = dict(reversed(list(row["input"].items())))
        once = serialize_input(row["input"])
        assert once == serialize_input(shuffled) == serialize_input(json.loads(json.dumps(row["input"])))
        assert list(json.loads(once)) == list(INPUT_KEYS)


def test_input_serialization_is_compact_and_drops_capture_id(by_id):
    text = serialize_input(by_id["rb-001"]["input"])
    assert "capture_id" not in text and ", " not in text.split('"source_title"')[0] and ": " not in text
    assert json.loads(text)["reference_date"] is None


def test_clean_text_removes_invisible_characters_and_collapses_space():
    assert clean_text("  Apply​ by\n\nDec‮ 20  ") == "Apply by Dec 20"
    assert clean_text(" \n\t ") is None
    assert clean_text("café") == "café"  # NFC
    assert clean_text("👩‍🍳 chef") == "👩‍🍳 chef"  # emoji joiner kept


@pytest.mark.parametrize("field", ["source_title", "source_description", "source_body", "user_note"])
def test_truncation_is_deterministic(field):
    limit = FIELD_LIMITS[field]
    capture = {"kind": "link", "source": "web", "url": "https://a.example/", "metadata_status": "complete",
               "source_title": "t", field: "word " * limit}
    a, b = normalize_input(capture)[field], normalize_input(dict(capture))[field]
    assert a == b and len(a) <= limit and a.endswith("…")
    assert normalize_input({**capture, field: "x" * limit})[field] == "x" * limit


def test_output_serialization_is_canonical(by_id):
    out = by_id["rb-008"]["output"]
    scrambled = {k: out[k] for k in reversed(OUTPUT_KEYS)}
    scrambled["entities"] = {k: dict(reversed(list(v.items()))) if v else v for k, v in reversed(list(out["entities"].items()))}
    text = serialize_output(scrambled)
    assert text == serialize_output(out)
    assert list(json.loads(text)) == list(OUTPUT_KEYS)
    assert list(json.loads(text)["entities"]["deadline"]) == ["value", "normalized", "evidence", "field"]
    assert " " not in text.replace("Gullwing Trail", "").split('"topics"')[0]


def test_output_serialization_refuses_unknown_keys(by_id):
    with pytest.raises(ValueError):
        serialize_output({**by_id["rb-001"]["output"], "status": "DONE"})


def test_training_and_serving_prompts_match(by_id):
    row = by_id["rb-002"]
    serve = build_messages(row["input"])
    train = to_training_record(row)["messages"]
    assert train[:2] == serve
    assert [m["role"] for m in train] == ["system", "user", "assistant"]
    target = train[2]["content"]
    assert "<think>" not in target and json.loads(target) == json.loads(serialize_output(row["output"]))
    assert CHAT_TEMPLATE_KWARGS == {"enable_thinking": False}


def test_parse_output_accepts_plain_json_and_rejects_reasoning(by_id):
    text = serialize_output(by_id["rb-001"]["output"])
    assert parse_output(text) == json.loads(text)
    assert parse_output("<think>\n\n</think>\n\n" + text) == json.loads(text)
    with pytest.raises(ValueError):
        parse_output("<think>it is a scholarship</think>" + text)
