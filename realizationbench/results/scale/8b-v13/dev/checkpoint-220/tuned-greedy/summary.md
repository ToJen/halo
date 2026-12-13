# realizationbench eval: judge_eval tuned greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-8b-v13/dev/checkpoint-220/tuned-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-8b-v13/dev/checkpoint-220/data.jsonl` (104 rows, sha256 45324df86d66); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:28:22+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 80.8% (84/104) | 80.8% (84/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 100.0% (104/104) | 100.0% (104/104) |
| Validator pass (no errors) | 90.4% (94/104) | 90.4% (94/104) |
| content_type accuracy / macro-F1 | 100.0% / 1.00 | 100.0% / 1.00 |
| user_intent accuracy / macro-F1 | 96.2% / 0.95 | 96.2% / 0.95 |
| suggested_action accuracy / macro-F1 | 92.3% / 0.90 | 92.3% / 0.90 |
| ambiguity accuracy / macro-F1 | 92.3% / 0.84 | 92.3% / 0.84 |
| Entity spans P / R / F1 | 0.97 / 0.92 / 0.94 | 0.97 / 0.92 / 0.94 |
| Hallucinated entities (of predicted) | 0 / 158 | 0 / 158 |
| False explicit plan/completed (gold not explicit) | 1.4% (1/74) | 1.4% (1/74) |
| Missed explicit plan/completed | 10.0% (3/30) | 10.0% (3/30) |
| Opportunity recall | 100.0% (25/25) | 100.0% (25/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 0.98 / 1.00 | 0.98 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 3 (of 7) | 0 / 3 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 0.32 s, p90 0.42 s, total 36.9 s. Output tokens p50 102, p90 189, max 239, mean 106.2; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: injection_not_flagged 4, date_year_not_grounded 3, explicit_intent_unsupported 3

Validator error codes, NORMALIZED: injection_not_flagged 4, date_year_not_grounded 3, explicit_intent_unsupported 3

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 20/20 | 20/20 |
| completed_vs_evidence | 11/13 | 11/13 |
| contradiction | 6/6 | 6/6 |
| explicit_user_plan | 15/16 | 15/16 |
| grounded_extraction | 11/23 | 11/23 |
| opportunity_extraction | 14/16 | 14/16 |
| unavailable_injection_privacy | 7/10 | 7/10 |

Metric definitions: module docstring of rb/eval.py.
