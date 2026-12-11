# Submission

<!-- One page at most. This file says in words what submission.yaml says in fields, so keep the two in step:
update this file in the same commit as the manifest, and state no number here that the manifest does not hold. -->

## Track

- Track: ft-gemma
- Model: google/embeddinggemma-2
- Category (optimization tracks): <!-- data-processing | tokenization | sft-step-time | async-rl | weight-sync | other -->
- Reference row (optimization tracks): <!-- the row ID, the same value as extra.reference_row in submission.yaml -->
- Best-use tracks: modal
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
the base (alpha 0.5, picked on dev data by a rule registered before any interpolated model was scored), which keeps
both public drops under 0.01.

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
- public SciFact test nDCG@10: 0.8645 -> 0.8587; public NFCorpus test nDCG@10: 0.3587 -> 0.3522
- plain fine-tune, not submitted: test 0.6445 -> 0.8249, SciFact 0.8645 -> 0.8344, NFCorpus 0.3587 -> 0.3393
- run.command rehearsal on an H100 (retrained from scratch): test 0.6445 -> 0.7635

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

## Limits

The benchmark is synthetic (listings written from fact sheets, one invented city and currency, English) and no
real-world corpus was evaluated; query wording is an LLM's, guarded by three filters and a small manual spot check.
The interpolation gives up about a third of the plain fine-tune's in-domain gain to stay within 0.01 on the public
tasks, which are two scientific/medical sets only. Most test queries have several relevant documents (median 17),
so Recall@k is capped. Only text was trained and evaluated; the vision and audio towers are unchanged.

## Acknowledgment

<!-- Filled once per participant, after reading the Competition Terms and the README of this branch. -->

- Rules read and accepted by: @ToJen, 2026-12-07
