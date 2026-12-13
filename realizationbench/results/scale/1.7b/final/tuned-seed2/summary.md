# realizationbench eval: judge_eval tuned seed2

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-1.7b/final/tuned-seed2.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-1.7b/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:01:22+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 50.0% (78/156) | 50.0% (78/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 98.1% (153/156) | 98.1% (153/156) |
| Validator pass (no errors) | 91.0% (142/156) | 91.0% (142/156) |
| content_type accuracy / macro-F1 | 91.0% / 0.88 | 91.0% / 0.88 |
| user_intent accuracy / macro-F1 | 91.7% / 0.86 | 91.7% / 0.86 |
| suggested_action accuracy / macro-F1 | 89.1% / 0.87 | 89.1% / 0.87 |
| ambiguity accuracy / macro-F1 | 91.7% / 0.83 | 91.7% / 0.83 |
| Entity spans P / R / F1 | 0.74 / 0.74 / 0.74 | 0.74 / 0.74 / 0.74 |
| Hallucinated entities (of predicted) | 0 / 162 | 0 / 162 |
| False explicit plan/completed (gold not explicit) | 2.4% (3/126) | 2.4% (3/126) |
| Missed explicit plan/completed | 13.3% (4/30) | 13.3% (4/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.57 | 1.00 / 0.57 |
| Abstention null entity P / R | 0.99 / 0.99 | 0.99 / 0.99 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 4) | 0 / 4 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.07 s, p90 0.16 s, total 13.5 s. Output tokens p50 76, p90 140, max 169, mean 90.2; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: date_year_not_grounded 4, explicit_intent_unsupported 3, schema_invalid 3, action_inconsistent 2, cost_mismatch 1, ambiguity_inconsistent 1

Validator error codes, NORMALIZED: date_year_not_grounded 4, explicit_intent_unsupported 3, schema_invalid 3, action_inconsistent 2, cost_mismatch 1, ambiguity_inconsistent 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 17/29 | 17/29 |
| completed_vs_evidence | 7/19 | 7/19 |
| contradiction | 4/10 | 4/10 |
| explicit_user_plan | 19/24 | 19/24 |
| grounded_extraction | 10/35 | 10/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 9/15 | 9/15 |

Metric definitions: module docstring of rb/eval.py.
