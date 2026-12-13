# realizationbench eval: final_eval: frozen v1.2 ckpt-387, T0.7 p0.95 seed 2

- Prompt: **builder**
- Runtime: `mlx`; model `merged/halo-v12-epoch3`; revision `None`
- Decoding: sampling temperature 0.7 top_p 0.95; seed 2; max_new_tokens 384
- Chat template: checkpoints/qwen3-0.6b-realizationbench-lora/checkpoint-387/chat_template.jinja (sha256 89db91159fe1), kwargs `{"enable_thinking": false}`
- Data: `data/final_eval.jsonl` (156 rows, sha256 1cfe89decfcd); repo commit 574be7a8
- Machine: Apple M1 Pro, 16 GB; 2026-12-08T04:58:58+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 53.8% (84/156) | 53.8% (84/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 98.1% (153/156) | 98.1% (153/156) |
| Validator pass (no errors) | 91.0% (142/156) | 91.0% (142/156) |
| content_type accuracy / macro-F1 | 92.3% / 0.93 | 92.3% / 0.93 |
| user_intent accuracy / macro-F1 | 92.9% / 0.85 | 92.9% / 0.85 |
| suggested_action accuracy / macro-F1 | 84.6% / 0.80 | 84.6% / 0.80 |
| ambiguity accuracy / macro-F1 | 89.7% / 0.68 | 89.7% / 0.68 |
| Entity spans P / R / F1 | 0.66 / 0.70 / 0.68 | 0.66 / 0.70 / 0.68 |
| Hallucinated entities (of predicted) | 3 / 172 | 3 / 172 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 16.7% (5/30) | 16.7% (5/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.79 | 1.00 / 0.79 |
| Abstention null entity P / R | 1.00 / 0.98 | 1.00 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 4) | 0 / 0 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.83 s, p90 1.46 s, total 151.6 s. Output tokens p50 78, p90 139, max 166, mean 91.7; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: injection_not_flagged 4, value_not_in_evidence 3, schema_invalid 3, cost_unverifiable 2, explicit_intent_unsupported 2, ambiguity_inconsistent 2, date_mismatch 1

Validator error codes, NORMALIZED: injection_not_flagged 4, value_not_in_evidence 3, schema_invalid 3, cost_unverifiable 2, explicit_intent_unsupported 2, ambiguity_inconsistent 2, date_mismatch 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 21/29 | 21/29 |
| completed_vs_evidence | 10/19 | 10/19 |
| contradiction | 0/10 | 0/10 |
| explicit_user_plan | 21/24 | 21/24 |
| grounded_extraction | 12/35 | 12/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 8/15 | 8/15 |

Metric definitions: module docstring of rb/eval.py.
