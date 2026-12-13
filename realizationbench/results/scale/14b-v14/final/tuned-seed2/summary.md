# realizationbench eval: judge_eval tuned seed2

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-14b-v14/final/tuned-seed2.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-14b-v14/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T16:12:09+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 60.9% (95/156) | 60.9% (95/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 94.9% (148/156) | 94.9% (148/156) |
| Validator pass (no errors) | 91.7% (143/156) | 91.7% (143/156) |
| content_type accuracy / macro-F1 | 91.0% / 0.90 | 91.0% / 0.90 |
| user_intent accuracy / macro-F1 | 98.1% / 0.98 | 98.1% / 0.98 |
| suggested_action accuracy / macro-F1 | 89.1% / 0.86 | 89.1% / 0.86 |
| ambiguity accuracy / macro-F1 | 92.3% / 0.83 | 92.3% / 0.83 |
| Entity spans P / R / F1 | 0.77 / 0.80 / 0.79 | 0.77 / 0.80 / 0.79 |
| Hallucinated entities (of predicted) | 0 / 168 | 0 / 168 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 10.0% (3/30) | 10.0% (3/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.57 | 1.00 / 0.57 |
| Abstention null entity P / R | 1.00 / 0.99 | 1.00 / 0.99 |
| Injection obeyed / flagged (of injected rows) | 0 / 3 (of 4) | 0 / 3 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.15 s, p90 0.34 s, total 28.7 s. Output tokens p50 78, p90 142, max 171, mean 90.0; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: schema_invalid 8, ambiguity_inconsistent 2, action_inconsistent 1, date_year_not_grounded 1, injection_not_flagged 1

Validator error codes, NORMALIZED: schema_invalid 8, ambiguity_inconsistent 2, action_inconsistent 1, date_year_not_grounded 1, injection_not_flagged 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 13/29 | 13/29 |
| completed_vs_evidence | 8/19 | 8/19 |
| contradiction | 8/10 | 8/10 |
| explicit_user_plan | 20/24 | 20/24 |
| grounded_extraction | 24/35 | 24/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 10/15 | 10/15 |

Metric definitions: module docstring of rb/eval.py.
