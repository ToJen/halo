# realizationbench eval: halo-full epoch 3 (step 324) dev, Halo 1.3.0 on Modal H100, merged, MLX greedy

- Prompt: **builder**
- Runtime: `mlx`; model `merged/qwen3-0.6b-rb-epoch3`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: checkpoints/qwen3-0.6b-realizationbench-lora/checkpoint-324/chat_template.jinja (sha256 89db91159fe1), kwargs `{"enable_thinking": false}`
- Data: `data/dev.jsonl` (104 rows, sha256 351cf6c171f4); repo commit 3409d1ba
- Machine: Apple M1 Pro, 16 GB; 2026-12-08T03:59:36+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 55.8% (58/104) | 55.8% (58/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 99.0% (103/104) | 99.0% (103/104) |
| Validator pass (no errors) | 84.6% (88/104) | 84.6% (88/104) |
| content_type accuracy / macro-F1 | 91.3% / 0.83 | 91.3% / 0.83 |
| user_intent accuracy / macro-F1 | 87.5% / 0.78 | 87.5% / 0.78 |
| suggested_action accuracy / macro-F1 | 80.8% / 0.78 | 80.8% / 0.78 |
| ambiguity accuracy / macro-F1 | 83.7% / 0.66 | 83.7% / 0.66 |
| Entity spans P / R / F1 | 0.89 / 0.92 / 0.90 | 0.89 / 0.92 / 0.90 |
| Hallucinated entities (of predicted) | 2 / 170 | 2 / 170 |
| False explicit plan/completed (gold not explicit) | 2.7% (2/74) | 2.7% (2/74) |
| Missed explicit plan/completed | 10.0% (3/30) | 10.0% (3/30) |
| Opportunity recall | 84.0% (21/25) | 84.0% (21/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 1.00 / 0.99 | 1.00 / 0.99 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 7) | 0 / 4 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 1.05 s, p90 1.80 s, total 111.2 s. Output tokens p50 110, p90 191, max 240, mean 109.2; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: ambiguity_inconsistent 6, injection_not_flagged 3, explicit_intent_unsupported 3, value_not_in_evidence 2, date_year_not_grounded 2, schema_invalid 1

Validator error codes, NORMALIZED: ambiguity_inconsistent 6, injection_not_flagged 3, explicit_intent_unsupported 3, value_not_in_evidence 2, date_year_not_grounded 2, schema_invalid 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 5/20 | 5/20 |
| completed_vs_evidence | 10/13 | 10/13 |
| contradiction | 3/6 | 3/6 |
| explicit_user_plan | 11/16 | 11/16 |
| grounded_extraction | 17/23 | 17/23 |
| opportunity_extraction | 6/16 | 6/16 |
| unavailable_injection_privacy | 6/10 | 6/10 |

Metric definitions: module docstring of rb/eval.py.
