# realizationbench eval: final_eval: frozen v1.2 ckpt-387, T0.7 p0.95 seed 0

- Prompt: **builder**
- Runtime: `mlx`; model `merged/halo-v12-epoch3`; revision `None`
- Decoding: sampling temperature 0.7 top_p 0.95; seed 0; max_new_tokens 384
- Chat template: checkpoints/qwen3-0.6b-realizationbench-lora/checkpoint-387/chat_template.jinja (sha256 89db91159fe1), kwargs `{"enable_thinking": false}`
- Data: `data/final_eval.jsonl` (156 rows, sha256 1cfe89decfcd); repo commit 574be7a8
- Machine: Apple M1 Pro, 16 GB; 2026-12-08T04:53:43+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 53.2% (83/156) | 53.2% (83/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 96.8% (151/156) | 96.8% (151/156) |
| Validator pass (no errors) | 86.5% (135/156) | 86.5% (135/156) |
| content_type accuracy / macro-F1 | 92.3% / 0.92 | 92.3% / 0.92 |
| user_intent accuracy / macro-F1 | 94.2% / 0.87 | 94.2% / 0.87 |
| suggested_action accuracy / macro-F1 | 85.3% / 0.79 | 85.3% / 0.79 |
| ambiguity accuracy / macro-F1 | 87.8% / 0.63 | 87.8% / 0.63 |
| Entity spans P / R / F1 | 0.62 / 0.68 / 0.65 | 0.62 / 0.68 / 0.65 |
| Hallucinated entities (of predicted) | 6 / 176 | 6 / 176 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 6.7% (2/30) | 6.7% (2/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.71 | 1.00 / 0.71 |
| Abstention null entity P / R | 1.00 / 0.97 | 1.00 / 0.97 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 4) | 0 / 0 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.80 s, p90 1.49 s, total 153.6 s. Output tokens p50 76, p90 142, max 167, mean 92.2; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: value_not_in_evidence 6, schema_invalid 5, injection_not_flagged 4, cost_unverifiable 3, ambiguity_inconsistent 3, explicit_intent_unsupported 1, action_inconsistent 1, date_mismatch 1

Validator error codes, NORMALIZED: value_not_in_evidence 6, schema_invalid 5, injection_not_flagged 4, cost_unverifiable 3, ambiguity_inconsistent 3, explicit_intent_unsupported 1, action_inconsistent 1, date_mismatch 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 20/29 | 20/29 |
| completed_vs_evidence | 10/19 | 10/19 |
| contradiction | 0/10 | 0/10 |
| explicit_user_plan | 20/24 | 20/24 |
| grounded_extraction | 12/35 | 12/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 9/15 | 9/15 |

Metric definitions: module docstring of rb/eval.py.
