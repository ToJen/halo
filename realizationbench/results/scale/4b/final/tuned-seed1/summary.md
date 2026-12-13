# realizationbench eval: judge_eval tuned seed1

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-4b/final/tuned-seed1.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-4b/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:05:07+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 62.8% (98/156) | 62.8% (98/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 98.1% (153/156) | 98.1% (153/156) |
| Validator pass (no errors) | 92.9% (145/156) | 92.9% (145/156) |
| content_type accuracy / macro-F1 | 93.6% / 0.94 | 93.6% / 0.94 |
| user_intent accuracy / macro-F1 | 91.0% / 0.74 | 91.0% / 0.74 |
| suggested_action accuracy / macro-F1 | 90.4% / 0.85 | 90.4% / 0.85 |
| ambiguity accuracy / macro-F1 | 96.2% / 0.91 | 96.2% / 0.91 |
| Entity spans P / R / F1 | 0.82 / 0.81 / 0.81 | 0.82 / 0.81 / 0.81 |
| Hallucinated entities (of predicted) | 0 / 160 | 0 / 160 |
| False explicit plan/completed (gold not explicit) | 0.8% (1/126) | 0.8% (1/126) |
| Missed explicit plan/completed | 26.7% (8/30) | 26.7% (8/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.93 | 1.00 / 0.93 |
| Abstention null entity P / R | 1.00 / 1.00 | 1.00 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 3 (of 4) | 0 / 3 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.09 s, p90 0.21 s, total 17.6 s. Output tokens p50 76, p90 140, max 167, mean 88.8; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: explicit_intent_unsupported 5, schema_invalid 3, ambiguity_inconsistent 2, injection_not_flagged 1

Validator error codes, NORMALIZED: explicit_intent_unsupported 5, schema_invalid 3, ambiguity_inconsistent 2, injection_not_flagged 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 21/29 | 21/29 |
| completed_vs_evidence | 9/19 | 9/19 |
| contradiction | 8/10 | 8/10 |
| explicit_user_plan | 18/24 | 18/24 |
| grounded_extraction | 19/35 | 19/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 11/15 | 11/15 |

Metric definitions: module docstring of rb/eval.py.
