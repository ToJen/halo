# realizationbench eval: halo-v12 epoch 2 (step 258) dev, Halo 1.3.0 on Modal H100, merged, MLX greedy

- Prompt: **builder**
- Runtime: `mlx`; model `merged/halo-v12-epoch2`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: checkpoints/qwen3-0.6b-realizationbench-lora/checkpoint-258/chat_template.jinja (sha256 89db91159fe1), kwargs `{"enable_thinking": false}`
- Data: `data/dev.jsonl` (104 rows, sha256 351cf6c171f4); repo commit a600b933
- Machine: Apple M1 Pro, 16 GB; 2026-12-08T04:45:54+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 75.0% (78/104) | 75.0% (78/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 98.1% (102/104) | 98.1% (102/104) |
| Validator pass (no errors) | 83.7% (87/104) | 83.7% (87/104) |
| content_type accuracy / macro-F1 | 98.1% / 0.95 | 98.1% / 0.95 |
| user_intent accuracy / macro-F1 | 99.0% / 0.98 | 99.0% / 0.98 |
| suggested_action accuracy / macro-F1 | 87.5% / 0.83 | 87.5% / 0.83 |
| ambiguity accuracy / macro-F1 | 89.4% / 0.75 | 89.4% / 0.75 |
| Entity spans P / R / F1 | 0.85 / 0.88 / 0.87 | 0.85 / 0.88 / 0.87 |
| Hallucinated entities (of predicted) | 17 / 171 | 17 / 171 |
| False explicit plan/completed (gold not explicit) | 1.4% (1/74) | 1.4% (1/74) |
| Missed explicit plan/completed | 0.0% (0/30) | 0.0% (0/30) |
| Opportunity recall | 92.0% (23/25) | 92.0% (23/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 1.00 / 0.98 | 1.00 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 5 (of 7) | 0 / 5 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 1.05 s, p90 1.79 s, total 110.7 s. Output tokens p50 110, p90 189, max 240, mean 109.1; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: evidence_field_null 5, date_year_not_grounded 3, ambiguity_inconsistent 2, value_not_in_evidence 2, schema_invalid 2, injection_not_flagged 2, cost_mismatch 1, action_inconsistent 1, explicit_intent_unsupported 1

Validator error codes, NORMALIZED: evidence_field_null 5, date_year_not_grounded 3, ambiguity_inconsistent 2, value_not_in_evidence 2, schema_invalid 2, injection_not_flagged 2, cost_mismatch 1, action_inconsistent 1, explicit_intent_unsupported 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 18/20 | 18/20 |
| completed_vs_evidence | 13/13 | 13/13 |
| contradiction | 1/6 | 1/6 |
| explicit_user_plan | 12/16 | 12/16 |
| grounded_extraction | 18/23 | 18/23 |
| opportunity_extraction | 10/16 | 10/16 |
| unavailable_injection_privacy | 6/10 | 6/10 |

Metric definitions: module docstring of rb/eval.py.
