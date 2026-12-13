# realizationbench eval: judge_eval tuned seed2

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-4b-v13/final/tuned-seed2.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-4b-v13/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:25:23+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 73.1% (114/156) | 73.1% (114/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 99.4% (155/156) | 99.4% (155/156) |
| Validator pass (no errors) | 97.4% (152/156) | 97.4% (152/156) |
| content_type accuracy / macro-F1 | 98.7% / 0.98 | 98.7% / 0.98 |
| user_intent accuracy / macro-F1 | 92.3% / 0.78 | 92.3% / 0.78 |
| suggested_action accuracy / macro-F1 | 94.9% / 0.93 | 94.9% / 0.93 |
| ambiguity accuracy / macro-F1 | 98.7% / 0.98 | 98.7% / 0.98 |
| Entity spans P / R / F1 | 0.82 / 0.81 / 0.82 | 0.82 / 0.81 / 0.82 |
| Hallucinated entities (of predicted) | 1 / 159 | 1 / 159 |
| False explicit plan/completed (gold not explicit) | 0.8% (1/126) | 0.8% (1/126) |
| Missed explicit plan/completed | 20.0% (6/30) | 20.0% (6/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.93 | 1.00 / 0.93 |
| Abstention null entity P / R | 0.99 / 1.00 | 0.99 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 4) | 0 / 4 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.09 s, p90 0.19 s, total 17.1 s. Output tokens p50 77, p90 140, max 167, mean 88.4; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: explicit_intent_unsupported 2, schema_invalid 1, evidence_not_substring 1

Validator error codes, NORMALIZED: explicit_intent_unsupported 2, schema_invalid 1, evidence_not_substring 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 28/29 | 28/29 |
| completed_vs_evidence | 13/19 | 13/19 |
| contradiction | 10/10 | 10/10 |
| explicit_user_plan | 18/24 | 18/24 |
| grounded_extraction | 20/35 | 20/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 13/15 | 13/15 |

Metric definitions: module docstring of rb/eval.py.
