"""Score retrievers on the RR benchmark (data/{split}/corpus.jsonl, queries.jsonl, qrels.tsv).

One model per process (so peak RSS is that model's):
  python eval.py --split test --model bm25
  python eval.py --split test --model fts5
  python eval.py --split test --model minilm
  python eval.py --split test --model qwen3emb
  python eval.py --split test --model eg2
  python eval.py --split test --model st:/path/to/trained --query-prompt "task: search result | query: " \
      --doc-prompt "title: none | text: " --name my-tuned      (any sentence-transformers model)
  python eval.py --split test --model hybrid --fuse bm25,eg2     (reciprocal-rank fusion, k=60)
  python eval.py --split test --model rerank --base hybrid-bm25+eg2 --rerank-k 50
  python eval.py --report test dev                                (writes the markdown tables)

Each run writes results/{split}/{name}.json (metrics overall, per query type, Matryoshka dims, efficiency) and
results/{split}/{name}.scores.npy (query x doc scores; used by fusion and reranking).

Metrics. Recall@k = relevant docs in top k / all relevant docs; nDCG@10 (binary gains); MRR@10 (first relevant);
hard-negative rejection = share of queries whose best-ranked positive is above ALL its designated hard negatives;
target rejection = the same test for the group's target record (the near-duplicate the negatives were derived
from: each differs from it in exactly one constraint), which stays hard when a query has many positives;
pairwise accuracy = mean over queries of the share of (positive, designated hard negative) pairs ranked correctly.
Ties count as failures for both hard-negative metrics.
"""

import argparse
import json
import os
import resource
import statistics
import sys
import time
from pathlib import Path

import numpy as np

RR = Path(__file__).resolve().parent
DATA = RR / "data"
RES = RR / "results"

MODELS = {
    "minilm": {"repo": "sentence-transformers/all-MiniLM-L6-v2", "rev": "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
               "qp": None, "dp": None, "dims": None},
    "qwen3emb": {"repo": "Qwen/Qwen3-Embedding-0.6B", "rev": "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3",
                 "qp_name": "query", "dp": None, "dims": [1024, 768, 512, 256, 128]},
    "eg2": {"repo": "google/embeddinggemma-2", "rev": "f9972ac22e696a105c482202646979e33e4b5a1e",
            "qp_name": "SearchQuery", "dp_name": "Document", "dims": [768, 512, 256, 128]},
}
QTYPES = ["semantic", "numeric", "temporal", "catfeat", "contradiction", "multi"]


# ----------------------------------------------------------------------------------------------- data
def load_split(split):
    d = DATA / split
    corpus = [json.loads(x) for x in open(d / "corpus.jsonl")]
    queries = [json.loads(x) for x in open(d / "queries.jsonl")]
    qrels = {}
    with open(d / "qrels.tsv") as f:
        next(f)
        for line in f:
            q, doc, s = line.rstrip("\n").split("\t")
            if int(s) > 0:
                qrels.setdefault(q, set()).add(doc)
    return corpus, queries, qrels


def peak_rss_mb():
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return r / (1024 * 1024) if sys.platform == "darwin" else r / 1024


def dir_size_gb(path):
    tot = 0
    for root, _, files in os.walk(path):
        for f in files:
            p = os.path.join(root, f)
            tot += os.path.getsize(os.path.realpath(p))
    return tot / 1e9


# ----------------------------------------------------------------------------------------------- metrics
def evaluate(scores, corpus, queries, qrels):
    """scores: [n_queries, n_docs] (higher = better). Returns overall + per-type metrics."""
    doc_idx = {d["doc_id"]: i for i, d in enumerate(corpus)}
    per_q = []
    for qi, q in enumerate(queries):
        s = scores[qi]
        rel = [doc_idx[d] for d in qrels.get(q["query_id"], ()) if d in doc_idx]
        if not rel:
            continue
        order = np.argsort(-s, kind="stable")
        top10 = order[:10]
        relset = set(rel)
        hits = [1 if i in relset else 0 for i in top10]
        dcg = sum(h / np.log2(r + 2) for r, h in enumerate(hits))
        idcg = sum(1 / np.log2(r + 2) for r in range(min(len(rel), 10)))
        mrr = next((1 / (r + 1) for r, h in enumerate(hits) if h), 0.0)
        m = {"qtype": q["qtype"], "r5": sum(hits[:5]) / len(rel), "r10": sum(hits) / len(rel),
             "ndcg10": dcg / idcg, "mrr10": mrr, "n_rel": len(rel)}
        hn = [doc_idx[d] for d in q.get("hard_negatives", []) if d in doc_idx and d not in qrels.get(q["query_id"], ())]
        if hn:
            best_pos = max(s[i] for i in rel)
            m["hn_reject"] = float(all(best_pos > s[h] for h in hn))
            m["pair_acc"] = float(np.mean([s[p] > s[h] for p in rel for h in hn]))
            t = q.get("target")
            if t in doc_idx and doc_idx[t] in relset:  # the record the hard negatives were derived from
                m["hn_reject_target"] = float(all(s[doc_idx[t]] > s[h] for h in hn))
        per_q.append(m)

    def agg(rows):
        out = {"n": len(rows)}
        for k in ("r5", "r10", "ndcg10", "mrr10"):
            out[k] = float(np.mean([r[k] for r in rows])) if rows else None
        hrows = [r for r in rows if "hn_reject" in r]
        out["hn_reject"] = float(np.mean([r["hn_reject"] for r in hrows])) if hrows else None
        out["pair_acc"] = float(np.mean([r["pair_acc"] for r in hrows])) if hrows else None
        out["n_hn"] = len(hrows)
        trows = [r for r in rows if "hn_reject_target" in r]
        out["hn_reject_target"] = float(np.mean([r["hn_reject_target"] for r in trows])) if trows else None
        return out

    res = {"overall": agg(per_q)}
    for t in QTYPES:
        res[t] = agg([r for r in per_q if r["qtype"] == t])
    return res


# ----------------------------------------------------------------------------------------------- lexical
def tokenize(t):
    import re
    return re.findall(r"[a-z0-9]+", t.lower().replace(",", ""))


def run_bm25(corpus, queries):
    from rank_bm25 import BM25Okapi

    t0 = time.perf_counter()
    bm = BM25Okapi([tokenize(d["text"]) for d in corpus])
    t_index = time.perf_counter() - t0
    lat, rows = [], []
    for q in queries:
        t = time.perf_counter()
        rows.append(bm.get_scores(tokenize(q["text"])))
        lat.append(time.perf_counter() - t)
    return np.array(rows, dtype=np.float32), t_index, lat, {"params": "BM25Okapi k1=1.5 b=0.75, lowercase alnum tokens"}


def run_fts5(corpus, queries):
    import sqlite3

    con = sqlite3.connect(":memory:")
    t0 = time.perf_counter()
    con.execute("create virtual table docs using fts5(text, tokenize='unicode61')")
    con.executemany("insert into docs(rowid, text) values (?, ?)", [(i, d["text"]) for i, d in enumerate(corpus)])
    con.commit()
    t_index = time.perf_counter() - t0
    n = len(corpus)
    lat, rows = [], []
    for q in queries:
        toks = sorted(set(tokenize(q["text"])))
        t = time.perf_counter()
        s = np.full(n, -1e9, dtype=np.float32)
        if toks:
            expr = " OR ".join(f'"{w}"' for w in toks)
            for rowid, score in con.execute("select rowid, bm25(docs) from docs where docs match ?", (expr,)):
                s[rowid] = -score  # fts5 bm25 is lower-is-better
        rows.append(s)
        lat.append(time.perf_counter() - t)
    return np.array(rows), t_index, lat, {"params": "SQLite FTS5 unicode61, OR of query tokens, bm25()"}


# ----------------------------------------------------------------------------------------------- dense
def device():
    import torch
    return "mps" if torch.backends.mps.is_available() else "cpu"


def load_st(key, path=None):
    import torch
    from sentence_transformers import SentenceTransformer

    if path:
        return SentenceTransformer(path, device=device()), path
    m = MODELS[key]
    kw = {"revision": m["rev"], "device": device()}
    if key == "eg2":
        kw["model_kwargs"] = {"torch_dtype": torch.float32}  # card: bf16 or fp32, never fp16
        try:  # text-only: drop the vision and audio encoders (model card, "Selective Encoder Loading")
            model = SentenceTransformer(m["repo"], config_kwargs={"vision_config": None, "audio_config": None}, **kw)
            model._rr_text_only = True
            return model, m["repo"]
        except Exception as e:  # noqa: BLE001
            print(f"[eval] text-only load failed ({type(e).__name__}: {e}); loading full model", flush=True)
    model = SentenceTransformer(m["repo"], **kw)
    return model, m["repo"]


def encode(model, texts, prompt=None, prompt_name=None, bs=32):
    kw = {"batch_size": bs, "normalize_embeddings": True, "convert_to_numpy": True, "show_progress_bar": False}
    if prompt_name:
        kw["prompt_name"] = prompt_name
    elif prompt:
        kw["prompt"] = prompt
    return model.encode(texts, **kw).astype(np.float32)


def run_dense(key, corpus, queries, path=None, qp=None, dp=None, dims=None, lat_n=100):
    model, src = load_st(key, path)
    m = MODELS.get(key, {})
    qpn, dpn = m.get("qp_name"), m.get("dp_name")
    if path:
        qpn = dpn = None
    qp = qp if qp is not None else m.get("qp")
    dp = dp if dp is not None else m.get("dp")
    docs = [d["text"] for d in corpus]
    encode(model, docs[:16], dp, dpn)  # warm-up
    t0 = time.perf_counter()
    D = encode(model, docs, dp, dpn)
    t_index = time.perf_counter() - t0
    Q = encode(model, [q["text"] for q in queries], qp, qpn)
    lat = []
    for q in queries[:lat_n]:  # single-query latency: encode + brute-force search over the corpus
        t = time.perf_counter()
        v = encode(model, [q["text"]], qp, qpn, bs=1)
        _ = np.argsort(-(D @ v[0]))[:10]
        lat.append(time.perf_counter() - t)
    extra = {"source": src, "query_prompt": qp or (model.prompts.get(qpn) if qpn else None),
             "doc_prompt": dp or (model.prompts.get(dpn) if dpn else None), "dim": int(D.shape[1]),
             "n_params": int(sum(p.numel() for p in model.parameters())),
             "text_only": bool(getattr(model, "_rr_text_only", False))}
    mats = {}
    for dim in (dims or []):
        if dim >= D.shape[1]:
            continue
        Dt = D[:, :dim] / np.linalg.norm(D[:, :dim], axis=1, keepdims=True)
        Qt = Q[:, :dim] / np.linalg.norm(Q[:, :dim], axis=1, keepdims=True)
        mats[dim] = Qt @ Dt.T
    return Q @ D.T, t_index, lat, extra, mats, model


# ----------------------------------------------------------------------------------------------- fusion, rerank
def rrf(score_mats, k=60):
    out = np.zeros_like(score_mats[0], dtype=np.float64)
    for s in score_mats:
        ranks = np.argsort(np.argsort(-s, axis=1, kind="stable"), axis=1, kind="stable")
        out += 1.0 / (k + ranks + 1)
    return out.astype(np.float32)


class Qwen3Reranker:
    """Qwen3-Reranker-0.6B as documented on its model card (yes/no logits after the chat-formatted prompt), with
    logits_to_keep=1 so only the last position's LM head is computed (the full-sequence head dominates cost on MPS)."""

    PREFIX = ("<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the "
              "Instruct provided. Note that the answer can only be \"yes\" or \"no\".<|im_end|>\n<|im_start|>user\n")
    SUFFIX = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    TASK = "Given a web search query, retrieve relevant passages that answer the query"

    def __init__(self, rev="e61197ed45024b0ed8a2d74b80b4d909f1255473"):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained("Qwen/Qwen3-Reranker-0.6B", revision=rev, padding_side="left")
        self.model = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3-Reranker-0.6B", revision=rev,
                                                          dtype=torch.float32).to(device()).eval()
        self.yes = self.tok.convert_tokens_to_ids("yes")
        self.no = self.tok.convert_tokens_to_ids("no")
        self.pre = self.tok.encode(self.PREFIX, add_special_tokens=False)
        self.suf = self.tok.encode(self.SUFFIX, add_special_tokens=False)

    def predict(self, pairs, batch_size=16):
        torch = self.torch
        out = []
        for i in range(0, len(pairs), batch_size):
            texts = [f"<Instruct>: {self.TASK}\n<Query>: {q}\n<Document>: {d}" for q, d in pairs[i:i + batch_size]]
            enc = self.tok(texts, padding=False, truncation=True, max_length=1024, add_special_tokens=False)
            ids = [self.pre + x + self.suf for x in enc["input_ids"]]
            batch = self.tok.pad({"input_ids": ids}, padding=True, pad_to_multiple_of=128, return_tensors="pt").to(self.model.device)
            with torch.no_grad():
                logits = self.model(**batch, logits_to_keep=1).logits[:, -1, :]
            two = torch.stack([logits[:, self.no], logits[:, self.yes]], dim=1).float()
            out += torch.log_softmax(two, dim=1)[:, 1].exp().cpu().tolist()
        return out


def run_rerank(corpus, queries, base_scores, k=50, bs=16):
    t0 = time.perf_counter()
    rr = Qwen3Reranker()
    t_load = time.perf_counter() - t0
    out = base_scores.astype(np.float32).copy()
    out = (out - out.min()) / (out.max() - out.min() + 1e-9)  # base order kept below the reranked block
    lat = []
    for qi, q in enumerate(queries):
        top = np.argsort(-base_scores[qi], kind="stable")[:k]
        t = time.perf_counter()
        s = rr.predict([(q["text"], corpus[i]["text"]) for i in top], batch_size=bs)
        lat.append(time.perf_counter() - t)
        out[qi, top] = 10.0 + np.asarray(s, dtype=np.float32)
    return out, None, lat, {"n_params": int(sum(p.numel() for p in rr.model.parameters())), "rerank_k": k,
                            "load_s": t_load, "latency_note": "p50 = reranking one query's top-k"}


# ----------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test")
    ap.add_argument("--model")
    ap.add_argument("--name")
    ap.add_argument("--query-prompt")
    ap.add_argument("--doc-prompt")
    ap.add_argument("--dims", default="")
    ap.add_argument("--fuse", default="bm25,eg2")
    ap.add_argument("--base", default="hybrid-bm25+eg2")
    ap.add_argument("--rerank-k", type=int, default=50)
    ap.add_argument("--report", nargs="*")
    a = ap.parse_args()
    if a.report is not None:
        return report(a.report)
    corpus, queries, qrels = load_split(a.split)
    out_dir = RES / a.split
    out_dir.mkdir(parents=True, exist_ok=True)
    name = a.name or a.model
    info = {"model": a.model, "split": a.split, "n_docs": len(corpus), "n_queries": len(queries)}
    mats = {}
    if a.model == "bm25":
        S_, t_index, lat, extra = run_bm25(corpus, queries)
        info["disk_gb"] = 0.0
    elif a.model == "fts5":
        S_, t_index, lat, extra = run_fts5(corpus, queries)
        info["disk_gb"] = 0.0
    elif a.model == "hybrid":
        parts = a.fuse.split(",")
        S_ = rrf([np.load(out_dir / f"{p}.scores.npy") for p in parts])
        name = a.name or "hybrid-" + "+".join(parts)
        t_index, lat, extra = None, [], {"fused": parts, "rrf_k": 60}
    elif a.model == "rerank":
        base = np.load(out_dir / f"{a.base}.scores.npy")
        S_, t_index, lat, extra = run_rerank(corpus, queries, base, a.rerank_k)
        name = a.name or f"rerank-{a.base}"
        extra["base"] = a.base
        from huggingface_hub import snapshot_download
        info["disk_gb"] = dir_size_gb(snapshot_download("Qwen/Qwen3-Reranker-0.6B",
                                                        revision="e61197ed45024b0ed8a2d74b80b4d909f1255473"))
    else:
        path = a.model[3:] if a.model.startswith("st:") else None
        key = None if path else a.model
        dims = [int(x) for x in a.dims.split(",") if x] or (MODELS[key]["dims"] if key else None)
        S_, t_index, lat, extra, mats, model = run_dense(key, corpus, queries, path, a.query_prompt, a.doc_prompt,
                                                         dims)
        if path:
            info["disk_gb"] = dir_size_gb(path)
        else:
            from huggingface_hub import snapshot_download
            info["disk_gb"] = dir_size_gb(snapshot_download(MODELS[key]["repo"], revision=MODELS[key]["rev"]))
    info.update(extra)
    info["metrics"] = evaluate(S_, corpus, queries, qrels)
    if mats:
        info["matryoshka"] = {str(d): evaluate(m, corpus, queries, qrels)["overall"] for d, m in mats.items()}
    info["index_s_per_1k_docs"] = (t_index / len(corpus) * 1000) if t_index is not None else None
    info["query_latency_ms_p50"] = statistics.median(lat) * 1000 if lat else None
    info["peak_rss_mb"] = peak_rss_mb()
    np.save(out_dir / f"{name}.scores.npy", S_.astype(np.float32))
    json.dump(info, open(out_dir / f"{name}.json", "w"), indent=1)
    o = info["metrics"]["overall"]
    print(f"[{a.split}] {name}: nDCG@10 {o['ndcg10']:.3f} R@10 {o['r10']:.3f} MRR@10 {o['mrr10']:.3f} "
          f"HNrej {o['hn_reject']:.3f} tgtrej {o['hn_reject_target']:.3f} pair {o['pair_acc']:.3f} | idx/1k {info['index_s_per_1k_docs']} "
          f"p50 {info['query_latency_ms_p50']} rss {info['peak_rss_mb']:.0f}MB")


def fmt(x, nd=3):
    return "-" if x is None else f"{x:.{nd}f}"


def report(splits):
    lines = []
    for split in splits:
        rows = sorted((json.load(open(p)) | {"_name": p.stem} for p in (RES / split).glob("*.json")),
                      key=lambda r: -r["metrics"]["overall"]["ndcg10"])
        if not rows:
            continue
        r0 = rows[0]
        lines += [f"### {split} ({r0['n_queries']} queries, {r0['n_docs']} docs)", "",
                  "| model | nDCG@10 | R@5 | R@10 | MRR@10 | HN rejection | target rejection | pairwise acc | "
                  "index s/1k docs | query p50 ms | peak RSS MB | disk GB |", "|" + "---|" * 12]
        for r in rows:
            o = r["metrics"]["overall"]
            lines.append(f"| {r['_name']} | {fmt(o['ndcg10'])} | {fmt(o['r5'])} | {fmt(o['r10'])} | {fmt(o['mrr10'])} | "
                         f"{fmt(o['hn_reject'])} | {fmt(o['hn_reject_target'])} | {fmt(o['pair_acc'])} | {fmt(r.get('index_s_per_1k_docs'), 2)} | "
                         f"{fmt(r.get('query_latency_ms_p50'), 1)} | {fmt(r.get('peak_rss_mb'), 0)} | "
                         f"{fmt(r.get('disk_gb'), 2)} |")
        lines += ["", f"nDCG@10 / target rejection by query type ({split}):", "",
                  "| model | " + " | ".join(QTYPES) + " |", "|" + "---|" * (len(QTYPES) + 1)]
        for r in rows:
            m = r["metrics"]
            lines.append(f"| {r['_name']} | " + " | ".join(
                f"{fmt(m[t]['ndcg10'])} / {fmt(m[t]['hn_reject_target'])}" for t in QTYPES) + " |")
        n = {t: rows[0]["metrics"][t]["n"] for t in QTYPES}
        lines += ["", "Queries per type: " + ", ".join(f"{t} {n[t]}" for t in QTYPES), ""]
        mrows = [r for r in rows if r.get("matryoshka")]
        if mrows:
            lines += [f"Matryoshka truncation ({split}; nDCG@10 / target rejection):", "", "| model | full | " +
                      " | ".join(["768", "512", "256", "128"]) + " |", "|---|---|---|---|---|---|"]
            for r in mrows:
                o = r["metrics"]["overall"]
                cells = [f"{fmt(r['matryoshka'][d]['ndcg10'])} / {fmt(r['matryoshka'][d]['hn_reject_target'])}"
                         if d in r["matryoshka"] else "-" for d in ["768", "512", "256", "128"]]
                lines.append(f"| {r['_name']} ({r.get('dim')}d) | {fmt(o['ndcg10'])} / {fmt(o['hn_reject_target'])} | " +
                             " | ".join(cells) + " |")
            lines.append("")
    text = "\n".join(lines)
    (RES / "tables.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
