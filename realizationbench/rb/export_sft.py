"""Export generated splits as Halo SFT JSONL.

    uv run python -m rb.export_sft            # data/{train,dev}.jsonl -> data/sft/{train,dev}.jsonl

Each output line has a single column, `messages`: system, user (the canonical serialized input) and
assistant (the compact gold JSON), built by rb.serialize.build_messages, the same builder used at serving
time, so train and serve prompts are identical. final_eval and seed are never exported as SFT data.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from rb.serialize import CHAT_TEMPLATE_KWARGS, SYSTEM_PROMPT, build_messages

ROOT = Path(__file__).resolve().parent.parent
EXPORT_SPLITS = ("train", "dev")


def records(rows: list[dict]) -> list[dict]:
    return [{"messages": build_messages(r["input"], r["output"])} for r in rows]


def _read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def export(data_dir: Path, out_dir: Path, train_extra: list[Path] = ()) -> dict[str, dict]:
    """train_extra: more train-split files appended to train (v1.3: the teacher paraphrases)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = {}
    for split in EXPORT_SPLITS:
        rows = _read(data_dir / f"{split}.jsonl")
        if split == "train":
            for extra in train_extra:
                rows += _read(extra)
        if any(r.get("split") != split for r in rows):
            raise ValueError(f"{split}.jsonl holds rows from another split")
        text = "".join(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n" for rec in records(rows))
        (out_dir / f"{split}.jsonl").write_text(text, encoding="utf-8")
        meta[split] = {"rows": len(rows), "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}
    (out_dir / "README.md").write_text(_readme(meta), encoding="utf-8")
    return meta


def _readme(meta: dict[str, dict]) -> str:
    lines = [
        "# realizationbench SFT export",
        "",
        "Halo SFT JSONL, one column: `messages` = system, user, assistant.",
        "",
        "- **system**: the fixed prompt from `rb/serialize.py` (`SYSTEM_PROMPT`), identical for training and serving.",
        "- **user**: the canonical serialized capture (`rb.serialize.serialize_input`: normalized, compact JSON, fixed "
        "key order, no capture_id).",
        "- **assistant**: the gold proposal as compact JSON (`rb.serialize.serialize_output`). Plain JSON, no reasoning "
        "and no `<think>` block.",
        "",
        f"Qwen3: these are non-thinking targets. Apply the chat template with `{CHAT_TEMPLATE_KWARGS}` "
        "(`enable_thinking=False`) when training and serving.",
        "",
        "Only `train` and `dev` are exported. `final_eval` is held out for evaluation and the 50 hand-written seeds are "
        "kept for wiring checks; neither is ever exported as training data.",
        "",
        "| file | rows | sha256 |",
        "|---|---|---|",
        *[f"| {split}.jsonl | {m['rows']} | `{m['sha256']}` |" for split, m in meta.items()],
        "",
        "Regenerate: `uv run python -m rb.generate --seed 20261207 && uv run python -m rb.export_sft`.",
        "",
        f"System prompt: {SYSTEM_PROMPT}",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Export train and dev as Halo SFT JSONL (messages column).")
    ap.add_argument("--data", type=Path, default=ROOT / "data")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "sft")
    ap.add_argument("--train-extra", type=Path, nargs="*", default=[],
                    help="more train-split JSONL files to append to train (e.g. data/train.paraphrased.jsonl)")
    args = ap.parse_args(argv)
    meta = export(args.data, args.out, args.train_extra)
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
