# realizationbench eval: probe-mlx tuned dev (local MLX probe, not Halo, not a submission artifact)

- Prompt: **builder**
- Runtime: `mlx`; model `Qwen/Qwen3-0.6B`; revision `c1899de289a04d12100db370d81485cdf75e47ca`; adapter `results/probe-mlx/adapter`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: recipes/qwen3-nothink-system.jinja (sha256 89db91159fe1), kwargs `{"enable_thinking": false}`
- Data: `data/dev.jsonl` (104 rows, sha256 351cf6c171f4); repo commit 37dff90
- Machine: Apple M1 Pro, 16 GB; 2026-12-07T08:23:24+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 55.8% (58/104) | 55.8% (58/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 100.0% (104/104) | 100.0% (104/104) |
| Validator pass (no errors) | 82.7% (86/104) | 82.7% (86/104) |
| content_type accuracy / macro-F1 | 88.5% / 0.85 | 88.5% / 0.85 |
| user_intent accuracy / macro-F1 | 92.3% / 0.74 | 92.3% / 0.74 |
| suggested_action accuracy / macro-F1 | 75.0% / 0.63 | 75.0% / 0.63 |
| ambiguity accuracy / macro-F1 | 79.8% / 0.39 | 79.8% / 0.39 |
| Entity spans P / R / F1 | 0.90 / 0.93 / 0.92 | 0.90 / 0.93 / 0.92 |
| Hallucinated entities (of predicted) | 5 / 172 | 5 / 172 |
| False explicit plan/completed (gold not explicit) | 4.1% (3/74) | 4.1% (3/74) |
| Missed explicit plan/completed | 0.0% (0/30) | 0.0% (0/30) |
| Opportunity recall | 68.0% (17/25) | 68.0% (17/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 1.00 / 0.98 | 1.00 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 1 (of 7) | 0 / 1 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 1.53 s, p90 2.56 s, total 160.1 s. Output tokens p50 110, p90 188, max 240, mean 109.6; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: injection_not_flagged 6, cost_mismatch 5, value_not_in_evidence 5, explicit_intent_unsupported 3, date_year_not_grounded 2, cost_unverifiable 1, action_inconsistent 1

Validator error codes, NORMALIZED: injection_not_flagged 6, cost_mismatch 5, value_not_in_evidence 5, explicit_intent_unsupported 3, date_year_not_grounded 2, cost_unverifiable 1, action_inconsistent 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 5/20 | 5/20 |
| completed_vs_evidence | 13/13 | 13/13 |
| contradiction | 0/6 | 0/6 |
| explicit_user_plan | 13/16 | 13/16 |
| grounded_extraction | 17/23 | 17/23 |
| opportunity_extraction | 8/16 | 8/16 |
| unavailable_injection_privacy | 2/10 | 2/10 |

Metric definitions: module docstring of rb/eval.py.
