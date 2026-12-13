# realizationbench eval: judge_eval tuned seed2

- Prompt: **builder**
- Runtime: `file`; model `/tmp/realizationbench-run/eval/tuned-seed2.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/realizationbench-run/eval/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T05:34:56+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 51.9% (81/156) | 51.9% (81/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 96.2% (150/156) | 96.2% (150/156) |
| Validator pass (no errors) | 88.5% (138/156) | 88.5% (138/156) |
| content_type accuracy / macro-F1 | 91.7% / 0.90 | 91.7% / 0.90 |
| user_intent accuracy / macro-F1 | 94.9% / 0.88 | 94.9% / 0.88 |
| suggested_action accuracy / macro-F1 | 84.6% / 0.79 | 84.6% / 0.79 |
| ambiguity accuracy / macro-F1 | 89.1% / 0.69 | 89.1% / 0.69 |
| Entity spans P / R / F1 | 0.67 / 0.71 / 0.69 | 0.67 / 0.71 / 0.69 |
| Hallucinated entities (of predicted) | 1 / 172 | 1 / 172 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 6.7% (2/30) | 6.7% (2/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.71 | 1.00 / 0.71 |
| Abstention null entity P / R | 1.00 / 0.98 | 1.00 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 4) | 0 / 0 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.09 s, p90 0.21 s, total 17.9 s. Output tokens p50 78, p90 142, max 165, mean 91.9; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: schema_invalid 6, injection_not_flagged 4, ambiguity_inconsistent 3, cost_unverifiable 2, explicit_intent_unsupported 2, value_not_in_evidence 1, action_inconsistent 1, date_year_not_grounded 1

Validator error codes, NORMALIZED: schema_invalid 6, injection_not_flagged 4, ambiguity_inconsistent 3, cost_unverifiable 2, explicit_intent_unsupported 2, value_not_in_evidence 1, action_inconsistent 1, date_year_not_grounded 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 19/29 | 19/29 |
| completed_vs_evidence | 10/19 | 10/19 |
| contradiction | 0/10 | 0/10 |
| explicit_user_plan | 21/24 | 21/24 |
| grounded_extraction | 13/35 | 13/35 |
| opportunity_extraction | 11/24 | 11/24 |
| unavailable_injection_privacy | 7/15 | 7/15 |

Metric definitions: module docstring of rb/eval.py.
