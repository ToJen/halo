# realizationbench eval: judge_eval tuned greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-4b/dev/checkpoint-129/tuned-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-4b/dev/checkpoint-129/data.jsonl` (104 rows, sha256 45324df86d66); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T13:58:43+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 65.4% (68/104) | 65.4% (68/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 96.2% (100/104) | 96.2% (100/104) |
| Validator pass (no errors) | 85.6% (89/104) | 85.6% (89/104) |
| content_type accuracy / macro-F1 | 98.1% / 0.96 | 98.1% / 0.96 |
| user_intent accuracy / macro-F1 | 89.4% / 0.89 | 89.4% / 0.89 |
| suggested_action accuracy / macro-F1 | 86.5% / 0.74 | 86.5% / 0.74 |
| ambiguity accuracy / macro-F1 | 87.5% / 0.57 | 87.5% / 0.57 |
| Entity spans P / R / F1 | 0.96 / 0.96 / 0.96 | 0.96 / 0.96 / 0.96 |
| Hallucinated entities (of predicted) | 1 / 167 | 1 / 167 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/74) | 0.0% (0/74) |
| Missed explicit plan/completed | 33.3% (10/30) | 33.3% (10/30) |
| Opportunity recall | 100.0% (25/25) | 100.0% (25/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 0.99 / 0.98 | 0.99 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 7) | 0 / 0 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 0.36 s, p90 0.45 s, total 41.2 s. Output tokens p50 104, p90 188, max 240, mean 107.8; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: injection_not_flagged 7, schema_invalid 4, date_year_not_grounded 3, value_not_in_evidence 1

Validator error codes, NORMALIZED: injection_not_flagged 7, schema_invalid 4, date_year_not_grounded 3, value_not_in_evidence 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 17/20 | 17/20 |
| completed_vs_evidence | 13/13 | 13/13 |
| contradiction | 0/6 | 0/6 |
| explicit_user_plan | 14/16 | 14/16 |
| grounded_extraction | 8/23 | 8/23 |
| opportunity_extraction | 12/16 | 12/16 |
| unavailable_injection_privacy | 4/10 | 4/10 |

Metric definitions: module docstring of rb/eval.py.
