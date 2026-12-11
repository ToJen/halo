"""Public regression check (evaluation only): nDCG@10 of several EmbeddingGemma-2 models on BEIR/MTEB retrieval tasks,
with the same code, prompts and precision for every model.

    python public_eval.py --out results.json --model untuned=google/embeddinggemma-2@f9972ac2... --model trained=/path

Data: mteb/scifact and mteb/nfcorpus (Hugging Face, pinned revisions), the qrels split given by --splits (default
test; model selection uses scifact=train,nfcorpus=dev), queries with at least one relevant document. Documents are "title text" (BEIR convention) behind the documented document prompt
"title: none | text: "; queries take "task: search result | query: ". fp32, cosine on normalized embeddings,
exhaustive search. nDCG@10 with graded linear gains (trec_eval / pytrec_eval ndcg_cut_10 convention).
"""

import argparse
import csv
import json
import math
import time

import numpy as np
import torch
from huggingface_hub import hf_hub_download
from sentence_transformers import SentenceTransformer

TASKS = {
    "scifact": ("mteb/scifact", "cf10ab6856b15b0e670ef8ae5dae4e266c12d035"),
    "nfcorpus": ("mteb/nfcorpus", "52ac3f19d3449632d9f00aab0ad34a110fc03816"),
}
QP, DP = "task: search result | query: ", "title: none | text: "


def load_task(repo, rev, split="test"):
    get = lambda f: hf_hub_download(repo, f, repo_type="dataset", revision=rev)  # noqa: E731
    corpus = [json.loads(x) for x in open(get("corpus.jsonl"))]
    queries = {q["_id"]: q["text"] for q in map(json.loads, open(get("queries.jsonl")))}
    qrels: dict = {}
    with open(get(f"qrels/{split}.tsv")) as f:
        r = csv.reader(f, delimiter="\t")
        next(r)
        for qid, did, score in r:
            if int(score) > 0:
                qrels.setdefault(qid, {})[did] = int(score)
    qids = [q for q in qrels if q in queries]
    docs = [(d["_id"], f"{d.get('title') or ''} {d['text']}".strip()) for d in corpus]
    return docs, [(q, queries[q]) for q in qids], qrels


def ndcg10(order_ids, rels):
    dcg = sum(rels.get(d, 0) / math.log2(i + 2) for i, d in enumerate(order_ids[:10]))
    ideal = sorted(rels.values(), reverse=True)[:10]
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    return dcg / idcg if idcg > 0 else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", action="append", required=True, help="name=hub_id@revision or name=/local/path")
    ap.add_argument("--out", required=True)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--splits", default="scifact=test,nfcorpus=test",
                    help="qrels split per task, e.g. scifact=train,nfcorpus=dev for model selection")
    a = ap.parse_args()
    splits = dict(x.split("=") for x in a.splits.split(","))
    data = {t: load_task(*TASKS[t], splits[t]) for t in TASKS}
    res = {"tasks": {t: {"repo": TASKS[t][0], "revision": TASKS[t][1], "split": splits[t], "n_docs": len(data[t][0]),
                         "n_queries": len(data[t][1])} for t in TASKS}, "models": {}}
    for spec in a.model:
        name, src = spec.split("=", 1)
        repo, _, rev = src.partition("@")
        t0 = time.time()
        model = SentenceTransformer(repo, revision=rev or None, device="cuda" if torch.cuda.is_available() else "cpu",
                                    model_kwargs={"dtype": torch.float32})
        out = {"source": src, "dtype": str(model.dtype), "max_seq_length": model.max_seq_length, "tasks": {}}
        for t, (docs, queries, qrels) in data.items():
            D = model.encode([x for _, x in docs], prompt=DP, batch_size=a.batch_size, normalize_embeddings=True,
                             convert_to_tensor=True)
            Q = model.encode([x for _, x in queries], prompt=QP, batch_size=a.batch_size, normalize_embeddings=True,
                             convert_to_tensor=True)
            top = torch.topk(Q @ D.T, k=10, dim=1).indices.cpu().numpy()
            per_q = {qid: ndcg10([docs[j][0] for j in top[i]], qrels[qid]) for i, (qid, _) in enumerate(queries)}
            out["tasks"][t] = {"ndcg10": float(np.mean(list(per_q.values()))), "per_query": per_q}
            print(f"{name} {t}/{splits[t]}: nDCG@10 {out['tasks'][t]['ndcg10']:.4f} ({len(per_q)} queries)", flush=True)
        out["minutes"] = (time.time() - t0) / 60
        res["models"][name] = out
        del model
        torch.cuda.empty_cache()
    json.dump(res, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
