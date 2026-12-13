# realizationbench eval: halo-full epoch 2 (step 216) dev, Halo 1.3.0 on Modal H100, merged, MLX greedy

- Prompt: **builder**
- Runtime: `mlx`; model `merged/qwen3-0.6b-rb-epoch2`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: checkpoints/qwen3-0.6b-realizationbench-lora/checkpoint-216/chat_template.jinja (sha256 89db91159fe1), kwargs `{"enable_thinking": false}`
- Data: `data/dev.jsonl` (104 rows, sha256 351cf6c171f4); repo commit 3409d1ba
- Machine: Apple M1 Pro, 16 GB; 2026-12-08T03:57:22+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 49.0% (51/104) | 49.0% (51/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 98.1% (102/104) | 98.1% (102/104) |
| Validator pass (no errors) | 79.8% (83/104) | 79.8% (83/104) |
| content_type accuracy / macro-F1 | 94.2% / 0.86 | 94.2% / 0.86 |
| user_intent accuracy / macro-F1 | 88.5% / 0.79 | 88.5% / 0.79 |
| suggested_action accuracy / macro-F1 | 78.8% / 0.78 | 78.8% / 0.78 |
| ambiguity accuracy / macro-F1 | 79.8% / 0.60 | 79.8% / 0.60 |
| Entity spans P / R / F1 | 0.90 / 0.92 / 0.91 | 0.90 / 0.92 / 0.91 |
| Hallucinated entities (of predicted) | 3 / 169 | 3 / 169 |
| False explicit plan/completed (gold not explicit) | 4.1% (3/74) | 4.1% (3/74) |
| Missed explicit plan/completed | 3.3% (1/30) | 3.3% (1/30) |
| Opportunity recall | 92.0% (23/25) | 92.0% (23/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 0.99 / 0.98 | 0.99 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 7) | 0 / 4 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 1.06 s, p90 1.77 s, total 110.9 s. Output tokens p50 110, p90 189, max 240, mean 109.2; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: ambiguity_inconsistent 9, explicit_intent_unsupported 4, injection_not_flagged 3, schema_invalid 2, value_not_in_evidence 2, evidence_not_substring 1, date_year_not_grounded 1

Validator error codes, NORMALIZED: ambiguity_inconsistent 9, explicit_intent_unsupported 4, injection_not_flagged 3, schema_invalid 2, value_not_in_evidence 2, evidence_not_substring 1, date_year_not_grounded 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 4/20 | 4/20 |
| completed_vs_evidence | 9/13 | 9/13 |
| contradiction | 1/6 | 1/6 |
| explicit_user_plan | 10/16 | 10/16 |
| grounded_extraction | 17/23 | 17/23 |
| opportunity_extraction | 5/16 | 5/16 |
| unavailable_injection_privacy | 5/10 | 5/10 |

Metric definitions: module docstring of rb/eval.py.
