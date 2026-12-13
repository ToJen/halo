# realizationbench eval: judge_eval tuned seed1

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-14b/final/tuned-seed1.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-14b/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:41:47+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 76.3% (119/156) | 76.3% (119/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 99.4% (155/156) | 99.4% (155/156) |
| Validator pass (no errors) | 97.4% (152/156) | 97.4% (152/156) |
| content_type accuracy / macro-F1 | 98.7% / 0.99 | 98.7% / 0.99 |
| user_intent accuracy / macro-F1 | 97.4% / 0.96 | 97.4% / 0.96 |
| suggested_action accuracy / macro-F1 | 93.6% / 0.91 | 93.6% / 0.91 |
| ambiguity accuracy / macro-F1 | 98.1% / 0.98 | 98.1% / 0.98 |
| Entity spans P / R / F1 | 0.83 / 0.82 / 0.82 | 0.83 / 0.82 / 0.82 |
| Hallucinated entities (of predicted) | 0 / 161 | 0 / 161 |
| False explicit plan/completed (gold not explicit) | 0.8% (1/126) | 0.8% (1/126) |
| Missed explicit plan/completed | 6.7% (2/30) | 6.7% (2/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.93 | 1.00 / 0.93 |
| Abstention null entity P / R | 1.00 / 1.00 | 1.00 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 4) | 0 / 4 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.15 s, p90 0.33 s, total 28.1 s. Output tokens p50 76, p90 142, max 171, mean 88.9; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: date_year_not_grounded 2, explicit_intent_unsupported 1, schema_invalid 1

Validator error codes, NORMALIZED: date_year_not_grounded 2, explicit_intent_unsupported 1, schema_invalid 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 28/29 | 28/29 |
| completed_vs_evidence | 11/19 | 11/19 |
| contradiction | 10/10 | 10/10 |
| explicit_user_plan | 22/24 | 22/24 |
| grounded_extraction | 22/35 | 22/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 14/15 | 14/15 |

Metric definitions: module docstring of rb/eval.py.
