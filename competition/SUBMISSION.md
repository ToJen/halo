# Submission

<!-- One page at most. This file says in words what submission.yaml says in fields, so keep the two in step:
update this file in the same commit as the manifest, and state no number here that the manifest does not hold. -->

## Track

- Track: ft-gemma
- Model: google/embeddinggemma-2
- Category (optimization tracks): <!-- data-processing | tokenization | sft-step-time | async-rl | weight-sync | other -->
- Reference row (optimization tracks): <!-- the row ID, the same value as extra.reference_row in submission.yaml -->
- Best-use track: firecrawl (Firecrawl built the independent real-web test set; see Platforms used)
- Team lead: @ToJen
- Branch of the public fork that holds the final code: ft-gemma

## What changed and why

Halo is unchanged; the submission adds `retrieval/`: a constraint-aware retrieval benchmark (frozen splits, generator,
scorer), a Halo embedding recipe and the scripts below. Embedding models rank listings that miss one hard constraint
(a price over the limit, the wrong weekday, a corrected date) almost as high as the listing that meets them all; the
benchmark's labels come only from code, with near-duplicate hard negatives in six neutral domains (documents written
by Gemma 4 26B-A4B, queries by Qwen3-30B-A3B, checks by gpt-oss-20b). We post-trained google/embeddinggemma-2 with
Halo 1.3.0's embedding trainer (LoRA r16 on the text tower, MNRL with hard negatives, Matryoshka, 3 epochs, one GPU;
epoch 1 chosen on dev). That plain fine-tune reached 0.8249 nDCG@10 on test but lost 0.030 on SciFact and 0.019 on
NFCorpus, failing the 0.01 limit we set before training, so the submitted model is a weight interpolation of it with
the base (alpha 0.5, picked on dev data by a rule registered before any interpolated model was scored), which kept
both public drops within that 0.01 tolerance in the pre-registered check (point estimates, no document length cap;
see Limits for a later exploratory check).

## Result

nDCG@10 on the frozen RR test split (581 queries over 3,352 documents, whole-corpus qrels):
**0.6445 (base google/embeddinggemma-2) -> 0.7631 (submitted)**, +0.1186, paired bootstrap 95% CI [+0.1026, +0.1350].
Conditions: eval_command on one H100 in the public Halo 1.3.0 image, float32, the model's query and document
prompts, batch 32, 768 dimensions, exhaustive cosine; 3 repeats (seeds 0, 1, 2) give identical numbers because
scoring is deterministic; training seed 42.

- nDCG@10, seeds 0 / 1 / 2: 0.6445 -> 0.7631 each
- Recall@10: 0.3936 -> 0.4807; MRR@10: 0.7623 -> 0.8537
- hard-negative rejection: 0.9277 -> 0.9432; target rejection: 0.5660 -> 0.7361; pairwise accuracy: 0.7727 -> 0.8198
- nDCG@10 at 512 / 256 / 128 dimensions: 0.6395 -> 0.7587, 0.6187 -> 0.7461, 0.5539 -> 0.7129
- public SciFact test nDCG@10: 0.8645 -> 0.8587; public NFCorpus test nDCG@10: 0.3587 -> 0.3522 (pre-registered
  check, no document length cap; the later 512-token-cap results are under Limits)
- plain fine-tune, not submitted: test 0.6445 -> 0.8249, SciFact 0.8645 -> 0.8344, NFCorpus 0.3587 -> 0.3393
- run.command rehearsal on an H100 (retrained from scratch): test 0.6445 -> 0.7635

## Independent real-web check (built with Firecrawl)

Mac-only, evaluation only. After the submitted model was fixed, we built a small real-web test of whether the gain
carries over to pages written by people. With the Firecrawl API we collected 600 English Wikipedia articles (Android
phones released 2016-2023, US ski areas in 20 states), each pinned to its revision; 541 with a usable infobox became
documents (infobox rows plus the lead, at most 500 tokens, so no model truncates them). Code extracted the fields and
labelled relevance over the whole corpus, and a seeded generator wrote 80 constraint queries from fixed templates.
Protocol, collection code, snapshot manifest, labels and metric script were frozen (sha256) at 21:41:36 UTC on
2026-12-12, before any model was scored; scoring ran 14:42-14:45 MST on a MacBook (MPS, float32). No model, weight or
threshold was chosen from these results.

nDCG@10 on the 80 queries (95% CIs bootstrapped over queries, 2,000 resamples; differences paired):

- submitted (interpolated, alpha 0.5): 0.648 [0.585, 0.708]
- original EmbeddingGemma-2: 0.633 [0.570, 0.695]; submitted minus original +0.014 [-0.017, +0.044], a tie
- plain fine-tune: 0.593 [0.531, 0.653]; submitted minus it +0.054 [+0.021, +0.089]
- BM25: 0.458 [0.390, 0.526]; submitted minus it +0.190 [+0.124, +0.256]

The large in-domain gain (+0.1186 on our synthetic test) does not show up at a size 80 queries can detect on real
pages. The interpolation avoided the plain fine-tune's loss there: the plain fine-tune is below both the submitted
model and the base. Limits of this check: 80 queries (a true difference of about 0.02-0.03 could go undetected),
spec-sheet pages rather than listings, template queries, Android phones and US ski areas only, no prices or corrected
values, and Wikipedia is likely in the base model's pre-training data. Data (CC BY-SA 4.0, with attribution and a
permalink per document), code, protocol, freeze record and results: `retrieval/firecrawl-eval/`.

## How to reproduce

```bash
bash retrieval/scripts/reproduce.sh
```

One GPU, measured on an H100: 4.6 minutes for the whole command (data hash check, Halo training of
`retrieval/recipes/embeddinggemma2-retrieval-lora.yaml`, export cleaning, interpolation at alpha 0.5, scoring base and
result). In that rehearsal (a clean `git archive` of this branch, Modal H100) the retrained model scored
0.7635 (+0.1190, CI +0.1028..+0.1355); training is not bit-identical across GPU types, and a rehearsal on the
H200 that served the submitted run's H100 request reproduced the submitted weights byte for byte (4.9 minutes).
To score the published model only (finetune.eval_command):
`python retrieval/scripts/judge_eval.py --model lifeoftomi/embeddinggemma-2-realizationbench-retrieval`.

## What it builds on

Halo 1.3.0 (the training stack) and google/embeddinggemma-2 (the base). The interpolation is WiSE-FT (Wortsman et
al., "Robust fine-tuning of zero-shot models", CVPR 2022, https://arxiv.org/abs/2109.01903).

## Platforms used

- Modal: every GPU and CPU job of this entry, from competition credits (USD 0 billed, about USD 8.5); details in
  `partner.used` of submission.yaml and in the writeup.
- Firecrawl: built the independent real-web test set above (600 revision-pinned Wikipedia pages via v2 scrape, 541
  documents, 80 code-labelled queries), 632 credits of sponsor credit, USD 0 cash; evaluation only, no part in training
  or model selection.
- Firecrawl is this submission's best-use track. Modal's best-use track is entered by the other submission (ft-hf), since only one submission per track is judged.

## Limits

The benchmark is synthetic (listings written from fact sheets, one invented city and currency, English); no
real-world corpus was used in training or in the pre-registered evaluation, and the later real-web check above found
no detectable transfer of the in-domain gain. Query wording is an LLM's, guarded by three filters and a small manual
spot check.
The interpolation gives up about a third of the plain fine-tune's in-domain gain to meet our 0.01 tolerance on the
public check, which covered two scientific/medical sets only. Most test queries have several relevant documents
(median 17), so Recall@k is capped. Only text was trained and evaluated; the vision and audio towers are unchanged.

Public-benchmark regression was measured twice. (a) The pre-registered check (no document length cap, Modal GPU):
the interpolated checkpoint satisfied our 0.01 tolerance on SciFact (-0.0057, 95% CI -0.0143..+0.0026) and NFCorpus
(-0.0065, CI -0.0149..+0.0015). The tolerance applied to point estimates; both CIs reach past -0.01, so this is not a
statistical non-inferiority result. (b) A later exploratory evaluation of the same weights under a uniform 512-token
document cap (MacBook, MPS, float32, run after packaging) found small additional regressions relative to the original
EmbeddingGemma-2: -0.0114 nDCG@10 on NFCorpus (CI -0.0201..-0.0032) and -0.0125 on ArguAna (CI -0.0198..-0.0054), both
CIs excluding 0; SciFact -0.0041 (CI -0.0135..+0.0053) includes 0. There, off-the-shelf models beat it on two public
sets: BAAI/bge-base-en-v1.5 on NFCorpus (+0.0249, CI +0.0086..+0.0417) and Qwen/Qwen3-Embedding-0.6B on ArguAna
(+0.0467, CI +0.0323..+0.0611), while it stays clearly best on our in-domain test (exploratory, since that split had
already been scored: 0.7631 against 0.6445 for the best off-the-shelf model). These findings indicate that the
specialization trade-off is sensitive to evaluation conditions. The submitted checkpoint and the original acceptance
decision are unchanged, and no model selection used these later results.

## Acknowledgment

<!-- Filled once per participant, after reading the Competition Terms and the README of this branch. -->

- Rules read and accepted by: @ToJen, 2026-12-07
