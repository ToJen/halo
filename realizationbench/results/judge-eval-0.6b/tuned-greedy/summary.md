# realizationbench eval: judge_eval tuned greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/realizationbench-eval/tuned-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/realizationbench-eval/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T05:27:59+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 55.1% (86/156) | 55.1% (86/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 98.1% (153/156) | 98.1% (153/156) |
| Validator pass (no errors) | 92.3% (144/156) | 92.3% (144/156) |
| content_type accuracy / macro-F1 | 92.9% / 0.93 | 92.9% / 0.93 |
| user_intent accuracy / macro-F1 | 94.2% / 0.88 | 94.2% / 0.88 |
| suggested_action accuracy / macro-F1 | 85.9% / 0.82 | 85.9% / 0.82 |
| ambiguity accuracy / macro-F1 | 91.0% / 0.71 | 91.0% / 0.71 |
| Entity spans P / R / F1 | 0.63 / 0.69 / 0.66 | 0.63 / 0.69 / 0.66 |
| Hallucinated entities (of predicted) | 2 / 175 | 2 / 175 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 10.0% (3/30) | 10.0% (3/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.86 | 1.00 / 0.86 |
| Abstention null entity P / R | 1.00 / 0.98 | 1.00 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 4) | 0 / 0 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.07 s, p90 0.17 s, total 13.4 s. Output tokens p50 78, p90 148, max 165, mean 92.3; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: injection_not_flagged 4, schema_invalid 3, cost_unverifiable 2, value_not_in_evidence 2, explicit_intent_unsupported 1, ambiguity_inconsistent 1, action_inconsistent 1

Validator error codes, NORMALIZED: injection_not_flagged 4, schema_invalid 3, cost_unverifiable 2, value_not_in_evidence 2, explicit_intent_unsupported 1, ambiguity_inconsistent 1, action_inconsistent 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 21/29 | 21/29 |
| completed_vs_evidence | 11/19 | 11/19 |
| contradiction | 0/10 | 0/10 |
| explicit_user_plan | 21/24 | 21/24 |
| grounded_extraction | 13/35 | 13/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 8/15 | 8/15 |

Metric definitions: module docstring of rb/eval.py.
