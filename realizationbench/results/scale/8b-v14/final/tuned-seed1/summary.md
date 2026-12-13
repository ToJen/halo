# realizationbench eval: judge_eval tuned seed1

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-8b-v14/final/tuned-seed1.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-8b-v14/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T16:06:26+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 75.6% (118/156) | 75.6% (118/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 98.7% (154/156) | 98.7% (154/156) |
| Validator pass (no errors) | 97.4% (152/156) | 97.4% (152/156) |
| content_type accuracy / macro-F1 | 97.4% / 0.98 | 97.4% / 0.98 |
| user_intent accuracy / macro-F1 | 95.5% / 0.86 | 95.5% / 0.86 |
| suggested_action accuracy / macro-F1 | 94.2% / 0.92 | 94.2% / 0.92 |
| ambiguity accuracy / macro-F1 | 98.7% / 0.98 | 98.7% / 0.98 |
| Entity spans P / R / F1 | 0.85 / 0.82 / 0.83 | 0.85 / 0.82 / 0.83 |
| Hallucinated entities (of predicted) | 2 / 157 | 2 / 157 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 6.7% (2/30) | 6.7% (2/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 0.93 / 0.93 | 0.93 / 0.93 |
| Abstention null entity P / R | 0.99 / 1.00 | 0.99 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 4) | 0 / 4 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.13 s, p90 0.28 s, total 24.5 s. Output tokens p50 74, p90 139, max 164, mean 88.0; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: schema_invalid 2, action_inconsistent 1, evidence_not_substring 1

Validator error codes, NORMALIZED: schema_invalid 2, action_inconsistent 1, evidence_not_substring 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 25/29 | 25/29 |
| completed_vs_evidence | 11/19 | 11/19 |
| contradiction | 9/10 | 9/10 |
| explicit_user_plan | 24/24 | 24/24 |
| grounded_extraction | 23/35 | 23/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 14/15 | 14/15 |

Metric definitions: module docstring of rb/eval.py.
