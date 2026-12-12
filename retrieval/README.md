# RR: constraint-aware retrieval with EmbeddingGemma-2, post-trained with Halo

An entry for track ft-gemma. We post-trained `google/embeddinggemma-2` with Halo 1.3.0's embedding trainer (LoRA,
MNRL with hard negatives, Matryoshka) to retrieve short listings that satisfy hard constraints: prices, dates,
weekdays, times, specs, levels, yes/no features and corrected values ("moved to Sunday", "price now CA$40"). The plain
fine-tune lost more than our pre-set tolerance on two public retrieval benchmarks, so the submitted model is a
pre-registered weight interpolation of the fine-tune with its base (alpha 0.5). Halo itself is unchanged; everything
is in this folder.

## Task and data

The question: given a request such as "a beginner pottery class on a Saturday morning under CA$40", rank the listings
that meet every constraint above near-duplicates that miss one. Untuned embedders rank such near-duplicates almost
as high as the target: untuned EmbeddingGemma-2 puts the target above all of its one-constraint-off copies in only 57%
of test queries.

`data/` holds the frozen benchmark (sha256 of every file in `data/FREEZE.json`, frozen before any training):

| split | queries | documents | qrels | scenario groups |
|---|---|---|---|---|
| train | 2,227 (4,800 training triplets) | 6,170 | 58,129 | 823 |
| dev | 305 | 1,359 | 2,784 | 108 |
| test | 581 | 3,352 | 11,120 | 178 |

- Six neutral domains (community events and classes, jobs, rentals, laptops and phones, recipes, grants), all set in an
  invented city with invented names. 101 item subtypes.
- **Records first, words second.** Every document starts as a structured record made by seeded code
  (`gen/schema.py`). Labels come only from code: a document is relevant iff its subtype matches and every hard
  constraint holds on its effective (corrected) values. qrels cover the whole split corpus.
- **Hard negatives.** Each target gets up to 4 copies that differ in exactly one constrained slot (price above the
  limit, wrong weekday, missing feature, a correction that moves the value out of range) plus a sibling-subtype copy.
  About 15% of documents carry a correction.
- **Query types:** semantic only, numeric, temporal, categorical/feature, contradiction-sensitive (a constraint on the
  corrected value) and multi-constraint, in five styles; paraphrases stay in their group.
- **Wording by open models, checked by code and a third model.** Documents were written by `google/gemma-4-26B-A4B-it`
  from a fact sheet, queries by `Qwen/Qwen3-30B-A3B-Instruct-2507` from the need alone (never the document), and both
  were verified by `openai/gpt-oss-20b` (all Apache-2.0, vLLM 0.35.0 on Modal H100s). Code checks that every fact
  appears in the document, that a query adds no filter and copies at most 60% of its target's content words; 0.2% of
  documents and 18% of query needs were dropped.
- **Splits by scenario group** with split-disjoint name pools and a cross-split leakage filter (exact, MinHash and
  embedding near-duplicates, identical needs; earlier splits win; nothing was removed from test).

`gen/` is the generator (`schema.py` records and labels, `build.py` prompts and checks, `modal_gen.py` the Modal/vLLM
runner, `finalize.py` leakage check, qrels and training files). It needs Modal and the three models through vLLM;
the raw generations are not in this repository. `data/SUMMARY.json` has sizes, type mix and the leakage report.
`eval.py` is the scorer used for every number below (nDCG@10, Recall@k, MRR@10 over whole-corpus binary qrels;
hard-negative rejection = best positive above all designated hard negatives; target rejection = the group's target
above all of its own near-duplicates, the sharp test).

## Method

1. **Halo run** (`recipes/embeddinggemma2-retrieval-lora.yaml`): LoRA r 16 / alpha 32 on the text tower's attention
   and MLP projections (5.05M trainable parameters), MNRL with one hard negative per triplet and in-batch negatives,
   Matryoshka 768/512/256/128, batch 32, lr 1e-4 cosine, 3 epochs, seed 42, the model's own query and document
   prompts, one GPU (a Modal H100 request, served by an H200), 169 s of training. Two settings are needed for this
   model in Halo 1.3.0: leave `attn_implementation` unset (the audio tower is eager-only), and clean the export's tokenizer
   (`scripts/clean_export.py`: Halo bakes the training `max_length` into `tokenizer.json`). The vision and audio
   towers are untouched.
2. **Selection on dev**: epoch 1 had the best dev nDCG@10 (0.859, against 0.852 and 0.847 for epochs 2 and 3).
3. **The plain fine-tune failed our public check.** On test it gained a lot (0.644 to 0.825), but it lost 0.030
   nDCG@10 on SciFact and 0.019 on NFCorpus (public BEIR tasks), more than the 0.01 we had set as the limit before
   training. We report this run and did not tune it further.
4. **Weight interpolation** (WiSE-FT, `scripts/interpolate.py`), registered before any interpolated model was scored:
   model = base + alpha (fine-tuned - base) on the text tower, alpha in {0.25, 0.5, 0.75}, choosing the alpha with the
   best dev nDCG@10 whose drops on public dev/train splits (SciFact train, NFCorpus dev) stay within 0.01. alpha 0.75
   dropped NFCorpus-dev by 0.01004, so **alpha 0.5** was selected; it was then scored once on test and on the public
   test splits.

## Results (test, 581 queries over 3,352 documents)

| model | nDCG@10 | R@10 | MRR@10 | HN rejection | target rejection | SciFact | NFCorpus |
|---|---|---|---|---|---|---|---|
| BM25 | 0.434 | 0.260 | 0.570 | 0.907 | 0.491 | | |
| all-MiniLM-L6-v2 | 0.494 | 0.283 | 0.636 | 0.907 | 0.467 | | |
| Qwen3-Embedding-0.6B | 0.535 | 0.312 | 0.670 | 0.923 | 0.512 | | |
| hybrid RRF (BM25 + EmbeddingGemma-2) | 0.600 | 0.368 | 0.735 | 0.933 | 0.543 | | |
| EmbeddingGemma-2, untuned | 0.644 | 0.394 | 0.762 | 0.928 | 0.566 | 0.8645 | 0.3587 |
| plain Halo fine-tune (epoch 1; failed the public check) | 0.825 | 0.517 | 0.911 | 0.969 | 0.852 | 0.8344 | 0.3393 |
| **submitted: interpolation alpha 0.5** | **0.763** | 0.481 | 0.854 | 0.943 | 0.736 | 0.8587 | 0.3522 |

- Submitted minus untuned nDCG@10: **+0.119**, paired bootstrap 95% CI **[+0.103, +0.135]** (10,000 resamples over
  the 581 queries); 62.8% of queries improved, 18.8% got worse. Every query type improves with a CI above zero:
  semantic +0.051, numeric +0.092, temporal +0.184, categorical +0.120, contradiction +0.147, multi-constraint +0.127.
- Public check (test splits, same code for both models, no document length cap): SciFact -0.0057 (CI -0.014..+0.003),
  NFCorpus -0.0065 (CI -0.015..+0.002). Both point estimates are within the 0.01 tolerance, which is what the
  pre-registered rule tested; the CIs reach past -0.01, so this is not a statistical non-inferiority result.
- Matryoshka (nDCG@10 / target rejection): 768 0.763 / 0.736, 512 0.759 / 0.741, 256 0.746 / 0.740, 128 0.713 / 0.722;
  untuned 0.644 / 0.566 at 768 and 0.554 / 0.566 at 128.
- The rows above were scored with `eval.py` on a Mac (MPS, float32); the public tasks on a Modal GPU with
  `scripts/public_eval.py`. `results/research/` has the JSON of every run (local model paths replaced by labels).

### eval_command and run.command rehearsals

- `scripts/judge_eval.py` (the eval_command) on an H100 in the public Halo 1.3.0 image gives the same numbers as
  `eval.py` above: base 0.6445, submitted 0.7631, +0.1186 (CI +0.1026..+0.1350), identical at seeds 0, 1 and 2
  (`results/judge-eval/`). `scripts/interpolate.py` rebuilds the submitted weights byte for byte from the epoch-1
  export (sha256 `779966117eae...`).
- `scripts/reproduce.sh` (the run.command) was rehearsed twice from a clean `git archive` of this branch on Modal, with
  an empty Hugging Face cache and nothing installed:

| GPU | whole command | training (train_runtime) | retrained weights | test nDCG@10 base -> result | difference (95% CI) |
|---|---|---|---|---|---|
| H100 (pinned) | 4.6 min | 167 s | not bit-identical | 0.6445 -> 0.7635 | +0.1190 (+0.1028..+0.1355) |
| H200 (what a plain H100 request got, as for the submitted run) | 4.9 min | 176 s | byte-identical to the submitted model | 0.6445 -> 0.7631 | +0.1186 (+0.1026..+0.1350) |

  Training reproduced bit for bit on the same GPU type, not across types. Outputs: `results/reproduce/` (H100) and
  `results/reproduce-h200/`.

### Later exploratory evaluation (512-token document cap; not used for any decision)

After the submission was packaged, the same weights (sha256 `779966117eae...`) were re-scored in a broader comparison
with off-the-shelf embedders on a MacBook (M1 Pro, MPS, float32, sentence-transformers 6.3.0), with a uniform
512-token document cap for every model (the check above had none), each model's own prompts and paired bootstrap
CIs (10,000 resamples). Its code and per-query scores are not part of this branch.

| set (queries) | original EmbeddingGemma-2 | submitted (alpha 0.5) | submitted minus original [95% CI] | off-the-shelf models above the submitted one (difference [95% CI]) |
|---|---|---|---|---|
| RR test (581; exploratory, the split was already scored) | 0.6445 | 0.7631 | +0.1186 [+0.1026, +0.1350] | none; best off-the-shelf system 0.7134 (Qwen3-Reranker-0.6B on the original's top 20) |
| SciFact (300) | 0.8627 | 0.8587 | -0.0041 [-0.0135, +0.0053] | none |
| NFCorpus (323) | 0.3609 | 0.3495 | **-0.0114 [-0.0201, -0.0032]** | BAAI/bge-base-en-v1.5 0.3744 (+0.0249 [+0.0086, +0.0417]); granite-embedding-small-english-r2 0.3713 (+0.0219 [+0.0037, +0.0402]); 0.7 dense + 0.3 BM25 hybrids of bge-base or the original, 0.3757 and 0.3753 |
| ArguAna (1,406; not in the check above) | 0.6426 | 0.6301 | **-0.0125 [-0.0198, -0.0054]** | Qwen/Qwen3-Embedding-0.6B 0.6767 (+0.0467 [+0.0323, +0.0611]); its 0.7 dense + 0.3 BM25 hybrid 0.6555 |

The interpolated checkpoint satisfied our original regression tolerance on SciFact and NFCorpus under the predefined
evaluation configuration. This later exploratory evaluation, under a uniform 512-token limit, found small additional
regressions relative to the original checkpoint: -0.0114 nDCG@10 on NFCorpus and -0.0125 on ArguAna, both with CIs
excluding 0 (SciFact -0.0041, CI including 0). The submitted model is still clearly the best retriever measured on
our in-domain test, but off-the-shelf models beat it on NFCorpus and ArguAna. These findings indicate that the
specialization trade-off is sensitive to evaluation conditions. The submitted checkpoint and the original acceptance
decision are unchanged, and no model selection was performed using these additional results. SciFact reproduces the
check above exactly for the submitted model (0.8587); NFCorpus is 0.3495 here against 0.3522 without the cap.

### Independent real-web check (built with Firecrawl)

**Mac-only, evaluation only.** After the submitted model was fixed, we built a small real-web test of whether the
gain carries over to pages written by people (everything in `firecrawl-eval/`). With the Firecrawl API we collected
600 English Wikipedia articles (Android phones released 2016-2023, US ski areas in 20 states), each pinned to its
revision; 541 with a usable infobox became documents (infobox rows plus the lead, at most 500 tokens, so no model
truncates them). Code extracted the fields (release date and weekday, RAM, battery, screen, weight, microSD, water
rating; elevation, vertical drop, lifts, runs, acres, terrain level, night skiing, snowmaking) and labelled relevance
over the whole corpus; pages missing exactly one constraint are the hard negatives, and pages whose relevance the
text cannot decide are left out of that query's ranking. A seeded generator wrote 80 constraint queries from fixed
templates. Field extraction was hand-checked on random samples (the last fresh check: no wrong value in 28 pages).
Protocol, collection code, snapshot manifest, labels and metric script were frozen (sha256,
`firecrawl-eval/FREEZE.json`) at 21:41:36 UTC on 2026-12-12, before any model was scored; scoring ran 14:42-14:45
MST on a MacBook (MPS, float32, the same encoder settings as the exploratory evaluation above). Overlap with our
train/dev/test data: no duplicates, only generic template phrases. No model, weight or threshold was chosen from
these results.

| system (80 queries, 541 pages) | nDCG@10 [95% CI] | minus submitted [95% CI] | target rejection |
|---|---|---|---|
| **submitted (interpolated, alpha 0.5)** | **0.648** [0.585, 0.708] | - | 0.625 |
| original EmbeddingGemma-2 | 0.633 [0.570, 0.695] | -0.014 [-0.044, +0.017] | 0.562 |
| plain fine-tune (epoch 1) | 0.593 [0.531, 0.653] | **-0.054 [-0.089, -0.021]** | 0.625 |
| BM25 | 0.458 [0.390, 0.526] | **-0.190 [-0.256, -0.124]** | 0.512 |

CIs: bootstrap over queries, 2,000 resamples, differences paired. By the reading rule fixed before scoring, the
submitted model **ties** its base (per query: better on 31, worse on 32, equal on 17) and beats the plain fine-tune
and BM25. The large in-domain gain (+0.119 nDCG@10 on our synthetic test) does not show up at a size 80 queries can
detect on real pages; the interpolation avoided the plain fine-tune's loss there, which is consistent with the
decision to submit the interpolation. Limits: 80 queries (a true difference of about 0.02-0.03 could go undetected),
spec-sheet pages rather than listings, template queries, Android phones and US ski areas only, no prices or corrected
values, and Wikipedia is likely in the base model's pre-training data. Data (CC BY-SA 4.0, attribution in
`firecrawl-eval/data/LICENSE.md`, a permalink per document in `firecrawl-eval/data/sources.jsonl`), code, protocol,
failures and Firecrawl usage (632 credits) are in `firecrawl-eval/`; its `README.md` lists which copied files had
local paths replaced.

## Reproduce

```bash
bash retrieval/scripts/reproduce.sh                       # run.command: train, clean, interpolate, score
python retrieval/scripts/judge_eval.py --model lifeoftomi/embeddinggemma-2-realizationbench-retrieval   # eval_command
```

`reproduce.sh` runs from a clean checkout in the public Halo 1.3.0 image on one GPU, installs nothing, needs no token
and writes under `$OUT` (default `/tmp/rr-reproduce`): it checks the data against `FREEZE.json`, trains the recipe
with `python scripts/training/embedding.py`, cleans the epoch-1 checkpoint, interpolates it with the base at alpha
0.5 and scores base and result with `judge_eval.py`. On the GPU type of the submitted run (H200) a retrain gives the
submitted weights byte for byte; on an H100 it gives slightly different weights (0.7635 instead of 0.7631).
`judge_eval.py` is deterministic: no sampling, no dropout, ties broken by corpus order, so its `--seed` changes
nothing and three seeds give the same number.
`scripts/modal_reproduce.py` is the Modal app that rehearsed `reproduce.sh`.

Use the model with sentence-transformers (>= 6.1.0, transformers >= 5.24.1), in float32 or bfloat16 (not float16):

```python
from sentence_transformers import SentenceTransformer
m = SentenceTransformer("lifeoftomi/embeddinggemma-2-realizationbench-retrieval")   # truncate_dim=256 for Matryoshka
q = m.encode(["2-bedroom rental that allows pets, under CA$2,400 a month"], prompt_name="query")
d = m.encode(["Bright two-bedroom flat ... CA$2,350 per month, cats and dogs welcome."], prompt_name="document")
print(m.similarity(q, d))
```

## Limits

- Synthetic listings written from fact sheets: cleaner and more uniform than real text; one invented city, one
  currency, dates in 2027, English only. No real-world corpus was used in training or in the pre-registered
  evaluation; the later real-web check (Wikipedia spec pages, 80 template queries) found a tie with the base.
- Query wording is an LLM's; three filters guard that it states exactly the planned constraints, but only a small
  spot check was done by hand.
- Many queries have many positives (median 17 on test), so Recall@k is capped and hard-negative rejection is lenient;
  read nDCG@10 and target rejection.
- The interpolation gives up about a third of the plain fine-tune's in-domain gain (0.825 to 0.763) to meet our 0.01
  tolerance on the public check, which covers two scientific/medical sets only. A later exploratory evaluation with a
  512-token document cap found larger drops against the base (NFCorpus -0.011, ArguAna -0.013, CIs excluding 0) and
  off-the-shelf models ahead on those two sets; general-purpose retrieval is not shown to be preserved.
- The model is the full 744M multimodal checkpoint (vision and audio towers unchanged); only text was trained and
  evaluated.

## Licences

- Code and data in this folder: Apache-2.0, except `firecrawl-eval/data/`, which is CC BY-SA 4.0 (excerpts of English
  Wikipedia; attribution in `firecrawl-eval/data/LICENSE.md`). The documents and queries of the RR benchmark were
  generated with Apache-2.0 models.
- Base model `google/embeddinggemma-2` @ `f9972ac2`: Apache-2.0. Halo 1.3.0: Halo License (Apache-2.0 with White
  Circle's supplemental terms).
- Data generators: `google/gemma-4-26B-A4B-it` @ `4d7ae498`, `Qwen/Qwen3-30B-A3B-Instruct-2507` @ `0d7cf239`,
  `openai/gpt-oss-20b` @ `6cee5e81`, all Apache-2.0; vLLM 0.35.0 (Apache-2.0).
- Baselines: `sentence-transformers/all-MiniLM-L6-v2` @ `1110a243` and `Qwen/Qwen3-Embedding-0.6B` @ `97b0c614`
  (Apache-2.0); rank_bm25 0.2.2 (Apache-2.0).
- Later exploratory comparison only: `BAAI/bge-base-en-v1.5` @ `a5beb1e3` (MIT),
  `ibm-granite/granite-embedding-small-english-r2` @ `2ab6fa8e` (Apache-2.0), `Qwen/Qwen3-Reranker-0.6B` @ `e61197ed`
  (Apache-2.0).
- Evaluation only, not redistributed: `mteb/scifact` @ `cf10ab68` (claims CC BY 4.0, abstracts ODC-By 1.0),
  `mteb/nfcorpus` @ `52ac3f19` (free for academic use per its upstream page) and, in the later exploratory comparison
  only, `mteb/arguana` @ `6c1bcf74` (CC BY-SA 4.0 per its card).
