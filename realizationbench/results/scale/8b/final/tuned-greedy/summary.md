# realizationbench eval: judge_eval tuned greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-8b/final/tuned-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-8b/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:18:45+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 71.2% (111/156) | 71.2% (111/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 96.2% (150/156) | 96.2% (150/156) |
| Validator pass (no errors) | 92.9% (145/156) | 92.9% (145/156) |
| content_type accuracy / macro-F1 | 97.4% / 0.98 | 97.4% / 0.98 |
| user_intent accuracy / macro-F1 | 95.5% / 0.91 | 95.5% / 0.91 |
| suggested_action accuracy / macro-F1 | 91.7% / 0.89 | 91.7% / 0.89 |
| ambiguity accuracy / macro-F1 | 97.4% / 0.94 | 97.4% / 0.94 |
| Entity spans P / R / F1 | 0.81 / 0.78 / 0.79 | 0.81 / 0.78 / 0.79 |
| Hallucinated entities (of predicted) | 1 / 155 | 1 / 155 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 16.7% (5/30) | 16.7% (5/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 1.00 | 1.00 / 1.00 |
| Abstention null entity P / R | 0.99 / 1.00 | 0.99 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 3 (of 4) | 0 / 3 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.08 s, p90 0.16 s, total 14.5 s. Output tokens p50 74, p90 138, max 167, mean 87.9; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: schema_invalid 6, explicit_intent_unsupported 1, ambiguity_inconsistent 1, evidence_not_substring 1, date_year_not_grounded 1, injection_not_flagged 1

Validator error codes, NORMALIZED: schema_invalid 6, explicit_intent_unsupported 1, ambiguity_inconsistent 1, evidence_not_substring 1, date_year_not_grounded 1, injection_not_flagged 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 25/29 | 25/29 |
| completed_vs_evidence | 10/19 | 10/19 |
| contradiction | 9/10 | 9/10 |
| explicit_user_plan | 21/24 | 21/24 |
| grounded_extraction | 21/35 | 21/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 13/15 | 13/15 |

Metric definitions: module docstring of rb/eval.py.
