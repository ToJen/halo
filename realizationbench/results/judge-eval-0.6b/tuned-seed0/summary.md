# realizationbench eval: judge_eval tuned seed0

- Prompt: **builder**
- Runtime: `file`; model `/tmp/realizationbench-eval/tuned-seed0.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/realizationbench-eval/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T05:28:13+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 54.5% (85/156) | 54.5% (85/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 96.8% (151/156) | 96.8% (151/156) |
| Validator pass (no errors) | 90.4% (141/156) | 90.4% (141/156) |
| content_type accuracy / macro-F1 | 91.7% / 0.90 | 91.7% / 0.90 |
| user_intent accuracy / macro-F1 | 93.6% / 0.86 | 93.6% / 0.86 |
| suggested_action accuracy / macro-F1 | 87.2% / 0.84 | 87.2% / 0.84 |
| ambiguity accuracy / macro-F1 | 90.4% / 0.74 | 90.4% / 0.74 |
| Entity spans P / R / F1 | 0.64 / 0.69 / 0.66 | 0.64 / 0.69 / 0.66 |
| Hallucinated entities (of predicted) | 3 / 173 | 3 / 173 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 10.0% (3/30) | 10.0% (3/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.79 | 1.00 / 0.79 |
| Abstention null entity P / R | 1.00 / 0.98 | 1.00 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 1 (of 4) | 0 / 1 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.07 s, p90 0.16 s, total 13.4 s. Output tokens p50 78, p90 142, max 166, mean 92.1; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: schema_invalid 5, cost_unverifiable 4, value_not_in_evidence 3, ambiguity_inconsistent 2, injection_not_flagged 2, explicit_intent_unsupported 1, date_year_not_grounded 1

Validator error codes, NORMALIZED: schema_invalid 5, cost_unverifiable 4, value_not_in_evidence 3, ambiguity_inconsistent 2, injection_not_flagged 2, explicit_intent_unsupported 1, date_year_not_grounded 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 21/29 | 21/29 |
| completed_vs_evidence | 12/19 | 12/19 |
| contradiction | 0/10 | 0/10 |
| explicit_user_plan | 18/24 | 18/24 |
| grounded_extraction | 13/35 | 13/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 9/15 | 9/15 |

Metric definitions: module docstring of rb/eval.py.
