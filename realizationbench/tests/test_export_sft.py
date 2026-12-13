import json

from rb.export_sft import EXPORT_SPLITS, export
from rb.generate import generate, write_outputs
from rb.serialize import CHAT_TEMPLATE_KWARGS, SYSTEM_PROMPT, build_messages, parse_output, serialize_input


def test_export_matches_the_serializer(tmp_path):
    data = tmp_path / "data"
    write_outputs(generate(20261207), data, report=False)
    meta = export(data, data / "sft")
    assert set(meta) == set(EXPORT_SPLITS) == {"train", "dev"}
    assert not (data / "sft" / "final_eval.jsonl").exists() and not (data / "sft" / "seed.jsonl").exists()
    for split in EXPORT_SPLITS:
        rows = [json.loads(l) for l in (data / f"{split}.jsonl").read_text().splitlines()]
        recs = [json.loads(l) for l in (data / "sft" / f"{split}.jsonl").read_text().splitlines()]
        assert len(recs) == len(rows) == meta[split]["rows"]
        for row, rec in zip(rows, recs):
            assert list(rec) == ["messages"]
            assert rec["messages"] == build_messages(row["input"], row["output"])
            system, user, assistant = rec["messages"]
            assert system == {"role": "system", "content": SYSTEM_PROMPT}
            assert user["content"] == serialize_input(row["input"]) and "capture_id" not in user["content"]
            assert "<think>" not in assistant["content"] and ": " not in assistant["content"].split('"topics"')[0]
            assert parse_output(assistant["content"]) == row["output"]
    readme = (data / "sft" / "README.md").read_text()
    assert "enable_thinking" in readme and str(CHAT_TEMPLATE_KWARGS) in readme and "final_eval" in readme
