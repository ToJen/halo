# realizationbench eval: probe-mlx sanity tuned on 2 TRAIN rows (local MLX probe, not Halo, not a submission artifact)

- Prompt: **builder**
- Runtime: `mlx`; model `Qwen/Qwen3-0.6B`; revision `c1899de289a04d12100db370d81485cdf75e47ca`; adapter `results/probe-mlx/adapter`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: recipes/qwen3-nothink-system.jinja (sha256 89db91159fe1), kwargs `{"enable_thinking": false}`
- Data: `data/train.jsonl` (2 rows, sha256 dcaeaa3f7ff3); repo commit 37dff90
- Machine: Apple M1 Pro, 16 GB; 2026-12-07T08:23:07+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 100.0% (2/2) | 100.0% (2/2) |
| JSON parse | 100.0% (2/2) | 100.0% (2/2) |
| Schema valid | 100.0% (2/2) | 100.0% (2/2) |
| Validator pass (no errors) | 100.0% (2/2) | 100.0% (2/2) |
| content_type accuracy / macro-F1 | 100.0% / 1.00 | 100.0% / 1.00 |
| user_intent accuracy / macro-F1 | 100.0% / 1.00 | 100.0% / 1.00 |
| suggested_action accuracy / macro-F1 | 100.0% / 1.00 | 100.0% / 1.00 |
| ambiguity accuracy / macro-F1 | 100.0% / 1.00 | 100.0% / 1.00 |
| Entity spans P / R / F1 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| Hallucinated entities (of predicted) | 0 / 3 | 0 / 3 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/1) | 0.0% (0/1) |
| Missed explicit plan/completed | 0.0% (0/1) | 0.0% (0/1) |
| Opportunity recall | n/a | n/a |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 1.00 / 1.00 | 1.00 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 0) | 0 / 0 (of 0) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 2. Latency per row p50 1.46 s, p90 1.94 s, total 2.9 s. Output tokens p50 94, p90 123, max 130, mean 94.5; prompt tokens mean 202. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: none

Validator error codes, NORMALIZED: none

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| completed_vs_evidence | 1/1 | 1/1 |
| grounded_extraction | 1/1 | 1/1 |

Metric definitions: module docstring of rb/eval.py.
