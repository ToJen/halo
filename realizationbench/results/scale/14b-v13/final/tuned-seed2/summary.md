# realizationbench eval: judge_eval tuned seed2

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-14b-v13/final/tuned-seed2.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-14b-v13/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T15:58:41+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 66.7% (104/156) | 66.7% (104/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 100.0% (156/156) | 100.0% (156/156) |
| Validator pass (no errors) | 91.7% (143/156) | 91.7% (143/156) |
| content_type accuracy / macro-F1 | 100.0% / 1.00 | 100.0% / 1.00 |
| user_intent accuracy / macro-F1 | 94.9% / 0.91 | 94.9% / 0.91 |
| suggested_action accuracy / macro-F1 | 85.9% / 0.82 | 85.9% / 0.82 |
| ambiguity accuracy / macro-F1 | 92.9% / 0.82 | 92.9% / 0.82 |
| Entity spans P / R / F1 | 0.86 / 0.81 / 0.83 | 0.86 / 0.81 / 0.83 |
| Hallucinated entities (of predicted) | 0 / 152 | 0 / 152 |
| False explicit plan/completed (gold not explicit) | 2.4% (3/126) | 2.4% (3/126) |
| Missed explicit plan/completed | 10.0% (3/30) | 10.0% (3/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 1.00 | 1.00 / 1.00 |
| Abstention null entity P / R | 0.98 / 1.00 | 0.98 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 1 (of 4) | 0 / 1 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.16 s, p90 0.34 s, total 29.7 s. Output tokens p50 59, p90 143, max 171, mean 87.7; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: explicit_intent_unsupported 3, date_year_not_grounded 3, injection_not_flagged 3, action_inconsistent 2, ambiguity_inconsistent 2

Validator error codes, NORMALIZED: explicit_intent_unsupported 3, date_year_not_grounded 3, injection_not_flagged 3, action_inconsistent 2, ambiguity_inconsistent 2

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 29/29 | 29/29 |
| completed_vs_evidence | 10/19 | 10/19 |
| contradiction | 8/10 | 8/10 |
| explicit_user_plan | 20/24 | 20/24 |
| grounded_extraction | 18/35 | 18/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 7/15 | 7/15 |

Metric definitions: module docstring of rb/eval.py.
