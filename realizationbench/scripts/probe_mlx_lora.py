"""Local MLX learnability probe: LoRA SFT of Qwen3-0.6B with mlx-lm on Apple Silicon.

Local MLX probe, not Halo, not a submission artifact. It checks that data/sft/train.jsonl is learnable and that
rb.eval scores a tuned adapter end to end; the competition run is the Halo recipe on a Linux GPU.

    uv run python scripts/probe_mlx_lora.py --out results/probe-mlx [--iters 260]

Template: mlx-lm's ChatDataset renders rows with the tokenizer's own template, and its tokenizer wrapper passes
enable_thinking=True by default, so the hub template would train an empty <think></think> block. This script sets
the HF tokenizer's template to recipes/qwen3-nothink-system.jinja (the Halo recipes' template, which ignores
enable_thinking), then checks on every train and valid row that the masked prompt tokens equal the ids rb.eval
feeds the model (rb.eval.render_prompt with --chat-template recipes/qwen3-nothink-system.jinja) and that the
SFT messages equal rb.serialize.build_messages of the matching data/{train,dev}.jsonl input. Loss covers the JSON
reply, <|im_end|> and the trailing newline (mlx-lm's mask also counts one padding target after it).

Writes <out>/adapter/ (mlx-lm adapters.safetensors + adapter_config.json), <out>/train_log.json (config,
template check, loss curve, it/s, peak memory, wall time, adapter check).
"""

from __future__ import annotations

import argparse
import json
import math
import platform
import sys
import time
import types
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))  # run from anywhere without installing
MODEL = "Qwen/Qwen3-0.6B"
REVISION = "c1899de289a04d12100db370d81485cdf75e47ca"
TEMPLATE = REPO / "recipes" / "qwen3-nothink-system.jinja"
TARGET_KEYS = ["self_attn.q_proj", "self_attn.k_proj", "self_attn.v_proj", "self_attn.o_proj",
               "mlp.gate_proj", "mlp.up_proj", "mlp.down_proj"]
LABEL = "local MLX probe, not Halo, not a submission artifact"


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def template_check(tokenizer, dataset, sft_rows: list[dict], gold_rows: list[dict], template: str) -> dict:
    """Training tokens vs rb.eval's inference prompt, row by row; raises on the first mismatch."""
    from rb.eval import render_prompt
    from rb.serialize import build_messages

    hf = tokenizer._tokenizer
    assert len(sft_rows) == len(gold_rows), (len(sft_rows), len(gold_rows))
    by_user = {build_messages(r["input"])[1]["content"]: r for r in gold_rows}
    target_tokens = []
    for i, row in enumerate(sft_rows):
        msgs = row["messages"]
        gold = by_user[msgs[1]["content"]]
        assert msgs[:2] == build_messages(gold["input"]), f"row {i}: SFT messages != build_messages(input)"
        tokens, offset = dataset.process(row)
        prompt_ids = hf.encode(render_prompt(hf, msgs[:2], template), add_special_tokens=False)
        assert tokens[:offset] == prompt_ids, f"row {i}: masked prompt != rb.eval prompt"
        target = hf.decode(tokens[offset:], skip_special_tokens=False)
        assert target == msgs[2]["content"] + "<|im_end|>\n", f"row {i}: target span is {target[:80]!r}"
        assert "<think>" not in hf.decode(tokens, skip_special_tokens=False), f"row {i}: <think> in training text"
        target_tokens.append(len(tokens) - offset)
    lengths = [len(dataset.process(r)[0]) for r in sft_rows]
    return {"rows": len(sft_rows), "prompt_mask_equals_eval_prompt": True, "messages_equal_build_messages": True,
            "think_block_in_training_text": False, "max_tokens": max(lengths),
            "mean_tokens": sum(lengths) / len(lengths), "mean_target_tokens": sum(target_tokens) / len(target_tokens)}


def adapter_check(adapter_file: Path) -> dict:
    import mlx.core as mx

    w = mx.load(str(adapter_file))
    a = {k: v for k, v in w.items() if k.endswith("lora_a")}
    b = {k: v for k, v in w.items() if k.endswith("lora_b")}
    zero_b = [k for k, v in b.items() if float(mx.abs(v).max()) == 0.0]
    bad = [k for k in w if "lm_head" in k or "embed_tokens" in k]
    return {"lora_modules": len(a), "lora_b_all_zero": len(zero_b), "params": int(sum(v.size for v in w.values())),
            "lm_head_or_embed_keys": len(bad), "sha256": __import__("hashlib").sha256(adapter_file.read_bytes()).hexdigest()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=REPO / "results" / "probe-mlx")
    ap.add_argument("--iters", type=int, default=260, help="260 = one epoch of 1,040 rows at batch 4")
    ap.add_argument("--steps-per-eval", type=int, default=50)
    args = ap.parse_args()

    import mlx.core as mx
    import mlx_lm
    from mlx_lm.lora import CONFIG_DEFAULTS, train_model
    from mlx_lm.tuner.datasets import create_dataset
    from mlx_lm.tuner.trainer import TrainingCallback
    from mlx_lm.utils import load

    t0 = time.perf_counter()
    from rb.eval import public_path, resolve_model_dir

    model_dir = str(resolve_model_dir(MODEL, REVISION, 2.0)[0])  # same snapshot rb.eval loads
    template = TEMPLATE.read_text()
    warmup = max(1, round(0.1 * args.iters))
    cfg = {
        **CONFIG_DEFAULTS,
        "model": model_dir, "train": True, "fine_tune_type": "lora", "seed": 0,
        "num_layers": -1,  # all 28 blocks
        "lora_parameters": {"rank": 16, "scale": 2.0, "dropout": 0.0, "keys": TARGET_KEYS},  # alpha 32 / r 16
        "optimizer": "adamw", "optimizer_config": {**CONFIG_DEFAULTS["optimizer_config"], "adamw": {"weight_decay": 0.0}},
        "learning_rate": 1e-4,
        "lr_schedule": {"name": "cosine_decay", "warmup": warmup, "warmup_init": 0.0,
                        "arguments": [1e-4, args.iters - warmup, 0.0]},
        "batch_size": 4, "grad_accumulation_steps": 1, "iters": args.iters, "max_seq_length": 1024,
        "mask_prompt": True, "val_batches": -1, "steps_per_report": 10, "steps_per_eval": args.steps_per_eval,
        "save_every": 10**9, "adapter_path": str(args.out / "adapter"), "data": "data/sft (train) + data/sft/dev.jsonl (valid)",
    }
    ns = types.SimpleNamespace(**cfg)

    mx.random.seed(0)
    model, tokenizer = load(model_dir)
    assert tokenizer._chat_template is None, "tokenizer has a custom renderer; the template override would not apply"
    tokenizer._tokenizer.chat_template = template

    train_rows = read_jsonl(REPO / "data" / "sft" / "train.jsonl")
    valid_rows = read_jsonl(REPO / "data" / "sft" / "dev.jsonl")
    train_set = create_dataset(train_rows, tokenizer, ns)
    valid_set = create_dataset(valid_rows, tokenizer, ns)
    check = {
        "train": template_check(tokenizer, train_set, train_rows, read_jsonl(REPO / "data" / "train.jsonl"), template),
        "valid": template_check(tokenizer, valid_set, valid_rows, read_jsonl(REPO / "data" / "dev.jsonl"), template),
    }
    print(json.dumps({"template_check": check}), flush=True)

    curve: dict[str, list] = {"train": [], "val": []}

    class Log(TrainingCallback):
        def on_train_loss_report(self, info):
            curve["train"].append(info)
            print(json.dumps({"train": info}), flush=True)

        def on_val_loss_report(self, info):
            curve["val"].append(info)
            print(json.dumps({"val": info}), flush=True)

    t_train = time.perf_counter()
    train_model(ns, model, train_set, valid_set, Log())
    train_s = time.perf_counter() - t_train

    losses = [x["train_loss"] for x in curve["train"]] + [x["val_loss"] for x in curve["val"]]
    assert losses and all(math.isfinite(v) for v in losses), "non-finite loss"
    log = {
        "label": LABEL,
        "model": MODEL, "revision": REVISION, "model_dir": public_path(model_dir),
        "chat_template": str(TEMPLATE.relative_to(REPO)),
        "chat_template_sha256": __import__("hashlib").sha256(template.encode()).hexdigest(),
        "config": {k: cfg[k] for k in ("seed", "num_layers", "lora_parameters", "optimizer", "optimizer_config",
                                       "learning_rate", "lr_schedule", "batch_size", "grad_accumulation_steps",
                                       "iters", "max_seq_length", "mask_prompt", "val_batches", "steps_per_eval")},
        "train_rows": len(train_rows), "valid_rows": len(valid_rows),
        "epochs": args.iters * 4 / len(train_rows),
        "template_check": check,
        "curve": curve,
        "train_seconds": train_s,
        "wall_seconds": time.perf_counter() - t0,
        # each report covers steps_per_report (10) iterations of pure training time (validation excluded)
        "mean_iterations_per_second": args.iters / sum(10 / x["iterations_per_second"] for x in curve["train"]),
        "peak_memory_gb": max(x["peak_memory"] for x in curve["train"]),
        "adapter_check": adapter_check(args.out / "adapter" / "adapters.safetensors"),
        "versions": {"mlx": mx.__version__, "mlx_lm": mlx_lm.__version__, "python": platform.python_version()},
        "machine": platform.platform(),
    }
    (args.out / "train_log.json").write_text(json.dumps(log, indent=2) + "\n")
    print(json.dumps({k: log[k] for k in ("train_seconds", "wall_seconds", "peak_memory_gb", "adapter_check")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
