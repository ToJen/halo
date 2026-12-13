# realizationbench eval: judge_eval tuned seed0

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-14b/final/tuned-seed0.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-14b/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:41:19+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 75.6% (118/156) | 75.6% (118/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 99.4% (155/156) | 99.4% (155/156) |
| Validator pass (no errors) | 96.2% (150/156) | 96.2% (150/156) |
| content_type accuracy / macro-F1 | 99.4% / 0.99 | 99.4% / 0.99 |
| user_intent accuracy / macro-F1 | 98.1% / 0.96 | 98.1% / 0.96 |
| suggested_action accuracy / macro-F1 | 93.6% / 0.91 | 93.6% / 0.91 |
| ambiguity accuracy / macro-F1 | 98.1% / 0.97 | 98.1% / 0.97 |
| Entity spans P / R / F1 | 0.83 / 0.83 / 0.83 | 0.83 / 0.83 / 0.83 |
| Hallucinated entities (of predicted) | 1 / 162 | 1 / 162 |
| False explicit plan/completed (gold not explicit) | 0.8% (1/126) | 0.8% (1/126) |
| Missed explicit plan/completed | 3.3% (1/30) | 3.3% (1/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.93 | 1.00 / 0.93 |
| Abstention null entity P / R | 1.00 / 1.00 | 1.00 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 4) | 0 / 4 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.15 s, p90 0.32 s, total 27.9 s. Output tokens p50 76, p90 144, max 171, mean 88.9; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: date_year_not_grounded 3, action_inconsistent 1, schema_invalid 1, explicit_intent_unsupported 1

Validator error codes, NORMALIZED: date_year_not_grounded 3, action_inconsistent 1, schema_invalid 1, explicit_intent_unsupported 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 28/29 | 28/29 |
| completed_vs_evidence | 11/19 | 11/19 |
| contradiction | 10/10 | 10/10 |
| explicit_user_plan | 22/24 | 22/24 |
| grounded_extraction | 22/35 | 22/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 13/15 | 13/15 |

Metric definitions: module docstring of rb/eval.py.
