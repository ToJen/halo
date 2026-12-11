"""Write BASELINES.md from results/{test,dev}/*.json (run after run_baselines.sh / the reranker)."""

import json
import subprocess
import sys
from pathlib import Path

RR = Path(__file__).resolve().parent.parent
R = RR / "results"


def load(split, name):
    p = R / split / f"{name}.json"
    return json.load(open(p)) if p.exists() else None


def main():
    subprocess.run([sys.executable, str(RR / "eval.py"), "--report", "test", "dev"], check=True,
                   stdout=subprocess.DEVNULL)
    tables = (R / "tables.md").read_text()
    names = [("bm25", "BM25 (rank_bm25)"), ("fts5", "SQLite FTS5 bm25"), ("minilm", "all-MiniLM-L6-v2"),
             ("qwen3emb", "Qwen3-Embedding-0.6B"), ("eg2", "EmbeddingGemma-2 (text only)"),
             ("hybrid-bm25+eg2", "Hybrid RRF (BM25 + EmbeddingGemma-2)"),
             ("rerank-hybrid-bm25+eg2", "Qwen3-Reranker-0.6B on hybrid top-50")]
    head = ["| model | test nDCG@10 | test HN rejection | test target rejection | test pairwise acc | dev nDCG@10 | "
            "dev HN rejection | dev target rejection |", "|---|---|---|---|---|---|---|---|"]
    for key, label in names:
        t, d = load("test", key), load("dev", key)
        if not t:
            continue
        o = t["metrics"]["overall"]
        od = d["metrics"]["overall"] if d else None
        f = lambda x: "-" if x is None else f"{x:.3f}"  # noqa: E731
        head.append(f"| {label} | **{f(o['ndcg10'])}** | **{f(o['hn_reject'])}** | {f(o['hn_reject_target'])} | "
                    f"{f(o['pair_acc'])} | {f(od['ndcg10']) if od else '-'} | {f(od['hn_reject']) if od else '-'} | "
                    f"{f(od['hn_reject_target']) if od else '-'} |")
    eg = load("test", "eg2")["metrics"]["overall"]
    go = eg["ndcg10"] < 0.85 or eg["hn_reject"] < 0.90
    rr = load("test", "rerank-hybrid-bm25+eg2")
    rr_note = ("" if rr else
               "\nThe optional Qwen3-Reranker-0.6B run (hybrid top-50) was started on test and stopped after ~9 "
               "minutes: on this 16 GB M1 Pro it needed 6-8 s per query even when warm (about an hour for 581 "
               "queries), and the shared Mac was swapping (12.3 of 13.3 GB swap in use by other work), so the run "
               "was thrashing rather than progressing. `eval.py --model rerank --base hybrid-bm25+eg2` is ready "
               "for a machine with more memory or a GPU.\n")
    text = f"""# RR baselines (untuned)

Frozen splits from `data/FREEZE.json` (test: 581 queries over 3,352 docs; dev: 305 queries over 1,359 docs).
Scored with `eval.py` on a MacBook Pro (Apple M1 Pro, 16 GB, macOS 27.2), PyTorch 2.15.0 on MPS, float32,
sentence-transformers 6.3.0, transformers 5.27.1, rank_bm25 0.2.2, SQLite 3.54.1. Brute-force cosine search; one
model per process. The Mac was shared with other work (an iOS simulator, a browser, other Python jobs) and was
swapping while these ran, so the timing and memory columns are indicative only; the dense indexing times in
particular are inflated.

Models and prompts (revisions pinned in `eval.py`):
- `sentence-transformers/all-MiniLM-L6-v2` @ `1110a243`, no prompts, 384d.
- `Qwen/Qwen3-Embedding-0.6B` @ `97b0c614`, its documented query prompt (`prompt_name="query"`:
  `Instruct: Given a web search query, retrieve relevant passages that answer the query\\nQuery:`), documents
  without a prompt, 1024d.
- `google/embeddinggemma-2` @ `f9972ac2`, text only (`config_kwargs={{"vision_config": None, "audio_config": None}}`,
  271M parameters loaded; the 1.53 GB on disk is the full multimodal checkpoint), `prompt_name="SearchQuery"`
  (`task: search result | query: `) for queries and `prompt_name="Document"` (`title: none | text: `) for documents,
  float32 (the card forbids float16), 768d.
- BM25: rank_bm25 `BM25Okapi` on lowercase alphanumeric tokens. FTS5: SQLite `unicode61`, OR of the query tokens,
  `bm25()`.
- Hybrid: reciprocal-rank fusion (k=60) of BM25 and the best dense model on the split (EmbeddingGemma-2 on both).
- Reranker (optional): `Qwen/Qwen3-Reranker-0.6B` @ `e61197ed`, the card's yes/no formulation and default
  instruction, re-scoring the hybrid top-50; documents below 50 keep the hybrid order.

Metrics: Recall@5/10, nDCG@10, MRR@10 over the whole-corpus qrels; **HN rejection** = share of queries whose
best-ranked positive is above all of the query's designated hard negatives (as specified); **target rejection** =
the same test for the group's target record against its own near-duplicates (each differs from it in exactly one
constraint, or is the sibling subtype); pairwise accuracy = share of (positive, hard negative) pairs ordered
correctly. Most queries have several positives (median 17 on test), so HN rejection is lenient (any positive can
win) and Recall@k is capped by k / n_relevant; target rejection is the sharp near-duplicate test.

## Headline

{chr(10).join(head)}
{rr_note}
## Go / no-go for training EmbeddingGemma-2

Threshold: train if untuned EmbeddingGemma-2 has test nDCG@10 < 0.85 OR hard-negative rejection < 0.90.
Untuned EmbeddingGemma-2 on test: nDCG@10 **{eg['ndcg10']:.3f}**, HN rejection **{eg['hn_reject']:.3f}**
(target rejection {eg['hn_reject_target']:.3f}, pairwise {eg['pair_acc']:.3f}). nDCG@10 is far below 0.85, so the
answer is **{'GO' if go else 'NO-GO'}**: there is headroom. HN rejection alone would not trigger training (it passes
0.90 because a query's many positives make it easy), but the near-duplicate test shows the gap: the target beats
all of its designated near-duplicates (one-constraint-off copies and the sibling-subtype copy) in only {eg['hn_reject_target'] * 100:.0f}% of test queries, and worst on
contradiction-sensitive and multi-constraint queries (see the per-type table). Semantic-only queries are nearly
solved (nDCG@10 about 0.93); the headroom is in constraints.

## Full tables

{tables}
## Notes

- EmbeddingGemma-2 is the best untuned single retriever on nDCG@10, MRR@10, recall, target rejection and pairwise
  accuracy on both splits (the BM25 hybrid edges it on test HN rejection, 0.933 vs 0.928); Qwen3-Embedding-0.6B is
  second with about twice the parameters. The lexical baselines are weakest because the queries were filtered to avoid
  copying document wording (mean overlap with the target 0.40).
- RRF with BM25 lowers EmbeddingGemma-2's nDCG@10 (test 0.644 to 0.600): BM25 adds noise here, not missing
  matches.
- Matryoshka: EmbeddingGemma-2 keeps nDCG@10 within 0.005 at 512d and loses about 0.025 at 256d and 0.09 at 128d
  on test; Qwen3-Embedding degrades similarly.
- Efficiency columns: index s/1k docs = document encoding time; query p50 = one query encoded and searched
  against the corpus (100 queries, batch 1); peak RSS of the process; disk = the downloaded Hugging Face snapshot
  (all files, e.g. MiniLM's repo also holds ONNX/OpenVINO exports; EmbeddingGemma-2's holds the vision and audio
  encoders that the text-only load skips).
- `eval.py --model st:/path --query-prompt ... --doc-prompt ... --name ...` scores a trained checkpoint with the
  same metrics; compare on dev while tuning and on test once.
"""
    (RR / "BASELINES.md").write_text(text)
    print("wrote BASELINES.md")


if __name__ == "__main__":
    main()
