# realizationbench eval: judge_eval tuned greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-1.7b/dev/checkpoint-129/tuned-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-1.7b/dev/checkpoint-129/data.jsonl` (104 rows, sha256 45324df86d66); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T13:57:11+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 51.9% (54/104) | 51.9% (54/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 94.2% (98/104) | 94.2% (98/104) |
| Validator pass (no errors) | 75.0% (78/104) | 75.0% (78/104) |
| content_type accuracy / macro-F1 | 91.3% / 0.87 | 91.3% / 0.87 |
| user_intent accuracy / macro-F1 | 81.7% / 0.72 | 81.7% / 0.72 |
| suggested_action accuracy / macro-F1 | 81.7% / 0.71 | 81.7% / 0.71 |
| ambiguity accuracy / macro-F1 | 84.6% / 0.53 | 84.6% / 0.53 |
| Entity spans P / R / F1 | 0.93 / 0.96 / 0.94 | 0.93 / 0.96 / 0.94 |
| Hallucinated entities (of predicted) | 8 / 171 | 8 / 171 |
| False explicit plan/completed (gold not explicit) | 1.4% (1/74) | 1.4% (1/74) |
| Missed explicit plan/completed | 26.7% (8/30) | 26.7% (8/30) |
| Opportunity recall | 80.0% (20/25) | 80.0% (20/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 0.99 / 0.98 | 0.99 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 7) | 0 / 0 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 0.30 s, p90 0.39 s, total 35.1 s. Output tokens p50 108, p90 191, max 236, mean 108.9; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: value_not_in_evidence 7, injection_not_flagged 7, cost_mismatch 6, schema_invalid 6, explicit_intent_unsupported 3, ambiguity_inconsistent 1, date_year_not_grounded 1, evidence_not_substring 1

Validator error codes, NORMALIZED: value_not_in_evidence 7, injection_not_flagged 7, cost_mismatch 6, schema_invalid 6, explicit_intent_unsupported 3, ambiguity_inconsistent 1, date_year_not_grounded 1, evidence_not_substring 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 11/20 | 11/20 |
| completed_vs_evidence | 10/13 | 10/13 |
| contradiction | 0/6 | 0/6 |
| explicit_user_plan | 12/16 | 12/16 |
| grounded_extraction | 9/23 | 9/23 |
| opportunity_extraction | 11/16 | 11/16 |
| unavailable_injection_privacy | 1/10 | 1/10 |

Metric definitions: module docstring of rb/eval.py.
