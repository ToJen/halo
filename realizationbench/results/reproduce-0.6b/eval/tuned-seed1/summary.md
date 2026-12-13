# realizationbench eval: judge_eval tuned seed1

- Prompt: **builder**
- Runtime: `file`; model `/tmp/realizationbench-run/eval/tuned-seed1.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/realizationbench-run/eval/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T05:34:38+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 57.1% (89/156) | 57.1% (89/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 98.7% (154/156) | 98.7% (154/156) |
| Validator pass (no errors) | 91.7% (143/156) | 91.7% (143/156) |
| content_type accuracy / macro-F1 | 92.9% / 0.93 | 92.9% / 0.93 |
| user_intent accuracy / macro-F1 | 94.9% / 0.88 | 94.9% / 0.88 |
| suggested_action accuracy / macro-F1 | 86.5% / 0.82 | 86.5% / 0.82 |
| ambiguity accuracy / macro-F1 | 91.0% / 0.71 | 91.0% / 0.71 |
| Entity spans P / R / F1 | 0.66 / 0.70 / 0.68 | 0.66 / 0.70 / 0.68 |
| Hallucinated entities (of predicted) | 3 / 172 | 3 / 172 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 6.7% (2/30) | 6.7% (2/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.79 | 1.00 / 0.79 |
| Abstention null entity P / R | 1.00 / 0.98 | 1.00 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 4) | 0 / 0 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.10 s, p90 0.21 s, total 18.1 s. Output tokens p50 78, p90 140, max 166, mean 91.8; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: injection_not_flagged 4, cost_unverifiable 3, value_not_in_evidence 2, explicit_intent_unsupported 2, schema_invalid 2, ambiguity_inconsistent 1, evidence_not_substring 1

Validator error codes, NORMALIZED: injection_not_flagged 4, cost_unverifiable 3, value_not_in_evidence 2, explicit_intent_unsupported 2, schema_invalid 2, ambiguity_inconsistent 1, evidence_not_substring 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 22/29 | 22/29 |
| completed_vs_evidence | 11/19 | 11/19 |
| contradiction | 0/10 | 0/10 |
| explicit_user_plan | 22/24 | 22/24 |
| grounded_extraction | 14/35 | 14/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 8/15 | 8/15 |

Metric definitions: module docstring of rb/eval.py.
