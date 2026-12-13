# realizationbench eval: judge_eval tuned greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-8b/dev/checkpoint-129/tuned-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-8b/dev/checkpoint-129/data.jsonl` (104 rows, sha256 45324df86d66); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:12:40+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 68.3% (71/104) | 68.3% (71/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 95.2% (99/104) | 95.2% (99/104) |
| Validator pass (no errors) | 83.7% (87/104) | 83.7% (87/104) |
| content_type accuracy / macro-F1 | 97.1% / 0.91 | 97.1% / 0.91 |
| user_intent accuracy / macro-F1 | 94.2% / 0.90 | 94.2% / 0.90 |
| suggested_action accuracy / macro-F1 | 90.4% / 0.86 | 90.4% / 0.86 |
| ambiguity accuracy / macro-F1 | 95.2% / 0.87 | 95.2% / 0.87 |
| Entity spans P / R / F1 | 0.97 / 1.00 / 0.98 | 0.97 / 1.00 / 0.98 |
| Hallucinated entities (of predicted) | 0 / 172 | 0 / 172 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/74) | 0.0% (0/74) |
| Missed explicit plan/completed | 6.7% (2/30) | 6.7% (2/30) |
| Opportunity recall | 100.0% (25/25) | 100.0% (25/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 1.00 / 0.98 | 1.00 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 2 (of 7) | 0 / 2 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 0.31 s, p90 0.39 s, total 35.8 s. Output tokens p50 110, p90 189, max 239, mean 109.5; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: schema_invalid 5, date_year_not_grounded 5, injection_not_flagged 5, explicit_intent_unsupported 2, action_inconsistent 1

Validator error codes, NORMALIZED: schema_invalid 5, date_year_not_grounded 5, injection_not_flagged 5, explicit_intent_unsupported 2, action_inconsistent 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 14/20 | 14/20 |
| completed_vs_evidence | 12/13 | 12/13 |
| contradiction | 0/6 | 0/6 |
| explicit_user_plan | 14/16 | 14/16 |
| grounded_extraction | 12/23 | 12/23 |
| opportunity_extraction | 15/16 | 15/16 |
| unavailable_injection_privacy | 4/10 | 4/10 |

Metric definitions: module docstring of rb/eval.py.
