"""Encode the frozen corpus and queries with ONE dense model (run through bakeoff/heavy.sh, one model per call).

usage: <bakeoff venv python> -I embed.py <workspace> <model-key>     model-key in {eg2, eg2-ft, eg2-wise}
Reuses the retrieval bake-off's own loader and encoder (BK/retrieval/scripts/embed_eval.py: load(), enc()) and its
model registry (common.py MODELS: same repo/revision/local path, same prompts), so the settings are exactly the
bake-off's public-set settings: fp32 on MPS, text tower only, max_seq_length = min(model default, 512), L2-normalised.
Writes runs/emb/<key>.npz (D, Q, doc_ids, query_ids) and runs/emb/<key>.meta.json.
"""
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
# shared copy: the retrieval bake-off's scripts folder (common.py, embed_eval.py) is not part of this repository; point
# BAKEOFF_SCRIPTS at it. Its settings: sentence-transformers, fp32, text tower only (vision_config=None,
# audio_config=None), max_seq_length 512, the model's query/document prompts, normalised embeddings, batch 8 / 32.
if "BAKEOFF_SCRIPTS" not in os.environ:
    sys.exit("set BAKEOFF_SCRIPTS to the retrieval bake-off scripts folder (common.py, embed_eval.py)")
BKS = Path(os.environ["BAKEOFF_SCRIPTS"])
sys.path.insert(0, str(BKS))
import numpy as np  # noqa: E402
import torch  # noqa: E402

import common as C  # noqa: E402
import embed_eval as E  # noqa: E402


def main():
    ws, key = Path(sys.argv[1]).resolve(), sys.argv[2]
    assert key in ("eg2", "eg2-ft", "eg2-wise")
    corpus = [json.loads(x) for x in open(ws / "data" / "corpus.jsonl")]
    queries = [json.loads(x) for x in open(ws / "data" / "queries.jsonl")]
    m = C.MODELS[key]
    out = ws / "runs" / "emb"
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    model, path = E.load(key)
    load_s = time.perf_counter() - t0
    docs = [d["text"] for d in corpus]
    qs = [q["text"] for q in queries]
    tok = model.tokenizer
    ntok = [len(tok(m["dp"] + d)["input_ids"]) for d in docs]
    t = time.perf_counter()
    D = E.enc(model, docs, m["dp"], 8)
    t_docs = time.perf_counter() - t
    t = time.perf_counter()
    Q = E.enc(model, qs, m["qp"], 32)
    t_q = time.perf_counter() - t
    np.savez(out / f"{key}.npz", D=D, Q=Q, doc_ids=np.array([d["doc_id"] for d in corpus]),
             query_ids=np.array([q["query_id"] for q in queries]))
    import sentence_transformers
    import transformers
    meta = {"key": key, "label": m["label"], "repo_or_path": m.get("repo") or str(m.get("path")), "revision": m["rev"],
            "query_prompt": m["qp"], "doc_prompt": m["dp"], "max_seq_length": model.max_seq_length,
            "device": str(model.device), "dtype": "float32", "torch": torch.__version__,
            "sentence_transformers": sentence_transformers.__version__, "transformers": transformers.__version__,
            "n_docs": len(docs), "n_queries": len(qs), "dim": int(D.shape[1]), "load_s": round(load_s, 1),
            "docs_s": round(t_docs, 1), "queries_s": round(t_q, 2),
            "doc_tokens_with_prompt": {"max": int(max(ntok)), "p50": int(np.median(ntok)),
                                       "n_over_max_seq": int(sum(n > model.max_seq_length for n in ntok))},
            "nan_rows": int(np.isnan(D).any(1).sum() + np.isnan(Q).any(1).sum()), "oom_retries": list(E.OOM_EVENTS),
            "peak_rss_mb": round(C.peak_rss_mb(), 0)}
    (out / f"{key}.meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
