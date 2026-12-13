# realizationbench eval: judge_eval tuned seed1

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-14b-v13/final/tuned-seed1.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-14b-v13/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T15:58:11+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 63.5% (99/156) | 63.5% (99/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 99.4% (155/156) | 99.4% (155/156) |
| Validator pass (no errors) | 91.7% (143/156) | 91.7% (143/156) |
| content_type accuracy / macro-F1 | 99.4% / 1.00 | 99.4% / 1.00 |
| user_intent accuracy / macro-F1 | 94.2% / 0.88 | 94.2% / 0.88 |
| suggested_action accuracy / macro-F1 | 85.9% / 0.82 | 85.9% / 0.82 |
| ambiguity accuracy / macro-F1 | 94.2% / 0.84 | 94.2% / 0.84 |
| Entity spans P / R / F1 | 0.83 / 0.77 / 0.80 | 0.83 / 0.77 / 0.80 |
| Hallucinated entities (of predicted) | 0 / 151 | 0 / 151 |
| False explicit plan/completed (gold not explicit) | 1.6% (2/126) | 1.6% (2/126) |
| Missed explicit plan/completed | 10.0% (3/30) | 10.0% (3/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 1.00 | 1.00 / 1.00 |
| Abstention null entity P / R | 0.98 / 1.00 | 0.98 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 1 (of 4) | 0 / 1 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.16 s, p90 0.34 s, total 29.4 s. Output tokens p50 59, p90 142, max 171, mean 87.4; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: date_year_not_grounded 3, injection_not_flagged 3, explicit_intent_unsupported 2, action_inconsistent 2, ambiguity_inconsistent 2, schema_invalid 1

Validator error codes, NORMALIZED: date_year_not_grounded 3, injection_not_flagged 3, explicit_intent_unsupported 2, action_inconsistent 2, ambiguity_inconsistent 2, schema_invalid 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 28/29 | 28/29 |
| completed_vs_evidence | 8/19 | 8/19 |
| contradiction | 7/10 | 7/10 |
| explicit_user_plan | 20/24 | 20/24 |
| grounded_extraction | 17/35 | 17/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 7/15 | 7/15 |

Metric definitions: module docstring of rb/eval.py.
