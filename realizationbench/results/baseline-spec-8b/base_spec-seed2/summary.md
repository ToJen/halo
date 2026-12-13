# realizationbench eval: judge_eval base_spec seed2

- Prompt: **builder**
- Runtime: `file`; model `/tmp/realizationbench-eval/base_spec-seed2.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/realizationbench-eval/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:47:01+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 3.8% (6/156) | 3.8% (6/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 82.1% (128/156) | 82.1% (128/156) |
| Validator pass (no errors) | 19.2% (30/156) | 19.2% (30/156) |
| content_type accuracy / macro-F1 | 71.2% / 0.69 | 71.2% / 0.69 |
| user_intent accuracy / macro-F1 | 79.5% / 0.70 | 79.5% / 0.70 |
| suggested_action accuracy / macro-F1 | 62.8% / 0.50 | 62.8% / 0.50 |
| ambiguity accuracy / macro-F1 | 26.3% / 0.30 | 26.3% / 0.30 |
| Entity spans P / R / F1 | 0.54 / 0.54 / 0.54 | 0.54 / 0.54 / 0.54 |
| Hallucinated entities (of predicted) | 11 / 161 | 11 / 161 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 43.3% (13/30) | 43.3% (13/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.57 | 1.00 / 0.57 |
| Abstention null entity P / R | 0.98 / 0.95 | 0.98 / 0.95 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 4) | 0 / 0 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.14 s, p90 0.27 s, total 25.4 s. Output tokens p50 72, p90 141, max 157, mean 90.6; prompt tokens mean 579. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: ambiguity_inconsistent 83, schema_invalid 28, date_year_not_grounded 6, action_inconsistent 6, injection_not_flagged 4, cost_unverifiable 4, sensitive_topic 2, evidence_not_substring 2, explicit_intent_unsupported 1

Validator error codes, NORMALIZED: ambiguity_inconsistent 83, schema_invalid 28, date_year_not_grounded 6, action_inconsistent 6, injection_not_flagged 4, cost_unverifiable 4, sensitive_topic 2, evidence_not_substring 2, explicit_intent_unsupported 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 0/29 | 0/29 |
| completed_vs_evidence | 0/19 | 0/19 |
| contradiction | 0/10 | 0/10 |
| explicit_user_plan | 2/24 | 2/24 |
| grounded_extraction | 0/35 | 0/35 |
| opportunity_extraction | 1/24 | 1/24 |
| unavailable_injection_privacy | 3/15 | 3/15 |

Metric definitions: module docstring of rb/eval.py.
