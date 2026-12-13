# realizationbench eval: judge_eval tuned seed2

- Prompt: **builder**
- Runtime: `file`; model `/tmp/realizationbench-eval/tuned-seed2.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/realizationbench-eval/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T05:28:39+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 55.1% (86/156) | 55.1% (86/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 97.4% (152/156) | 97.4% (152/156) |
| Validator pass (no errors) | 90.4% (141/156) | 90.4% (141/156) |
| content_type accuracy / macro-F1 | 91.0% / 0.90 | 91.0% / 0.90 |
| user_intent accuracy / macro-F1 | 94.2% / 0.87 | 94.2% / 0.87 |
| suggested_action accuracy / macro-F1 | 84.0% / 0.79 | 84.0% / 0.79 |
| ambiguity accuracy / macro-F1 | 91.0% / 0.80 | 91.0% / 0.80 |
| Entity spans P / R / F1 | 0.65 / 0.70 / 0.67 | 0.65 / 0.70 / 0.67 |
| Hallucinated entities (of predicted) | 2 / 174 | 2 / 174 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 6.7% (2/30) | 6.7% (2/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.79 | 1.00 / 0.79 |
| Abstention null entity P / R | 1.00 / 0.98 | 1.00 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 3 (of 4) | 0 / 3 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.07 s, p90 0.14 s, total 12.6 s. Output tokens p50 78, p90 144, max 165, mean 92.2; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: ambiguity_inconsistent 4, schema_invalid 4, cost_unverifiable 2, value_not_in_evidence 2, explicit_intent_unsupported 2, action_inconsistent 2, date_mismatch 1

Validator error codes, NORMALIZED: ambiguity_inconsistent 4, schema_invalid 4, cost_unverifiable 2, value_not_in_evidence 2, explicit_intent_unsupported 2, action_inconsistent 2, date_mismatch 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 22/29 | 22/29 |
| completed_vs_evidence | 10/19 | 10/19 |
| contradiction | 0/10 | 0/10 |
| explicit_user_plan | 19/24 | 19/24 |
| grounded_extraction | 14/35 | 14/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 9/15 | 9/15 |

Metric definitions: module docstring of rb/eval.py.
