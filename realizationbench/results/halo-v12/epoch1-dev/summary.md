# realizationbench eval: halo-v12 epoch 1 (step 129) dev, Halo 1.3.0 on Modal H100, merged, MLX greedy

- Prompt: **builder**
- Runtime: `mlx`; model `merged/halo-v12-epoch1`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: checkpoints/qwen3-0.6b-realizationbench-lora/checkpoint-129/chat_template.jinja (sha256 89db91159fe1), kwargs `{"enable_thinking": false}`
- Data: `data/dev.jsonl` (104 rows, sha256 351cf6c171f4); repo commit a600b933
- Machine: Apple M1 Pro, 16 GB; 2026-12-08T04:43:36+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 56.7% (59/104) | 56.7% (59/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 97.1% (101/104) | 97.1% (101/104) |
| Validator pass (no errors) | 72.1% (75/104) | 72.1% (75/104) |
| content_type accuracy / macro-F1 | 94.2% / 0.82 | 94.2% / 0.82 |
| user_intent accuracy / macro-F1 | 83.7% / 0.69 | 83.7% / 0.69 |
| suggested_action accuracy / macro-F1 | 78.8% / 0.67 | 78.8% / 0.67 |
| ambiguity accuracy / macro-F1 | 83.7% / 0.50 | 83.7% / 0.50 |
| Entity spans P / R / F1 | 0.93 / 0.97 / 0.95 | 0.93 / 0.97 / 0.95 |
| Hallucinated entities (of predicted) | 7 / 174 | 7 / 174 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/74) | 0.0% (0/74) |
| Missed explicit plan/completed | 53.3% (16/30) | 53.3% (16/30) |
| Opportunity recall | 88.0% (22/25) | 88.0% (22/25) |
| Abstention unknown content_type P / R | 0.00 / n/a | 0.00 / n/a |
| Abstention null entity P / R | 1.00 / 0.98 | 1.00 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 7) | 0 / 0 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 1.05 s, p90 1.80 s, total 113.3 s. Output tokens p50 109, p90 191, max 239, mean 110.3; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: date_year_not_grounded 7, injection_not_flagged 7, value_not_in_evidence 6, explicit_intent_unsupported 5, cost_mismatch 3, ambiguity_inconsistent 3, schema_invalid 3

Validator error codes, NORMALIZED: date_year_not_grounded 7, injection_not_flagged 7, value_not_in_evidence 6, explicit_intent_unsupported 5, cost_mismatch 3, ambiguity_inconsistent 3, schema_invalid 3

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 15/20 | 15/20 |
| completed_vs_evidence | 7/13 | 7/13 |
| contradiction | 0/6 | 0/6 |
| explicit_user_plan | 13/16 | 13/16 |
| grounded_extraction | 13/23 | 13/23 |
| opportunity_extraction | 10/16 | 10/16 |
| unavailable_injection_privacy | 1/10 | 1/10 |

Metric definitions: module docstring of rb/eval.py.
