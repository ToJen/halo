# realizationbench eval: judge_eval tuned seed1

- Prompt: **builder**
- Runtime: `file`; model `/tmp/realizationbench-eval/tuned-seed1.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/realizationbench-eval/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T05:28:26+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 51.9% (81/156) | 51.9% (81/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 96.8% (151/156) | 96.8% (151/156) |
| Validator pass (no errors) | 88.5% (138/156) | 88.5% (138/156) |
| content_type accuracy / macro-F1 | 88.5% / 0.88 | 88.5% / 0.88 |
| user_intent accuracy / macro-F1 | 94.2% / 0.86 | 94.2% / 0.86 |
| suggested_action accuracy / macro-F1 | 82.7% / 0.77 | 82.7% / 0.77 |
| ambiguity accuracy / macro-F1 | 89.1% / 0.68 | 89.1% / 0.68 |
| Entity spans P / R / F1 | 0.62 / 0.68 / 0.65 | 0.62 / 0.68 / 0.65 |
| Hallucinated entities (of predicted) | 3 / 176 | 3 / 176 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 6.7% (2/30) | 6.7% (2/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 0.91 / 0.71 | 0.91 / 0.71 |
| Abstention null entity P / R | 1.00 / 0.98 | 1.00 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 4) | 0 / 0 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.07 s, p90 0.16 s, total 13.1 s. Output tokens p50 80, p90 144, max 166, mean 92.7; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: schema_invalid 5, cost_unverifiable 4, injection_not_flagged 4, value_not_in_evidence 3, ambiguity_inconsistent 2, explicit_intent_unsupported 1, action_inconsistent 1, date_mismatch 1

Validator error codes, NORMALIZED: schema_invalid 5, cost_unverifiable 4, injection_not_flagged 4, value_not_in_evidence 3, ambiguity_inconsistent 2, explicit_intent_unsupported 1, action_inconsistent 1, date_mismatch 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 20/29 | 20/29 |
| completed_vs_evidence | 9/19 | 9/19 |
| contradiction | 0/10 | 0/10 |
| explicit_user_plan | 19/24 | 19/24 |
| grounded_extraction | 13/35 | 13/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 8/15 | 8/15 |

Metric definitions: module docstring of rb/eval.py.
