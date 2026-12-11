"""Score an embedding model on the frozen RR test split: the competition's eval_command.

    python retrieval/scripts/judge_eval.py --model <Hub id or local dir> [--seed 0] [--out DIR]

Runs inside the public Halo 1.3.0 image with what it ships (torch, sentence-transformers, numpy): it installs
nothing, needs no token, and downloads only public models (the base, and --model when it is a Hub id). It scores the
untuned base google/embeddinggemma-2 (pinned revision) and --model on retrieval/data/test (581 queries over 3,352
documents), then prints nDCG@10, Recall@10, MRR@10, hard-negative rejection, target rejection and pairwise accuracy
(overall, per query type and at the Matryoshka dimensions 512/256/128) and, with two models, a paired bootstrap 95% CI
of the nDCG@10 difference. With --model equal to the base id only the base is scored. The last line printed is a JSON
summary; files go to --out (default /tmp/rr-judge-eval, outside the repository).

Same setup for both models: stock SentenceTransformer load in float32, query prompt "task: search result | query: ",
document prompt "title: none | text: ", unit-norm embeddings, exhaustive cosine search over the whole split corpus;
metrics come from retrieval/eval.py's evaluate() unchanged.

Deterministic: encoding has no sampling and no dropout, and ties are broken by corpus order. --seed is accepted (and
recorded) for a 3-seed protocol, but every seed gives the same numbers.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import random
import time
from pathlib import Path

import numpy as np

RR = Path(__file__).resolve().parent.parent  # retrieval/
spec = importlib.util.spec_from_file_location("rr_eval", RR / "eval.py")
rr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rr)

BASE = "google/embeddinggemma-2"
BASE_REVISION = "f9972ac22e696a105c482202646979e33e4b5a1e"
QP, DP = "task: search result | query: ", "title: none | text: "
DIMS = (512, 256, 128)


def pick_device(name: str | None) -> str:
    import torch

    if name:
        return name
    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


def seed_all(seed: int) -> None:
    import torch

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def per_query_ndcg(scores, corpus, queries, qrels) -> dict[str, float]:
    """eval.py evaluate()'s nDCG@10, kept per query (same order, same skips)."""
    doc_idx = {d["doc_id"]: i for i, d in enumerate(corpus)}
    out = {}
    for qi, q in enumerate(queries):
        rel = [doc_idx[d] for d in qrels.get(q["query_id"], ()) if d in doc_idx]
        if not rel:
            continue
        top10 = np.argsort(-scores[qi], kind="stable")[:10]
        relset = set(rel)
        hits = [1 if i in relset else 0 for i in top10]
        dcg = sum(h / np.log2(r + 2) for r, h in enumerate(hits))
        idcg = sum(1 / np.log2(r + 2) for r in range(min(len(rel), 10)))
        out[q["query_id"]] = dcg / idcg
    return out


def score_model(source: str, revision: str | None, corpus, queries, qrels, device: str, batch_size: int) -> dict:
    import torch
    from sentence_transformers import SentenceTransformer

    t0 = time.perf_counter()
    model = SentenceTransformer(source, revision=revision, device=device, model_kwargs={"dtype": torch.float32})
    t_load = time.perf_counter() - t0
    kw = {"batch_size": batch_size, "normalize_embeddings": True, "convert_to_numpy": True, "show_progress_bar": False}
    t0 = time.perf_counter()
    D = model.encode([d["text"] for d in corpus], prompt=DP, **kw).astype(np.float32)
    Q = model.encode([q["text"] for q in queries], prompt=QP, **kw).astype(np.float32)
    t_enc = time.perf_counter() - t0
    S = Q @ D.T
    res = {"source": source, "revision": revision, "dtype": str(model.dtype), "dim": int(D.shape[1]),
           "load_s": round(t_load, 1), "encode_s": round(t_enc, 1),
           "metrics": rr.evaluate(S, corpus, queries, qrels), "matryoshka": {}}
    for dim in DIMS:
        Dt = D[:, :dim] / np.linalg.norm(D[:, :dim], axis=1, keepdims=True)
        Qt = Q[:, :dim] / np.linalg.norm(Q[:, :dim], axis=1, keepdims=True)
        res["matryoshka"][str(dim)] = rr.evaluate(Qt @ Dt.T, corpus, queries, qrels)["overall"]
    pq = per_query_ndcg(S, corpus, queries, qrels)
    assert abs(np.mean(list(pq.values())) - res["metrics"]["overall"]["ndcg10"]) < 1e-9
    del model
    if device == "cuda":
        torch.cuda.empty_cache()
    return res | {"_per_query": pq, "_scores": S}


def line(name: str, m: dict) -> str:
    o = m["metrics"]["overall"]
    mat = " ".join(f"{d}d {m['matryoshka'][d]['ndcg10']:.4f}" for d in m["matryoshka"])
    return (f"{name:5s} nDCG@10 {o['ndcg10']:.4f} R@10 {o['r10']:.4f} MRR@10 {o['mrr10']:.4f} "
            f"HN-rejection {o['hn_reject']:.4f} target-rejection {o['hn_reject_target']:.4f} "
            f"pairwise {o['pair_acc']:.4f} | nDCG@10 at {mat}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--model", required=True, help="model to score: Hugging Face repo id or local directory")
    ap.add_argument("--revision", default=None, help="Hub commit of --model (Hub ids only)")
    ap.add_argument("--base", default=BASE, help="untuned base model (Hub id)")
    ap.add_argument("--base-revision", default=BASE_REVISION, help="Hub commit of --base")
    ap.add_argument("--no-base", action="store_true", help="score --model only")
    ap.add_argument("--split", default="test", choices=["test", "dev"])
    ap.add_argument("--seed", type=int, default=0, help="recorded only: scoring is deterministic")
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--device", default=None, help="default: cuda, else mps, else cpu")
    ap.add_argument("--out", type=Path, default=Path("/tmp/rr-judge-eval"))
    args = ap.parse_args(argv)

    seed_all(args.seed)
    device = pick_device(args.device)
    corpus, queries, qrels = rr.load_split(args.split)
    runs = {}
    if not args.no_base:
        runs["base"] = (args.base, args.base_revision)
    if args.model != args.base:
        runs["model"] = (args.model, args.revision)
    args.out.mkdir(parents=True, exist_ok=True)
    summary: dict = {"split": args.split, "n_queries": len(queries), "n_docs": len(corpus), "seed": args.seed,
                     "device": device, "query_prompt": QP, "doc_prompt": DP, "results": {}}
    per_query = {}
    for name, (src, rev) in runs.items():
        res = score_model(src, rev, corpus, queries, qrels, device, args.batch_size)
        per_query[name] = res.pop("_per_query")
        np.save(args.out / f"{name}-seed{args.seed}.scores.npy", res.pop("_scores"))
        summary["results"][name] = res
        print(line(name, res), flush=True)
    if len(per_query) == 2:
        qids = sorted(per_query["base"])
        diff = np.array([per_query["model"][q] - per_query["base"][q] for q in qids])
        rng = np.random.default_rng(0)
        boots = diff[rng.integers(0, len(diff), size=(10000, len(diff)))].mean(axis=1)
        lo, hi = np.percentile(boots, [2.5, 97.5])
        summary["ndcg10_diff"] = {"model_minus_base": float(diff.mean()), "ci95_paired_bootstrap": [float(lo), float(hi)],
                                  "resamples": 10000, "share_improved": float((diff > 0).mean()),
                                  "share_worse": float((diff < 0).mean())}
        print(f"model - base nDCG@10 {diff.mean():+.4f} (95% CI {lo:+.4f} .. {hi:+.4f}; paired bootstrap, "
              f"10,000 resamples over {len(qids)} queries)", flush=True)
    (args.out / f"judge_summary-seed{args.seed}.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
