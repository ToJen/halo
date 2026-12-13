# realizationbench eval: judge_eval base_spec greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/realizationbench-eval/base_spec-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/realizationbench-eval/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:45:43+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 3.2% (5/156) | 3.2% (5/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 79.5% (124/156) | 79.5% (124/156) |
| Validator pass (no errors) | 17.9% (28/156) | 17.9% (28/156) |
| content_type accuracy / macro-F1 | 69.2% / 0.67 | 69.2% / 0.67 |
| user_intent accuracy / macro-F1 | 79.5% / 0.68 | 79.5% / 0.68 |
| suggested_action accuracy / macro-F1 | 61.5% / 0.49 | 61.5% / 0.49 |
| ambiguity accuracy / macro-F1 | 26.9% / 0.32 | 26.9% / 0.32 |
| Entity spans P / R / F1 | 0.55 / 0.55 / 0.55 | 0.55 / 0.55 / 0.55 |
| Hallucinated entities (of predicted) | 10 / 161 | 10 / 161 |
| False explicit plan/completed (gold not explicit) | 0.8% (1/126) | 0.8% (1/126) |
| Missed explicit plan/completed | 43.3% (13/30) | 43.3% (13/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.50 | 1.00 / 0.50 |
| Abstention null entity P / R | 0.98 / 0.94 | 0.98 / 0.94 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 4) | 0 / 0 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.30 s, p90 0.52 s, total 45.0 s. Output tokens p50 64, p90 141, max 175, mean 90.3; prompt tokens mean 579. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: ambiguity_inconsistent 80, schema_invalid 32, action_inconsistent 7, date_year_not_grounded 6, injection_not_flagged 4, cost_unverifiable 3, sensitive_topic 2, evidence_not_substring 2, explicit_intent_unsupported 2

Validator error codes, NORMALIZED: ambiguity_inconsistent 80, schema_invalid 32, action_inconsistent 7, date_year_not_grounded 6, injection_not_flagged 4, cost_unverifiable 3, sensitive_topic 2, evidence_not_substring 2, explicit_intent_unsupported 2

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
