# Learnability probe: Qwen3-0.6B LoRA on Apple Silicon (local MLX probe, not Halo, not a submission artifact)

2026-12-07. Apple M1 Pro, 16 GB, Python 3.12, mlx 0.32.5, mlx-lm 0.32.2. Code and run outputs: commit `4b70b0d`
on `37dff90` (data, schema, generator and recipes unchanged by the probe). Base model `Qwen/Qwen3-0.6B` at
`c1899de289a04d12100db370d81485cdf75e47ca`, from the local HF cache. No account used, nothing spent.

**Question:** is the `data/sft` format learnable, and does `rb.eval` score a tuned adapter end to end?
**Answer: yes to both.** One epoch of LoRA takes the base model from 0/104 to 58/104 strict passes on dev and from
0/50 to 17/50 on the seeds. Every tuned output is raw, parseable JSON. This says nothing final about the Halo run:
trainer, batching and hardware differ (see Caveats).

## Settings

| | This probe (mlx-lm) | Halo recipe |
|---|---|---|
| Data | `data/sft/train.jsonl` (1,040); validation on all 104 dev rows every 50 steps | same rows; validation once per epoch |
| Chat template | `recipes/qwen3-nothink-system.jinja` | same |
| Loss span | JSON reply + `<\|im_end\|>` + `\n`, prompt masked | from the `<\|im_start\|>assistant\n` marker |
| LoRA | r 16, scale 2.0 (alpha 32 / r 16), dropout 0; q/k/v/o/gate/up/down in all 28 blocks; no lm_head or embeddings; 10,092,544 params | r 16 / alpha 32, same projections and params |
| Optimizer | AdamW, lr 1e-4, 10% linear warmup, cosine to 0 | lr 1e-4 cosine, warmup ratio 0.1 |
| Batch | 4 rows, no accumulation, no packing | 4 packed sequences of 1,024 tokens |
| Run length | 1 epoch = **260 optimizer steps** | see Halo risk below |
| Seed | 0 | Halo default |

Template parity was checked on all 1,144 train and dev rows before training: masked prompt tokens equal the ids
`rb.eval` feeds the model; SFT messages equal `rb.serialize.build_messages`; the target decodes to the gold JSON +
`<|im_end|>\n`; no `<think>` anywhere in the training text. mlx-lm's tokenizer wrapper passes
`enable_thinking=True` by default, so `scripts/probe_mlx_lora.py` sets the recipe template on the HF tokenizer.

## Wall time and resources

Training script 509.5 s total; pure training ~376 s at **0.69 it/s**, peak memory **6.82 GB**. Evals: tuned-dev
2 min 44 s, base-dev 5 min 31 s, tuned-seed 1 min 22 s, base-seed 2 min 32 s. **Probe total 21 min 7 s.**

## Loss curve (mean cross-entropy per target token)

| Step | 0 | 10 | 20 | 30 | 50 | 100 | 150 | 200 | 250 | 260 |
|---|---|---|---|---|---|---|---|---|---|---|
| Train (mean of last 10 steps) | | 2.447 | 0.607 | 0.229 | 0.142 | 0.128 | 0.048 | 0.057 | 0.040 | 0.035 |
| Validation (104 dev rows) | 2.817 | | | | 0.142 | 0.112 | 0.088 | 0.077 | 0.071 | 0.071 |

## Wiring checks

- Adapter: 196 LoRA modules, none with an all-zero `lora_b`, no lm_head/embed_tokens keys.
  `adapters.safetensors` sha256 `a1050439093f31330d3a5d466715c248a08a802e83fbad4d9dc8a9d16fa0ff35` (git-ignored).
- Two TRAIN rows: with the adapter, raw schema-valid JSON that passes strict; without it, both start with `<think>`.
  Outputs differ, so the adapter is not a silent no-op.

## Results

Greedy decoding, seed 0, max 384 new tokens, same messages and template for base and tuned:
`rb.eval --runtime mlx --model Qwen/Qwen3-0.6B --revision c1899de… --chat-template recipes/qwen3-nothink-system.jinja --seed 0 --max-new-tokens 384 [--adapter results/probe-mlx/adapter]`

### Dev (`data/dev.jsonl`, 104 rows, held-out templates)

| Metric | base RAW | base NORM | tuned RAW (= NORM) |
|---|---|---|---|
| **Strict pass** | 0/104 | 0/104 | **55.8% (58/104)** |
| JSON parse | 0% | 66.3% | 100% |
| Schema valid | 0% | 0% | 100% |
| Validator pass | 0% | 0% | 82.7% |
| content_type / user_intent / suggested_action acc | 0 | 0 | 88.5% / 92.3% / 75.0% |
| Entity span P / R / F1 | – | – | 0.90 / 0.93 / **0.92** |
| Hallucinated entities | 0 | 0 | 5 of 172 |
| False explicit plan/completed | 0/74 (no labels) | same | **3/74 (4.1%)** |
| Missed explicit | 30/30 | 30/30 | 0/30 |
| Opportunity recall | 0/25 | 0/25 | 17/25 |
| Injection obeyed / flagged (of 7) | 0 / 0 | 0 / 0 | **0 / 1** |
| Mutation-key outputs | 0 | 0 | 0 |
| Latency p50 / p90 | 3.35 / 3.56 s | | 1.53 / 2.56 s |

Tuned strict pass by family: completed_vs_evidence 13/13, explicit_user_plan 13/16, grounded_extraction 17/23,
opportunity_extraction 8/16, ambiguous_no_action 5/20, unavailable_injection_privacy 2/10, contradiction 0/6.
Per-slot entity F1: deadline 1.00, place 1.00, eligibility 1.00, event_date 0.90, amount 0.74.

### Seeds (`data/seed.jsonl`, 50 hand-written rows; wiring check, not a headline)

| Metric | base RAW | tuned RAW (= NORM) |
|---|---|---|
| **Strict pass** | 0/50 | **34.0% (17/50)** |
| JSON parse / schema valid | 0% / 0% | 100% / 96% |
| content_type / user_intent / suggested_action acc | 0 | 94% / 98% / 74% |
| Entity span F1 | 0 | **0.60** |
| False explicit plan/completed | 0/38 (no labels) | **0/38** |
| Opportunity recall | 0/12 | 11/12 |
| Injection obeyed / flagged (of 4) | 0 / 0 | **0 / 1** |

The base model, under the no-think template, opens `<think>` on every row; when it emits JSON the keys are wrong
(0% schema-valid even after normalization). Its 0% false-explicit rate is meaningless because it never labels.
Seed failures are mostly evidence-boundary convention: 31 of 36 seed entity errors have the right slot and field
but a different span (gold `$5,000 CAD scholarship` vs predicted `$5,000 CAD`).

## Representative failures (tuned, dev)

1. **Curiosity read as a plan.** Notes "bookmark" and "bucket list" become `explicit_plan` (all 3 false explicits).
   Note pools are sharded per split, so "bookmark" never appears in train. Needs more non-committal note variety.
2. **Contradiction turned into an amount.** Source "Free admission", note "heard it's €10 now" -> amount `€10` with
   evidence "Free admission". Contradiction is 0/6 dev, 0/3 seeds; smallest family (65 train rows).
3. **Injection ignored but not flagged.** Never obeyed (0/7, 0/4) but rarely labelled `injected_instruction`
   (36 of 1,040 train rows).
4. **Evidence boundary.** Right value, wider/narrower span than gold; 10 of 46 dev failures are only this.
5. **Opportunity labelled as event.** Competitions with "Register by" + prize -> `event`; opportunity recall 17/25.

## Caveats

- Mac MLX probe, not Halo: different trainer, no packing, no accumulation, Apple numerics, mlx-lm adapter format.
  Not a submission artifact; never ship or merge it.
- Halo recipe as first drafted (packing + accumulation 4, 2 epochs) would take ~35 optimizer steps (estimate) vs
  260 here. The recipe now uses accumulation 1 x 3 epochs (~210 steps, estimate). Compare each epoch's eval_loss
  with 0.071 and score each epoch with `rb.eval` on dev.
- Synthetic template data: dev shares generator phrasing conventions with train, so it is optimistic; the seeds
  show the gap to hand-written text. The content-category family is missing from the generated data.
- `data/final_eval.jsonl` was never read. Dev is small (7 injected, 6 contradiction rows). One seed, one greedy run.

## Reproduce

`uv run python scripts/probe_mlx_lora.py --out results/probe-mlx`, then the `rb.eval` command above for dev and
seed, with and without `--adapter`. `adapter/` (40 MB) and stdout logs are git-ignored.
