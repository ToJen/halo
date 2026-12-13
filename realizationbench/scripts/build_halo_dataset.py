"""Turn data/sft/train.jsonl + data/sft/dev.jsonl into the dataset directory the Halo recipes read.

Halo 1.3.0 loads a local .jsonl as a train split only, and with no test split it evaluates on the first 100 TRAIN
rows; `test_size` would instead carve eval rows out of train and split counterfactual groups. Its documented way to
take a fixed eval set from local files is a `save_to_disk` DatasetDict with `train` and `test` splits, which this
writes (only the `messages` column).

    # inside the Halo image (same datasets 5.0.1 that will read it), from the Halo checkout root:
    whitehalo shell -- bash -c "cd /workspace && python recipes/realizationbench/build_halo_dataset.py \
        --train data/sft/train.jsonl --dev data/sft/dev.jsonl --out data/sft/halo"
    # or locally:
    uv run --with datasets==5.0.1 python scripts/build_halo_dataset.py \
        --train data/sft/train.jsonl --dev data/sft/dev.jsonl --out build/halo-sft/halo

--dev-limit N keeps the first N dev rows (the smoke recipe's tiny eval). Every row must be a system + user +
assistant conversation whose assistant reply has no <think> block, as rb.serialize.to_training_record writes them.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROLES = ["system", "user", "assistant"]


def read_records(path: Path) -> list[dict]:
    rows = []
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        msgs = row.get("messages")
        if not isinstance(msgs, list) or [m.get("role") for m in msgs] != ROLES:
            raise SystemExit(f"{path}:{n}: messages must be exactly {ROLES}")
        if not all(isinstance(m.get("content"), str) and m["content"] for m in msgs):
            raise SystemExit(f"{path}:{n}: every message needs non-empty string content")
        if "<think>" in msgs[-1]["content"] or "</think>" in msgs[-1]["content"]:
            raise SystemExit(f"{path}:{n}: the assistant target holds a think block")
        rows.append({"messages": [{"role": m["role"], "content": m["content"]} for m in msgs]})
    if not rows:
        raise SystemExit(f"{path} has no rows")
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--train", type=Path, required=True)
    ap.add_argument("--dev", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--dev-limit", type=int, default=None)
    args = ap.parse_args(argv)

    from datasets import Dataset, DatasetDict, load_from_disk

    train, dev = read_records(args.train), read_records(args.dev)
    if args.dev_limit is not None:
        dev = dev[: args.dev_limit]
    overlap = {json.dumps(r, sort_keys=True) for r in train} & {json.dumps(r, sort_keys=True) for r in dev}
    if overlap:
        raise SystemExit(f"{len(overlap)} identical conversation(s) in train and dev")
    DatasetDict({"train": Dataset.from_list(train), "test": Dataset.from_list(dev)}).save_to_disk(str(args.out))
    back = load_from_disk(str(args.out))
    print(json.dumps({"out": str(args.out), "train": back["train"].num_rows, "test": back["test"].num_rows,
                      "columns": back["train"].column_names}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
