"""Assemble the frozen splits: accepted docs and queries -> corpus, queries, qrels (by code), leakage check,
training triplets/pairs, FREEZE.json.

  python gen/finalize.py            # writes data/{train,dev,test}/ and data/LEAKAGE.json (no freeze)
  python gen/finalize.py --freeze   # also writes data/FREEZE.json and makes dev/ and test/ read-only
"""

import argparse
import collections
import datetime as dt
import hashlib
import json
import os
import random
import re
import stat
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as B  # noqa: E402
import schema as S  # noqa: E402

RR = B.RR
DATA = RR / "data"
ORDER = ["test", "dev", "train"]  # earlier splits win: leaks are removed from the later split


def norm(t):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", t.lower())).strip()


def minhash_sigs(texts, num_perm=128, k=5):
    from datasketch import MinHash

    sigs = []
    for t in texts:
        w = norm(t).split()
        sh = {" ".join(w[i:i + k]) for i in range(max(1, len(w) - k + 1))}
        m = MinHash(num_perm=num_perm, seed=1)
        for s in sh:
            m.update(s.encode())
        sigs.append(m)
    return sigs


def embed(texts):
    from sentence_transformers import SentenceTransformer

    m = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", revision="1110a243fdf4706b3f48f1d95db1a4f5529b4d41")
    return m.encode(texts, batch_size=64, normalize_embeddings=True, show_progress_bar=False, convert_to_numpy=True)


def relevant(rec, need):
    return rec["domain"] == need["domain"] and rec["subtype"] == need["subtype"] and \
        all(S.holds(c, rec["attrs"]) for c in need["constraints"])


def load_accepted():
    ok = {"ok", "pending_verify"} if os.environ.get("RR_PROVISIONAL") else {"ok"}  # provisional: pipeline smoke test only
    out = {}
    for split in ORDER:
        recs = {r["rid"]: r for r in B.jload(B.WORK / split / "records.jsonl")}
        docs = {d["rid"]: d for d in B.jload(B.WORK / split / "docs.jsonl") if d["status"] in ok}
        needs = {n["qid"]: n for n in B.jload(B.WORK / split / "needs.jsonl")}
        qs = {q["qid"]: q for q in B.jload(B.WORK / split / "queries.jsonl") if q["status"] in ok}
        out[split] = {"recs": recs, "docs": docs, "needs": needs, "qs": qs}
    return out


def leakage(acc):
    """Cross-split exact and near-duplicate checks. Returns report and the ids to drop from later splits."""
    rep, drop_docs, drop_qs = {}, collections.defaultdict(set), collections.defaultdict(set)
    texts = {s: [(rid, d["text"]) for rid, d in acc[s]["docs"].items()] for s in ORDER}
    qtexts = {s: [(qid, q["text"]) for qid, q in acc[s]["qs"].items()] for s in ORDER}
    emb = {s: embed([t for _, t in texts[s]]) for s in ORDER}
    qemb = {s: embed([t for _, t in qtexts[s]]) for s in ORDER}
    sigs = {s: minhash_sigs([t for _, t in texts[s]]) for s in ORDER}
    from datasketch import MinHashLSH

    for i, a in enumerate(ORDER):
        for b in ORDER[i + 1:]:
            key = f"{a}-vs-{b}"
            # exact (normalized) duplicates
            ha = {hashlib.sha1(norm(t).encode()).hexdigest() for _, t in texts[a]}
            ex = [rid for rid, t in texts[b] if hashlib.sha1(norm(t).encode()).hexdigest() in ha]
            hqa = {norm(t) for _, t in qtexts[a]}
            exq = [qid for qid, t in qtexts[b] if norm(t) in hqa]
            # MinHash Jaccard (word 5-gram shingles) >= 0.8
            lsh = MinHashLSH(threshold=0.8, num_perm=128)
            for (rid, _), m in zip(texts[a], sigs[a]):
                lsh.insert(rid, m)
            mh = [rid for (rid, _), m in zip(texts[b], sigs[b]) if lsh.query(m)]
            # embedding cosine > 0.95 (all-MiniLM-L6-v2)
            sim = emb[b] @ emb[a].T
            mx = sim.max(axis=1)
            em = [texts[b][j][0] for j in np.where(mx > 0.95)[0]]
            qsim = qemb[b] @ qemb[a].T
            qmx = qsim.max(axis=1)
            qem = [qtexts[b][j][0] for j in np.where(qmx > 0.95)[0]]
            # same need (subtype + identical constraint set) across splits
            needs_a = {(n["domain"], n["subtype"], json.dumps(n["constraints"], sort_keys=True))
                       for n in acc[a]["needs"].values()}
            sameneed = [qid for qid in acc[b]["qs"] if
                        (acc[b]["needs"][qid]["domain"], acc[b]["needs"][qid]["subtype"],
                         json.dumps(acc[b]["needs"][qid]["constraints"], sort_keys=True)) in needs_a]
            rep[key] = {"docs_compared": [len(texts[a]), len(texts[b])],
                        "doc_exact_dupes": len(ex), "doc_minhash_jaccard_ge_0.8": len(mh),
                        "doc_cosine_gt_0.95": len(em), "doc_max_cosine_p99": float(np.percentile(mx, 99)),
                        "doc_max_cosine_max": float(mx.max()),
                        "query_exact_dupes": len(exq), "query_cosine_gt_0.95": len(qem),
                        "query_same_need": len(sameneed)}
            drop_docs[b] |= set(ex) | set(mh) | set(em)
            drop_qs[b] |= set(exq) | set(qem) | set(sameneed)
    return rep, drop_docs, drop_qs


def write_jsonl(path, rows):
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def finalize(freeze=False):
    acc = load_accepted()
    rep, drop_docs, drop_qs = leakage(acc)
    summary = {"leakage": rep, "dropped_for_leakage": {s: {"docs": len(drop_docs[s]), "queries": len(drop_qs[s])}
                                                      for s in ORDER}}
    for split in ORDER:
        A = acc[split]
        d_out = DATA / split
        d_out.mkdir(parents=True, exist_ok=True)
        corpus_ids = sorted(r for r in A["docs"] if r not in drop_docs[split])
        recs = A["recs"]
        by_sub = collections.defaultdict(list)
        for rid in corpus_ids:
            by_sub[(recs[rid]["domain"], recs[rid]["subtype"])].append(rid)
        queries, qrels, dropped_norel, dropped_overlap = [], [], 0, 0
        kept_q = {qid for qid in A["qs"] if qid not in drop_qs[split]}
        for qid in sorted(kept_q):  # overlap rule against the FINAL target text (targets may have been rewritten)
            t = A["needs"][qid]["target"]
            if t in A["docs"] and B.overlap(A["qs"][qid]["text"], A["docs"][t]["text"])[0] > 0.6:
                kept_q.discard(qid)
                dropped_overlap += 1
        for qid in sorted(kept_q):
            n = A["needs"][qid]
            rel = [rid for rid in by_sub[(n["domain"], n["subtype"])] if relevant(recs[rid], n)]
            if not rel:
                dropped_norel += 1
                continue
            hn = [h for h in n["hard_negatives"] if h in set(corpus_ids) and h not in rel]
            contra_docs = [d for d in rel + hn if recs[d]["correction"] and
                           recs[d]["correction"]["attr"] in {c["attr"] for c in n["constraints"]}]
            para = n.get("paraphrase_of")
            queries.append({"query_id": qid, "text": A["qs"][qid]["text"], "qtype": n["qtype"],
                            "group_id": n["gid"], "domain": n["domain"], "subtype": n["subtype"],
                            "constraints": n["constraints"],
                            "constraint_text": [S.describe(c) for c in n["constraints"]],
                            "paraphrase_of": para if para in kept_q else None,
                            "target": n["target"] if n["target"] in rel else None,
                            "hard_negatives": hn, "n_relevant": len(rel),
                            "corrected_docs_involved": len(contra_docs)})
            qrels += [(qid, d) for d in rel]
        corpus = [{"doc_id": rid, "text": A["docs"][rid]["text"], "domain": recs[rid]["domain"]} for rid in corpus_ids]
        records = [{"doc_id": rid, "domain": recs[rid]["domain"], "subtype": recs[rid]["subtype"],
                    "subtype_label": S.DOMAINS[recs[rid]["domain"]][recs[rid]["subtype"]][0],
                    "attrs": recs[rid]["attrs"], "correction": recs[rid]["correction"],
                    "group_id": recs[rid]["group"], "role": recs[rid]["role"], "style": recs[rid]["style"]}
                   for rid in corpus_ids]
        write_jsonl(d_out / "corpus.jsonl", corpus)
        write_jsonl(d_out / "records.jsonl", records)
        write_jsonl(d_out / "queries.jsonl", queries)
        with open(d_out / "qrels.tsv", "w") as f:
            f.write("query-id\tcorpus-id\tscore\n")
            for q, d in qrels:
                f.write(f"{q}\t{d}\t1\n")
        st = {"docs": len(corpus), "queries": len(queries), "qrels": len(qrels),
              "queries_dropped_no_relevant": dropped_norel, "queries_dropped_overlap_recheck": dropped_overlap,
              "query_overlap_with_target_mean": float(np.mean([B.overlap(q["text"], A["docs"][q["target"]]["text"])[0]
                                                               for q in queries if q["target"]])),
              "qtype": dict(collections.Counter(q["qtype"] for q in queries)),
              "domain_docs": dict(collections.Counter(d["domain"] for d in corpus)),
              "corrected_docs": sum(1 for r in records if r["correction"]),
              "queries_multi_positive": sum(1 for q in queries if q["n_relevant"] > 1),
              "mean_relevant": float(np.mean([q["n_relevant"] for q in queries])),
              "median_relevant": float(np.median([q["n_relevant"] for q in queries])),
              "queries_with_hard_negatives": sum(1 for q in queries if q["hard_negatives"]),
              "groups": len({q["group_id"] for q in queries})}
        if split == "train":
            st.update(training_files(d_out, queries, qrels, corpus))
        summary[split] = st
        print(split, json.dumps(st))
    json.dump(summary, open(DATA / "SUMMARY.json", "w"), indent=1)
    if freeze:
        do_freeze()
    return summary


def training_files(d_out, queries, qrels, corpus):
    rng = random.Random(B.SEED)
    text = {d["doc_id"]: d["text"] for d in corpus}
    rel = collections.defaultdict(list)
    for q, d in qrels:
        rel[q].append(d)
    trip, pairs, meta = [], [], []
    for q in queries:
        pos = q["target"] or rng.choice(sorted(rel[q["query_id"]]))
        pairs.append({"anchor": q["text"], "positive": text[pos]})
        for h in q["hard_negatives"][:3]:
            trip.append(({"anchor": q["text"], "positive": text[pos], "negative": text[h]},
                         {"query_id": q["query_id"], "group_id": q["group_id"], "qtype": q["qtype"],
                          "positive_id": pos, "negative_id": h, "n_positives": q["n_relevant"]}))
    rng.shuffle(trip)
    write_jsonl(d_out / "train_triplets.jsonl", [t for t, _ in trip])
    write_jsonl(d_out / "train_triplets.meta.jsonl", [m for _, m in trip])
    write_jsonl(d_out / "train_pairs.jsonl", pairs)
    # in-batch false-negative exposure: how often another row's positive is relevant to this row's query
    relset = {q: set(v) for q, v in rel.items()}
    metas = [m for _, m in trip]
    hits = 0
    samp = [rng.sample(range(len(metas)), 2) for _ in range(20000)]
    for i, j in samp:
        if metas[j]["positive_id"] in relset[metas[i]["query_id"]] and metas[i]["group_id"] != metas[j]["group_id"]:
            hits += 1
    same_group = sum(1 for i, j in samp if metas[i]["group_id"] == metas[j]["group_id"])
    return {"triplet_rows": len(trip), "pair_rows": len(pairs),
            "p_other_row_positive_is_relevant_cross_group": hits / len(samp),
            "p_two_rows_same_group": same_group / len(samp)}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def do_freeze():
    files = {}
    for split in ORDER:
        for p in sorted((DATA / split).glob("*")):
            files[f"{split}/{p.name}"] = sha256(p)
    for p in ("LEAKAGE.json", "SUMMARY.json"):
        if (DATA / p).exists():
            files[p] = sha256(DATA / p)
    fr = {"frozen_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
          "statement": "Frozen before any training. dev/ and test/ are read-only and never edited after this point; "
                       "a change makes a new version. Labels are computed by code from the records.",
          "sources": {f"gen/{n}": sha256(RR / "gen" / n) for n in ("schema.py", "build.py", "finalize.py",
                                                                   "modal_gen.py")},
          "files": files}
    json.dump(fr, open(DATA / "FREEZE.json", "w"), indent=1)
    for split in ("dev", "test"):
        for p in (DATA / split).glob("*"):
            os.chmod(p, os.stat(p).st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
        d = DATA / split
        os.chmod(d, os.stat(d).st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    p = DATA / "FREEZE.json"
    os.chmod(p, os.stat(p).st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    print("frozen", len(files), "files")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--freeze", action="store_true")
    a = ap.parse_args()
    finalize(a.freeze)
