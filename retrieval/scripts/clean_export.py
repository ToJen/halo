"""Turn a Halo embedding checkpoint into an inference export (no weight changes).

Halo 1.3.0's checkpoint carries the training run's tokenizer state: tokenizer.json has the backend truncation
(max_length = the run's max_length) and padding enabled, and tokenizer_config.json has model_max_length = max_length.
The backend truncation applies to every later call whatever max_seq_length says, so texts are cut at the training
length and EmbeddingGemma 2 cannot encode an image (an image alone is ~256 soft tokens). This copies the checkpoint
without the trainer state, clears that tokenizer state and sets model_max_length (default: the base model's).

    python clean_export.py <checkpoint-dir> <out-dir> [--base google/embeddinggemma-2] [--max-seq-length N] [--dtype float32]
"""

import argparse
import json
import os
import shutil

TRAINER_STATE = ("optimizer.pt", "rng_state.pth", "scheduler.pt", "trainer_state.json", "resume_adapter*",
                 "training_args.bin")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("checkpoint")
    ap.add_argument("out")
    ap.add_argument("--base", required=True, help="base model id, whose tokenizer model_max_length is restored")
    ap.add_argument("--max-seq-length", type=int, default=None, help="override model_max_length instead")
    ap.add_argument("--dtype", default=None,
                    help="set every 'dtype' in config.json (e.g. float32) so a plain SentenceTransformer(path) loads "
                         "in that precision; the bf16 weights file is untouched (an fp32 load upcasts it exactly)")
    a = ap.parse_args()

    shutil.copytree(a.checkpoint, a.out, ignore=shutil.ignore_patterns(*TRAINER_STATE), dirs_exist_ok=True)
    tj_path = os.path.join(a.out, "tokenizer.json")
    with open(tj_path) as f:
        tj = json.load(f)
    print("tokenizer.json truncation:", tj.get("truncation"), "padding:", tj.get("padding"), "-> null")
    tj["truncation"], tj["padding"] = None, None
    with open(tj_path, "w") as f:
        json.dump(tj, f, ensure_ascii=False)

    if a.max_seq_length is not None:
        limit = a.max_seq_length
    else:
        from transformers import AutoTokenizer

        limit = AutoTokenizer.from_pretrained(a.base).model_max_length
    tc_path = os.path.join(a.out, "tokenizer_config.json")
    with open(tc_path) as f:
        tc = json.load(f)
    print("tokenizer_config.json model_max_length:", tc.get("model_max_length"), "->", limit)
    tc["model_max_length"] = limit
    with open(tc_path, "w") as f:
        json.dump(tc, f, indent=2)
    if a.dtype:
        cfg_path = os.path.join(a.out, "config.json")
        with open(cfg_path) as f:
            cfg = json.load(f)

        def set_dtype(node):
            if isinstance(node, dict):
                for k, v in node.items():
                    if k in ("dtype", "torch_dtype") and v is not None:
                        node[k] = a.dtype
                    else:
                        set_dtype(v)

        set_dtype(cfg)
        with open(cfg_path, "w") as f:
            json.dump(cfg, f, indent=2)
        print("config.json dtype ->", a.dtype)
    print("export files:", sorted(os.listdir(a.out)))


if __name__ == "__main__":
    main()
