# realizationbench eval: judge_eval tuned seed1

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-4b-v13/final/tuned-seed1.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-4b-v13/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:25:05+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 69.9% (109/156) | 69.9% (109/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 100.0% (156/156) | 100.0% (156/156) |
| Validator pass (no errors) | 96.2% (150/156) | 96.2% (150/156) |
| content_type accuracy / macro-F1 | 97.4% / 0.96 | 97.4% / 0.96 |
| user_intent accuracy / macro-F1 | 93.6% / 0.83 | 93.6% / 0.83 |
| suggested_action accuracy / macro-F1 | 92.3% / 0.89 | 92.3% / 0.89 |
| ambiguity accuracy / macro-F1 | 96.2% / 0.90 | 96.2% / 0.90 |
| Entity spans P / R / F1 | 0.82 / 0.79 / 0.80 | 0.82 / 0.79 / 0.80 |
| Hallucinated entities (of predicted) | 1 / 157 | 1 / 157 |
| False explicit plan/completed (gold not explicit) | 0.8% (1/126) | 0.8% (1/126) |
| Missed explicit plan/completed | 16.7% (5/30) | 16.7% (5/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.93 | 1.00 / 0.93 |
| Abstention null entity P / R | 0.99 / 1.00 | 0.99 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 2 (of 4) | 0 / 2 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.08 s, p90 0.22 s, total 16.4 s. Output tokens p50 76, p90 139, max 168, mean 88.1; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: explicit_intent_unsupported 2, injection_not_flagged 2, evidence_not_substring 1, ambiguity_inconsistent 1

Validator error codes, NORMALIZED: explicit_intent_unsupported 2, injection_not_flagged 2, evidence_not_substring 1, ambiguity_inconsistent 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 27/29 | 27/29 |
| completed_vs_evidence | 12/19 | 12/19 |
| contradiction | 9/10 | 9/10 |
| explicit_user_plan | 19/24 | 19/24 |
| grounded_extraction | 19/35 | 19/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 11/15 | 11/15 |

Metric definitions: module docstring of rb/eval.py.
