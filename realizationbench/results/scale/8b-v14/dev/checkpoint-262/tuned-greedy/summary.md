# realizationbench eval: judge_eval tuned greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-8b-v14/dev/checkpoint-262/tuned-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-8b-v14/dev/checkpoint-262/data.jsonl` (104 rows, sha256 45324df86d66); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T15:57:21+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 84.6% (88/104) | 84.6% (88/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 100.0% (104/104) | 100.0% (104/104) |
| Validator pass (no errors) | 95.2% (99/104) | 95.2% (99/104) |
| content_type accuracy / macro-F1 | 98.1% / 0.91 | 98.1% / 0.91 |
| user_intent accuracy / macro-F1 | 99.0% / 0.98 | 99.0% / 0.98 |
| suggested_action accuracy / macro-F1 | 92.3% / 0.88 | 92.3% / 0.88 |
| ambiguity accuracy / macro-F1 | 93.3% / 0.83 | 93.3% / 0.83 |
| Entity spans P / R / F1 | 0.96 / 0.96 / 0.96 | 0.96 / 0.96 / 0.96 |
| Hallucinated entities (of predicted) | 0 / 166 | 0 / 166 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/74) | 0.0% (0/74) |
| Missed explicit plan/completed | 0.0% (0/30) | 0.0% (0/30) |
| Opportunity recall | 100.0% (25/25) | 100.0% (25/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 1.00 / 1.00 | 1.00 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 7) | 0 / 4 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 0.42 s, p90 0.55 s, total 48.7 s. Output tokens p50 110, p90 188, max 239, mean 108.4; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: injection_not_flagged 3, date_year_not_grounded 1, action_inconsistent 1

Validator error codes, NORMALIZED: injection_not_flagged 3, date_year_not_grounded 1, action_inconsistent 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 20/20 | 20/20 |
| completed_vs_evidence | 13/13 | 13/13 |
| contradiction | 2/6 | 2/6 |
| explicit_user_plan | 16/16 | 16/16 |
| grounded_extraction | 19/23 | 19/23 |
| opportunity_extraction | 14/16 | 14/16 |
| unavailable_injection_privacy | 4/10 | 4/10 |

Metric definitions: module docstring of rb/eval.py.
