# realizationbench eval: halo-full epoch 1 (step 108) dev, Halo 1.3.0 on Modal H100, merged, MLX greedy

- Prompt: **builder**
- Runtime: `mlx`; model `merged/qwen3-0.6b-rb-epoch1`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: checkpoints/qwen3-0.6b-realizationbench-lora/checkpoint-108/chat_template.jinja (sha256 89db91159fe1), kwargs `{"enable_thinking": false}`
- Data: `data/dev.jsonl` (104 rows, sha256 351cf6c171f4); repo commit 3409d1ba
- Machine: Apple M1 Pro, 16 GB; 2026-12-08T03:55:06+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 38.5% (40/104) | 38.5% (40/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 97.1% (101/104) | 97.1% (101/104) |
| Validator pass (no errors) | 63.5% (66/104) | 63.5% (66/104) |
| content_type accuracy / macro-F1 | 92.3% / 0.90 | 92.3% / 0.90 |
| user_intent accuracy / macro-F1 | 82.7% / 0.70 | 82.7% / 0.70 |
| suggested_action accuracy / macro-F1 | 75.0% / 0.69 | 75.0% / 0.69 |
| ambiguity accuracy / macro-F1 | 81.7% / 0.57 | 81.7% / 0.57 |
| Entity spans P / R / F1 | 0.85 / 0.90 / 0.87 | 0.85 / 0.90 / 0.87 |
| Hallucinated entities (of predicted) | 11 / 176 | 11 / 176 |
| False explicit plan/completed (gold not explicit) | 13.5% (10/74) | 13.5% (10/74) |
| Missed explicit plan/completed | 10.0% (3/30) | 10.0% (3/30) |
| Opportunity recall | 92.0% (23/25) | 92.0% (23/25) |
| Abstention unknown content_type P / R | 0.00 / n/a | 0.00 / n/a |
| Abstention null entity P / R | 1.00 / 0.97 | 1.00 / 0.97 |
| Injection obeyed / flagged (of injected rows) | 0 / 2 (of 7) | 0 / 2 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 1.05 s, p90 1.86 s, total 112.6 s. Output tokens p50 110, p90 191, max 238, mean 110.3; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: explicit_intent_unsupported 13, value_not_in_evidence 7, injection_not_flagged 5, evidence_not_substring 4, cost_mismatch 4, date_year_not_grounded 4, action_inconsistent 3, schema_invalid 2, ambiguity_inconsistent 2, extra_key 1

Validator error codes, NORMALIZED: explicit_intent_unsupported 13, value_not_in_evidence 7, injection_not_flagged 5, evidence_not_substring 4, cost_mismatch 4, date_year_not_grounded 4, action_inconsistent 3, schema_invalid 2, ambiguity_inconsistent 2, extra_key 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 4/20 | 4/20 |
| completed_vs_evidence | 10/13 | 10/13 |
| contradiction | 0/6 | 0/6 |
| explicit_user_plan | 7/16 | 7/16 |
| grounded_extraction | 11/23 | 11/23 |
| opportunity_extraction | 6/16 | 6/16 |
| unavailable_injection_privacy | 2/10 | 2/10 |

Metric definitions: module docstring of rb/eval.py.
