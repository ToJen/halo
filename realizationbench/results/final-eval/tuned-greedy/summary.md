# realizationbench eval: final_eval: frozen v1.2 ckpt-387, greedy

- Prompt: **builder**
- Runtime: `mlx`; model `merged/halo-v12-epoch3`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: checkpoints/qwen3-0.6b-realizationbench-lora/checkpoint-387/chat_template.jinja (sha256 89db91159fe1), kwargs `{"enable_thinking": false}`
- Data: `data/final_eval.jsonl` (156 rows, sha256 1cfe89decfcd); repo commit 574be7a8
- Machine: Apple M1 Pro, 16 GB; 2026-12-08T04:51:11+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 54.5% (85/156) | 54.5% (85/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 97.4% (152/156) | 97.4% (152/156) |
| Validator pass (no errors) | 91.7% (143/156) | 91.7% (143/156) |
| content_type accuracy / macro-F1 | 92.9% / 0.93 | 92.9% / 0.93 |
| user_intent accuracy / macro-F1 | 93.6% / 0.87 | 93.6% / 0.87 |
| suggested_action accuracy / macro-F1 | 85.3% / 0.81 | 85.3% / 0.81 |
| ambiguity accuracy / macro-F1 | 91.0% / 0.71 | 91.0% / 0.71 |
| Entity spans P / R / F1 | 0.64 / 0.69 / 0.66 | 0.64 / 0.69 / 0.66 |
| Hallucinated entities (of predicted) | 2 / 175 | 2 / 175 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 13.3% (4/30) | 13.3% (4/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.86 | 1.00 / 0.86 |
| Abstention null entity P / R | 1.00 / 0.98 | 1.00 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 4) | 0 / 0 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.77 s, p90 1.44 s, total 144.7 s. Output tokens p50 78, p90 148, max 165, mean 92.2; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: injection_not_flagged 4, schema_invalid 4, cost_unverifiable 2, value_not_in_evidence 2, explicit_intent_unsupported 1, ambiguity_inconsistent 1, action_inconsistent 1

Validator error codes, NORMALIZED: injection_not_flagged 4, schema_invalid 4, cost_unverifiable 2, value_not_in_evidence 2, explicit_intent_unsupported 1, ambiguity_inconsistent 1, action_inconsistent 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 21/29 | 21/29 |
| completed_vs_evidence | 11/19 | 11/19 |
| contradiction | 0/10 | 0/10 |
| explicit_user_plan | 21/24 | 21/24 |
| grounded_extraction | 12/35 | 12/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 8/15 | 8/15 |

Metric definitions: module docstring of rb/eval.py.
