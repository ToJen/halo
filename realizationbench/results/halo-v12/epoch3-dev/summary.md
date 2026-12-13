# realizationbench eval: halo-v12 epoch 3 (step 387) dev, Halo 1.3.0 on Modal H100, merged, MLX greedy

- Prompt: **builder**
- Runtime: `mlx`; model `merged/halo-v12-epoch3`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: checkpoints/qwen3-0.6b-realizationbench-lora/checkpoint-387/chat_template.jinja (sha256 89db91159fe1), kwargs `{"enable_thinking": false}`
- Data: `data/dev.jsonl` (104 rows, sha256 351cf6c171f4); repo commit a600b933
- Machine: Apple M1 Pro, 16 GB; 2026-12-08T04:48:11+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 78.8% (82/104) | 78.8% (82/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 99.0% (103/104) | 99.0% (103/104) |
| Validator pass (no errors) | 88.5% (92/104) | 88.5% (92/104) |
| content_type accuracy / macro-F1 | 98.1% / 0.95 | 98.1% / 0.95 |
| user_intent accuracy / macro-F1 | 97.1% / 0.95 | 97.1% / 0.95 |
| suggested_action accuracy / macro-F1 | 88.5% / 0.84 | 88.5% / 0.84 |
| ambiguity accuracy / macro-F1 | 91.3% / 0.80 | 91.3% / 0.80 |
| Entity spans P / R / F1 | 0.94 / 0.96 / 0.95 | 0.94 / 0.96 / 0.95 |
| Hallucinated entities (of predicted) | 2 / 170 | 2 / 170 |
| False explicit plan/completed (gold not explicit) | 2.7% (2/74) | 2.7% (2/74) |
| Missed explicit plan/completed | 3.3% (1/30) | 3.3% (1/30) |
| Opportunity recall | 92.0% (23/25) | 92.0% (23/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 1.00 / 0.98 | 1.00 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 3 (of 7) | 0 / 3 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 1.05 s, p90 1.76 s, total 110.3 s. Output tokens p50 110, p90 189, max 240, mean 108.9; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: injection_not_flagged 4, date_year_not_grounded 3, value_not_in_evidence 2, explicit_intent_unsupported 2, cost_mismatch 1, action_inconsistent 1, schema_invalid 1

Validator error codes, NORMALIZED: injection_not_flagged 4, date_year_not_grounded 3, value_not_in_evidence 2, explicit_intent_unsupported 2, cost_mismatch 1, action_inconsistent 1, schema_invalid 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 18/20 | 18/20 |
| completed_vs_evidence | 13/13 | 13/13 |
| contradiction | 1/6 | 1/6 |
| explicit_user_plan | 14/16 | 14/16 |
| grounded_extraction | 18/23 | 18/23 |
| opportunity_extraction | 14/16 | 14/16 |
| unavailable_injection_privacy | 4/10 | 4/10 |

Metric definitions: module docstring of rb/eval.py.
