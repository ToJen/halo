"""Metric script (frozen before any model is scored). numpy + rank_bm25 only.

usage: <bakeoff venv python> -I score.py <workspace>
Systems: bm25 (rank_bm25 BM25Okapi over the bake-off/eval.py tokenisation, full document text), eg2, eg2-ft, eg2-wise
(exhaustive cosine over runs/emb/<key>.npz). Ties are broken by corpus order (stable sort), as in the bake-off.

Per query, the documents listed in `condensed_out` (relevance undecidable from their text) are removed from the ranking
first. Metrics (binary relevance, RR conventions of the bake-off's common.per_query):
  ndcg10 (PRIMARY), r10, mrr10;
  tgt_reject  = target scored above every designated hard negative (<= 3 one-constraint-off near misses);
  hn_reject   = best relevant document scored above every designated hard negative;
  pair_acc    = share of (relevant, designated hard negative) pairs ordered correctly;
  tgt_reject_all (secondary) = target above EVERY near miss of the query.
Groups: all; qtype=<type>; source=<phones|ski>; has=<kind> (queries with at least one constraint of that kind).
95% CIs: percentile bootstrap over queries, 2,000 resamples, numpy default_rng(seed=0); differences vs the
interpolated model (eg2-wise) are paired (same resampled queries). Breakdowns by query type and by source.
Writes runs/scores.json, runs/per_query/<system>.jsonl, runs/tables.md.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

REF = "eg2-wise"
SYSTEMS = ["bm25", "eg2", "eg2-ft", "eg2-wise"]
LABEL = {"bm25": "BM25 (rank_bm25)", "eg2": "EmbeddingGemma-2 original", "eg2-ft": "plain fine-tune (epoch 1)",
         "eg2-wise": "interpolated a=0.5 (submitted)"}
METRICS = ["ndcg10", "r10", "mrr10", "tgt_reject", "hn_reject", "pair_acc", "tgt_reject_all"]
B, SEED = 2000, 0


def tokenize(t):  # identical to research/retrieval/eval.py and the bake-off's common.tokenize
    return re.findall(r"[a-z0-9]+", t.lower().replace(",", ""))


def boot(vals, b=B, seed=SEED):
    v = np.asarray(vals, dtype=np.float64)
    if len(v) == 0:
        return None
    idx = np.random.default_rng(seed).integers(0, len(v), size=(b, len(v)))
    m = v[idx].mean(axis=1)
    return {"mean": float(v.mean()), "ci": [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))], "n": len(v),
            "sum": float(v.sum())}


def per_query(S, corpus, queries, rel):
    doc_idx = {d["doc_id"]: i for i, d in enumerate(corpus)}
    rows = []
    for qi, q in enumerate(queries):
        s = np.asarray(S[qi], dtype=np.float64).copy()
        for d in q["condensed_out"]:
            s[doc_idx[d]] = -np.inf
        R = {doc_idx[d] for d in rel[q["query_id"]]}
        order = np.argsort(-s, kind="stable")
        top = order[:10]
        gains = [1.0 if i in R else 0.0 for i in top]
        dcg = sum(g / np.log2(r + 2) for r, g in enumerate(gains))
        idcg = sum(1.0 / np.log2(r + 2) for r in range(min(len(R), 10)))
        hn = [doc_idx[d] for d in q["hard_negatives"]]
        nm = [doc_idx[d] for d in q["near_miss"]]
        t = doc_idx[q["target"]]
        m = {"query_id": q["query_id"], "qtype": q["qtype"], "source": q["source"], "ndcg10": dcg / idcg,
             "r10": sum(gains) / len(R), "mrr10": next((1 / (r + 1) for r, g in enumerate(gains) if g), 0.0)}
        if hn:
            best = max(s[i] for i in R)
            m["hn_reject"] = float(all(best > s[h] for h in hn))
            m["pair_acc"] = float(np.mean([s[p] > s[h] for p in R for h in hn]))
            m["tgt_reject"] = float(all(s[t] > s[h] for h in hn))
        if nm:
            m["tgt_reject_all"] = float(all(s[t] > s[h] for h in nm))
        rows.append(m)
    return rows


def summarize(rows):
    return {k: boot([r[k] for r in rows if k in r]) for k in METRICS}


def main():
    ws = Path(sys.argv[1]).resolve()
    corpus = [json.loads(x) for x in open(ws / "data" / "corpus.jsonl")]
    queries = [json.loads(x) for x in open(ws / "data" / "queries.jsonl")]
    rel = {}
    with open(ws / "data" / "qrels.tsv") as f:
        next(f)
        for line in f:
            q, d, s = line.rstrip("\n").split("\t")
            if int(s) > 0:
                rel.setdefault(q, set()).add(d)
    mats = {}
    from rank_bm25 import BM25Okapi
    bm = BM25Okapi([tokenize(d["text"]) for d in corpus])
    mats["bm25"] = np.array([bm.get_scores(tokenize(q["text"])) for q in queries], dtype=np.float32)
    for k in SYSTEMS[1:]:
        p = ws / "runs" / "emb" / f"{k}.npz"
        if p.exists():
            z = np.load(p)
            assert list(z["doc_ids"]) == [d["doc_id"] for d in corpus]
            assert list(z["query_ids"]) == [q["query_id"] for q in queries]
            mats[k] = z["Q"] @ z["D"].T
    per = {k: per_query(S, corpus, queries, rel) for k, S in mats.items()}
    (ws / "runs" / "per_query").mkdir(parents=True, exist_ok=True)
    for k, rows in per.items():
        with open(ws / "runs" / "per_query" / f"{k}.jsonl", "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    out = {"n_queries": len(queries), "n_docs": len(corpus), "bootstrap": {"resamples": B, "seed": SEED},
           "systems": {}}
    groups = {"all": lambda r: True}
    for t in sorted({q["qtype"] for q in queries}):
        groups[f"qtype={t}"] = (lambda t: lambda r: r["qtype"] == t)(t)
    for s in sorted({q["source"] for q in queries}):
        groups[f"source={s}"] = (lambda s: lambda r: r["source"] == s)(s)
    kinds = {q["query_id"]: set(q["kinds"]) for q in queries}
    for k in sorted({k for q in queries for k in q["kinds"]}):   # any query with at least one constraint of this kind
        groups[f"has={k}"] = (lambda k: lambda r: k in kinds[r["query_id"]])(k)
    for k, rows in per.items():
        rec = {"label": LABEL[k]}
        for g, fn in groups.items():
            sub = [r for r in rows if fn(r)]
            rec[g] = summarize(sub)
            if k != REF and REF in per:
                ref = [r for r in per[REF] if fn(r)]
                rec[g]["delta_vs_ref"] = {}
                for mname in METRICS:
                    pairs = [(a[mname], b[mname]) for a, b in zip(sub, ref) if mname in a and mname in b]
                    if pairs:
                        rec[g]["delta_vs_ref"][mname] = boot([a - b for a, b in pairs])
                d = np.array([a["ndcg10"] - b["ndcg10"] for a, b in zip(sub, ref)])
                rec[g]["wins_ties_losses_vs_ref_ndcg10"] = [int((d > 1e-12).sum()), int((np.abs(d) <= 1e-12).sum()),
                                                             int((d < -1e-12).sum())]
        out["systems"][k] = rec
    (ws / "runs" / "scores.json").write_text(json.dumps(out, indent=1))
    # tables
    L = [f"n = {len(queries)} queries over {len(corpus)} documents; 95% CIs: bootstrap over queries ({B} resamples, seed {SEED}).",
         "", "| system | nDCG@10 [95% CI] | R@10 | MRR@10 | target rejection [95% CI] | HN rejection | pair acc. | "
         "target vs all near misses | Δ nDCG@10 vs a=0.5 [95% CI] | Δ target rej. vs a=0.5 [95% CI] | W/T/L vs a=0.5 |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]

    def ci(x):
        return f"{x['mean']:.3f} [{x['ci'][0]:.3f}, {x['ci'][1]:.3f}]" if x else "-"

    def dci(x):
        return f"{x['mean']:+.3f} [{x['ci'][0]:+.3f}, {x['ci'][1]:+.3f}]" if x else "-"

    order = sorted(per, key=lambda k: -out["systems"][k]["all"]["ndcg10"]["mean"])
    for k in order:
        a = out["systems"][k]["all"]
        dv = a.get("delta_vs_ref", {})
        wtl = a.get("wins_ties_losses_vs_ref_ndcg10")
        L.append(f"| {LABEL[k]} | {ci(a['ndcg10'])} | {a['r10']['mean']:.3f} | {a['mrr10']['mean']:.3f} | "
                 f"{ci(a['tgt_reject'])} | {a['hn_reject']['mean']:.3f} | {a['pair_acc']['mean']:.3f} | "
                 f"{a['tgt_reject_all']['mean']:.3f} | {dci(dv.get('ndcg10')) if k != REF else '-'} | "
                 f"{dci(dv.get('tgt_reject')) if k != REF else '-'} | {'/'.join(map(str, wtl)) if wtl else '-'} |")
    L += ["", "nDCG@10 by group (n queries in brackets):", "",
          "| group | n | " + " | ".join(LABEL[k] for k in order) + " | " +
          " | ".join(f"Δ {k} vs a=0.5" for k in order if k != REF) + " |",
          "|---|---|" + "---|" * (len(order) + len(order) - 1)]
    for g in groups:
        if g == "all":
            continue
        n = out["systems"][order[0]][g]["ndcg10"]["n"]
        cells = [ci(out["systems"][k][g]["ndcg10"]) for k in order]
        ds = [dci(out["systems"][k][g].get("delta_vs_ref", {}).get("ndcg10")) for k in order if k != REF]
        L.append(f"| {g} | {n} | " + " | ".join(cells) + " | " + " | ".join(ds) + " |")
    (ws / "runs" / "tables.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
