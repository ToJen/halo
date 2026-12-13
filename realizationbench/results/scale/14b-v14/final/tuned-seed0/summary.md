# realizationbench eval: judge_eval tuned seed0

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-14b-v14/final/tuned-seed0.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-14b-v14/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T16:11:10+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 66.7% (104/156) | 66.7% (104/156) |
| JSON parse | 99.4% (155/156) | 100.0% (156/156) |
| Schema valid | 95.5% (149/156) | 95.5% (149/156) |
| Validator pass (no errors) | 92.9% (145/156) | 92.9% (145/156) |
| content_type accuracy / macro-F1 | 94.9% / 0.93 | 95.5% / 0.93 |
| user_intent accuracy / macro-F1 | 97.4% / 0.98 | 97.4% / 0.98 |
| suggested_action accuracy / macro-F1 | 91.0% / 0.90 | 91.0% / 0.90 |
| ambiguity accuracy / macro-F1 | 93.6% / 0.91 | 93.6% / 0.91 |
| Entity spans P / R / F1 | 0.79 / 0.82 / 0.81 | 0.78 / 0.82 / 0.80 |
| Hallucinated entities (of predicted) | 0 / 168 | 0 / 170 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 6.7% (2/30) | 6.7% (2/30) |
| Opportunity recall | 96.4% (27/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.71 | 1.00 / 0.71 |
| Abstention null entity P / R | 1.00 / 0.98 | 1.00 / 0.99 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 4) | 0 / 4 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.15 s, p90 0.33 s, total 28.5 s. Output tokens p50 75, p90 143, max 170, mean 90.3; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: {'first_object': 1}.

Validator error codes, RAW: schema_invalid 6, ambiguity_inconsistent 2, action_inconsistent 1, date_year_not_grounded 1

Validator error codes, NORMALIZED: schema_invalid 7, ambiguity_inconsistent 2, action_inconsistent 1, date_year_not_grounded 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 18/29 | 18/29 |
| completed_vs_evidence | 10/19 | 10/19 |
| contradiction | 7/10 | 7/10 |
| explicit_user_plan | 20/24 | 20/24 |
| grounded_extraction | 26/35 | 26/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 11/15 | 11/15 |

Metric definitions: module docstring of rb/eval.py.
