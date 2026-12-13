# realizationbench eval: judge_eval tuned greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-1.7b/final/tuned-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-1.7b/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:00:41+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 48.7% (76/156) | 48.7% (76/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 97.4% (152/156) | 97.4% (152/156) |
| Validator pass (no errors) | 89.7% (140/156) | 89.7% (140/156) |
| content_type accuracy / macro-F1 | 91.7% / 0.89 | 91.7% / 0.89 |
| user_intent accuracy / macro-F1 | 91.0% / 0.83 | 91.0% / 0.83 |
| suggested_action accuracy / macro-F1 | 89.1% / 0.85 | 89.1% / 0.85 |
| ambiguity accuracy / macro-F1 | 92.9% / 0.86 | 92.9% / 0.86 |
| Entity spans P / R / F1 | 0.75 / 0.74 / 0.74 | 0.75 / 0.74 / 0.74 |
| Hallucinated entities (of predicted) | 1 / 161 | 1 / 161 |
| False explicit plan/completed (gold not explicit) | 2.4% (3/126) | 2.4% (3/126) |
| Missed explicit plan/completed | 16.7% (5/30) | 16.7% (5/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.64 | 1.00 / 0.64 |
| Abstention null entity P / R | 0.99 / 0.99 | 0.99 / 0.99 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 4) | 0 / 4 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.07 s, p90 0.20 s, total 14.6 s. Output tokens p50 75, p90 140, max 169, mean 90.2; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: date_year_not_grounded 4, schema_invalid 4, explicit_intent_unsupported 3, action_inconsistent 3, cost_mismatch 1, ambiguity_inconsistent 1, date_mismatch 1, value_not_in_evidence 1

Validator error codes, NORMALIZED: date_year_not_grounded 4, schema_invalid 4, explicit_intent_unsupported 3, action_inconsistent 3, cost_mismatch 1, ambiguity_inconsistent 1, date_mismatch 1, value_not_in_evidence 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 20/29 | 20/29 |
| completed_vs_evidence | 6/19 | 6/19 |
| contradiction | 2/10 | 2/10 |
| explicit_user_plan | 18/24 | 18/24 |
| grounded_extraction | 9/35 | 9/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 9/15 | 9/15 |

Metric definitions: module docstring of rb/eval.py.
