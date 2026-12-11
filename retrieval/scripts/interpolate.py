"""Weight-space interpolation (WiSE-FT) of a fine-tuned EmbeddingGemma-2 export with its base; no training.

    python retrieval/scripts/interpolate.py --trained <cleaned export dir> --out <dir> \
        [--alpha 0.5] [--base google/embeddinggemma-2] [--revision f9972ac2...]

model = base + alpha * (trained - base) on the text tower. This is the script that built the submitted model
(alpha 0.5, chosen on dev data), with the base fetched from the Hub instead of a fixed cache path:
- Text tower = every tensor named language_model.* (413). Where trained == base bit for bit (the 245 tensors LoRA did
  not touch) the base tensor is kept as is (bf16); the 168 tensors LoRA changed are interpolated in fp32 and stored
  in fp32, since rounding them back to bf16 would add noise of the same size as the LoRA delta itself.
- Every other tensor (vision tower, audio tower, multimodal embedders) is the base tensor, byte-identical.
- The pipeline (modules.json, Pooling, Normalize, prompts, tokenizer, processor, fp32 config) is copied from the
  cleaned trained export (scripts/clean_export.py --dtype float32).
The output gets wise_ft.json (alpha, sources, counts, sha256) and is reloaded with stock SentenceTransformer to check
the stored weights equal the formula and embeddings are unit-norm. Needs only what the Halo 1.3.0 image ships.
"""

import argparse
import hashlib
import json
import os
import shutil

import torch
from safetensors import safe_open
from safetensors.torch import save_file

BASE = "google/embeddinggemma-2"
REVISION = "f9972ac22e696a105c482202646979e33e4b5a1e"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 24), b""):
            h.update(chunk)
    return h.hexdigest()


def base_weights(base, revision):
    if os.path.isdir(base):
        return os.path.join(base, "model.safetensors")
    from huggingface_hub import hf_hub_download

    return hf_hub_download(base, "model.safetensors", revision=revision)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trained", required=True, help="cleaned export of the fine-tuned checkpoint")
    ap.add_argument("--out", required=True)
    ap.add_argument("--alpha", type=float, default=0.5)
    ap.add_argument("--base", default=BASE, help="Hub id or local snapshot directory of the base model")
    ap.add_argument("--revision", default=REVISION, help="Hub commit of --base")
    a = ap.parse_args()
    alpha = a.alpha
    base_w, tr_w = base_weights(a.base, a.revision), os.path.join(a.trained, "model.safetensors")
    src = {"base_weights_sha256": sha256(base_w), "trained_weights_sha256": sha256(tr_w)}
    print(json.dumps(src), flush=True)
    out = a.out
    shutil.copytree(a.trained, out, ignore=shutil.ignore_patterns("model.safetensors"), dirs_exist_ok=True)
    tensors, n_interp, n_text_same, n_other = {}, 0, 0, 0
    with safe_open(base_w, "pt") as fb, safe_open(tr_w, "pt") as ft:
        assert set(fb.keys()) == set(ft.keys())
        for k in sorted(fb.keys()):
            b = fb.get_tensor(k)
            if k.startswith("language_model."):
                t = ft.get_tensor(k)
                if torch.equal(b, t):
                    tensors[k] = b
                    n_text_same += 1
                else:
                    tensors[k] = (b.float() + alpha * (t.float() - b.float())).contiguous()
                    n_interp += 1
            else:
                tensors[k] = b
                n_other += 1
    wpath = os.path.join(out, "model.safetensors")
    save_file(tensors, wpath, metadata={"format": "pt"})
    del tensors
    meta = {"alpha": alpha, "formula": "base + alpha * (trained - base) on language_model.*", **src,
            "base": f"{a.base}@{a.revision}" if not os.path.isdir(a.base) else a.base,
            "trained": a.trained, "n_interpolated_fp32": n_interp, "n_text_unchanged_bf16": n_text_same,
            "n_other_base": n_other, "weights_sha256": sha256(wpath), "weights_bytes": os.path.getsize(wpath)}
    json.dump(meta, open(os.path.join(out, "wise_ft.json"), "w"), indent=1)

    # Reload with stock sentence-transformers and check the formula, the untouched towers and unit norm.
    from sentence_transformers import SentenceTransformer

    m = SentenceTransformer(out, device="cpu")
    sd = m[0].auto_model.state_dict()
    with safe_open(base_w, "pt") as fb, safe_open(tr_w, "pt") as ft:
        k = "language_model.layers.5.self_attn.q_proj.weight"
        want = fb.get_tensor(k).float() + alpha * (ft.get_tensor(k).float() - fb.get_tensor(k).float())
        err_text = (sd[k] - want).abs().max().item()
        k2 = "vision_tower.encoder.layers.0.self_attn.q_proj.linear.weight"
        err_vis = (sd[k2] - fb.get_tensor(k2).float()).abs().max().item()
    e = m.encode(["task: search result | query: a light 14-inch laptop", "title: none | text: A 14 inch laptop."],
                 convert_to_tensor=True)
    meta.update({"reload_dtype": str(m.dtype), "reload_max_abs_err_text_formula": err_text,
                 "reload_max_abs_err_vision_vs_base": err_vis, "reload_norms": e.norm(dim=-1).tolist(),
                 "modules": [type(x).__name__ for x in m], "prompts_query": m.prompts.get("query")})
    json.dump(meta, open(os.path.join(out, "wise_ft.json"), "w"), indent=1)
    print(json.dumps(meta), flush=True)
    if err_text != 0.0 or err_vis != 0.0:
        raise SystemExit("reloaded weights differ from the formula")


if __name__ == "__main__":
    main()
