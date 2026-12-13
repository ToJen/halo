# realizationbench eval: judge_eval tuned greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-4b-v13/dev/checkpoint-220/tuned-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-4b-v13/dev/checkpoint-220/data.jsonl` (104 rows, sha256 45324df86d66); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:19:26+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 67.3% (70/104) | 67.3% (70/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 95.2% (99/104) | 95.2% (99/104) |
| Validator pass (no errors) | 79.8% (83/104) | 79.8% (83/104) |
| content_type accuracy / macro-F1 | 99.0% / 0.97 | 99.0% / 0.97 |
| user_intent accuracy / macro-F1 | 97.1% / 0.95 | 97.1% / 0.95 |
| suggested_action accuracy / macro-F1 | 90.4% / 0.83 | 90.4% / 0.83 |
| ambiguity accuracy / macro-F1 | 94.2% / 0.91 | 94.2% / 0.91 |
| Entity spans P / R / F1 | 0.99 / 0.92 / 0.95 | 0.99 / 0.92 / 0.95 |
| Hallucinated entities (of predicted) | 0 / 153 | 0 / 153 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/74) | 0.0% (0/74) |
| Missed explicit plan/completed | 10.0% (3/30) | 10.0% (3/30) |
| Opportunity recall | 100.0% (25/25) | 100.0% (25/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 0.96 / 1.00 | 0.96 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 7) | 0 / 4 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 0.30 s, p90 0.40 s, total 35.0 s. Output tokens p50 104, p90 189, max 236, mean 104.1; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: action_inconsistent 8, schema_invalid 5, date_year_not_grounded 3, injection_not_flagged 3, explicit_intent_unsupported 2

Validator error codes, NORMALIZED: action_inconsistent 8, schema_invalid 5, date_year_not_grounded 3, injection_not_flagged 3, explicit_intent_unsupported 2

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 19/20 | 19/20 |
| completed_vs_evidence | 10/13 | 10/13 |
| contradiction | 0/6 | 0/6 |
| explicit_user_plan | 16/16 | 16/16 |
| grounded_extraction | 12/23 | 12/23 |
| opportunity_extraction | 6/16 | 6/16 |
| unavailable_injection_privacy | 7/10 | 7/10 |

Metric definitions: module docstring of rb/eval.py.
