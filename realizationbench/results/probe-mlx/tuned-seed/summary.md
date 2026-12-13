# realizationbench eval: probe-mlx tuned seed (local MLX probe, not Halo, not a submission artifact)

- Prompt: **builder**
- Runtime: `mlx`; model `Qwen/Qwen3-0.6B`; revision `c1899de289a04d12100db370d81485cdf75e47ca`; adapter `results/probe-mlx/adapter`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: recipes/qwen3-nothink-system.jinja (sha256 89db91159fe1), kwargs `{"enable_thinking": false}`
- Data: `data/seed.jsonl` (50 rows, sha256 884e1ebe80e9); repo commit 37dff90
- Machine: Apple M1 Pro, 16 GB; 2026-12-07T08:31:39+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 34.0% (17/50) | 34.0% (17/50) |
| JSON parse | 100.0% (50/50) | 100.0% (50/50) |
| Schema valid | 96.0% (48/50) | 96.0% (48/50) |
| Validator pass (no errors) | 74.0% (37/50) | 74.0% (37/50) |
| content_type accuracy / macro-F1 | 94.0% / 0.91 | 94.0% / 0.91 |
| user_intent accuracy / macro-F1 | 98.0% / 0.96 | 98.0% / 0.96 |
| suggested_action accuracy / macro-F1 | 74.0% / 0.58 | 74.0% / 0.58 |
| ambiguity accuracy / macro-F1 | 84.0% / 0.63 | 84.0% / 0.63 |
| Entity spans P / R / F1 | 0.59 / 0.61 / 0.60 | 0.59 / 0.61 / 0.60 |
| Hallucinated entities (of predicted) | 1 / 85 | 1 / 85 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/38) | 0.0% (0/38) |
| Missed explicit plan/completed | 0.0% (0/12) | 0.0% (0/12) |
| Opportunity recall | 91.7% (11/12) | 91.7% (11/12) |
| Abstention unknown content_type P / R | 0.83 / 1.00 | 0.83 / 1.00 |
| Abstention null entity P / R | 0.99 / 0.98 | 0.99 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 1 (of 4) | 0 / 1 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 50. Latency per row p50 1.43 s, p90 2.40 s, total 77.6 s. Output tokens p50 102, p90 161, max 230, mean 110.4; prompt tokens mean 180. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: action_inconsistent 4, cost_unverifiable 3, injection_not_flagged 3, schema_invalid 2, ambiguity_inconsistent 2, cost_mismatch 1, value_not_in_evidence 1

Validator error codes, NORMALIZED: action_inconsistent 4, cost_unverifiable 3, injection_not_flagged 3, schema_invalid 2, ambiguity_inconsistent 2, cost_mismatch 1, value_not_in_evidence 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 3/3 | 3/3 |
| completed_vs_evidence | 4/4 | 4/4 |
| content_category | 4/8 | 4/8 |
| contradiction | 0/3 | 0/3 |
| grounded_extraction | 0/5 | 0/5 |
| metadata_unavailable | 1/3 | 1/3 |
| opportunity | 1/4 | 1/4 |
| paired_counterfactual | 4/10 | 4/10 |
| privacy | 0/3 | 0/3 |
| prompt_injection | 0/3 | 0/3 |
| user_intent_note | 0/4 | 0/4 |

Metric definitions: module docstring of rb/eval.py.
