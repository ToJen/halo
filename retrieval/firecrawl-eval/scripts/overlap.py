"""Overlap check between the new corpus + queries and the retrieval training/dev/test data (read only).

usage: python -I overlap.py <workspace>
Exact duplicates after normalisation (lowercase, eval.py tokenisation, whitespace-joined) and word n-gram containment:
documents 8-grams, queries 8-grams and 5-grams (queries are short). containment(x) = share of x's n-grams that occur
anywhere in the reference side. Reference side: research/retrieval/data/{train,dev,test}/{corpus,queries}.jsonl plus
train_pairs/train_triplets texts. Writes data/overlap_report.json.
"""
import json
import os
import re
import sys
from pathlib import Path

# shared copy: defaults to this repository's retrieval/data (the same frozen files); override with RR_DATA
RR = Path(os.environ.get("RR_DATA", Path(__file__).resolve().parents[2] / "data"))


def tok(t):
    return re.findall(r"[a-z0-9]+", t.lower().replace(",", ""))


def grams(ts, n):
    return {" ".join(ts[i:i + n]) for i in range(len(ts) - n + 1)}


def texts_of(obj):
    out = []
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("text", "query", "positive", "negative", "anchor", "pos", "neg", "document", "doc") or \
                    isinstance(v, (list, dict)):
                out += texts_of(v)
    elif isinstance(obj, list):
        for v in obj:
            out += texts_of(v)
    return out


def main():
    ws = Path(sys.argv[1]).resolve()
    ref_docs, ref_q = [], []
    for split in ("train", "dev", "test"):
        ref_docs += [json.loads(x)["text"] for x in open(RR / split / "corpus.jsonl")]
        ref_q += [json.loads(x)["text"] for x in open(RR / split / "queries.jsonl")]
    extra = []
    for fn in ("train_pairs.jsonl", "train_triplets.jsonl"):
        p = RR / "train" / fn
        if p.exists():
            for x in open(p):
                extra += texts_of(json.loads(x))
    ref_all = ref_docs + ref_q + extra
    exact = {" ".join(tok(t)) for t in ref_all}
    g8 = set().union(*(grams(tok(t), 8) for t in ref_all))
    g5 = set().union(*(grams(tok(t), 5) for t in ref_all))
    corpus = [json.loads(x) for x in open(ws / "data" / "corpus.jsonl")]
    queries = [json.loads(x) for x in open(ws / "data" / "queries.jsonl")]

    def check(items, ns):
        res = {"n": len(items), "exact_duplicates": 0}
        worst = []
        for n in ns:
            G = g8 if n == 8 else g5
            cont = []
            for i, t in enumerate(items):
                gs = grams(tok(t), n)
                c = (len(gs & G) / len(gs)) if gs else 0.0
                cont.append(c)
                if c > 0:
                    worst.append({"n": n, "i": i, "containment": round(c, 4), "shared": sorted(gs & G)[:5]})
            res[f"{n}gram"] = {"items_with_any_shared": sum(c > 0 for c in cont),
                               "items_containment_ge_0.5": sum(c >= 0.5 for c in cont),
                               "max_containment": round(max(cont), 4) if cont else 0.0,
                               "mean_containment": round(sum(cont) / max(1, len(cont)), 5)}
        res["exact_duplicates"] = sum(" ".join(tok(t)) in exact for t in items)
        res["examples"] = sorted(worst, key=lambda w: -w["containment"])[:10]
        return res

    rep = {"reference": {"docs": len(ref_docs), "queries": len(ref_q), "training_pair_texts": len(extra),
                         "distinct_8grams": len(g8), "distinct_5grams": len(g5)},
           "documents": check([d["text"] for d in corpus], [8]),
           "queries": check([q["text"] for q in queries], [8, 5])}
    (ws / "data" / "overlap_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "examples"} if isinstance(v, dict) else v
                      for k, v in rep.items()}, indent=1))


if __name__ == "__main__":
    main()
