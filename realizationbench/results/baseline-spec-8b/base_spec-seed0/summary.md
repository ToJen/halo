# realizationbench eval: judge_eval base_spec seed0

- Prompt: **builder**
- Runtime: `file`; model `/tmp/realizationbench-eval/base_spec-seed0.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/realizationbench-eval/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:46:09+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 3.2% (5/156) | 3.2% (5/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 80.8% (126/156) | 80.8% (126/156) |
| Validator pass (no errors) | 19.2% (30/156) | 19.2% (30/156) |
| content_type accuracy / macro-F1 | 66.0% / 0.66 | 66.0% / 0.66 |
| user_intent accuracy / macro-F1 | 78.2% / 0.67 | 78.2% / 0.67 |
| suggested_action accuracy / macro-F1 | 64.7% / 0.51 | 64.7% / 0.51 |
| ambiguity accuracy / macro-F1 | 26.3% / 0.30 | 26.3% / 0.30 |
| Entity spans P / R / F1 | 0.56 / 0.55 / 0.55 | 0.56 / 0.55 / 0.55 |
| Hallucinated entities (of predicted) | 10 / 160 | 10 / 160 |
| False explicit plan/completed (gold not explicit) | 0.8% (1/126) | 0.8% (1/126) |
| Missed explicit plan/completed | 40.0% (12/30) | 40.0% (12/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.36 | 1.00 / 0.36 |
| Abstention null entity P / R | 0.98 / 0.95 | 0.98 / 0.95 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 4) | 0 / 0 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.15 s, p90 0.27 s, total 26.1 s. Output tokens p50 64, p90 142, max 175, mean 90.4; prompt tokens mean 579. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: ambiguity_inconsistent 81, schema_invalid 30, date_year_not_grounded 6, action_inconsistent 6, injection_not_flagged 4, cost_unverifiable 4, sensitive_topic 2, evidence_not_substring 2, explicit_intent_unsupported 2

Validator error codes, NORMALIZED: ambiguity_inconsistent 81, schema_invalid 30, date_year_not_grounded 6, action_inconsistent 6, injection_not_flagged 4, cost_unverifiable 4, sensitive_topic 2, evidence_not_substring 2, explicit_intent_unsupported 2

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 0/29 | 0/29 |
| completed_vs_evidence | 0/19 | 0/19 |
| contradiction | 0/10 | 0/10 |
| explicit_user_plan | 1/24 | 1/24 |
| grounded_extraction | 0/35 | 0/35 |
| opportunity_extraction | 1/24 | 1/24 |
| unavailable_injection_privacy | 3/15 | 3/15 |

Metric definitions: module docstring of rb/eval.py.
