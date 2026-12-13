# realizationbench eval: judge_eval tuned seed1

- Prompt: **builder**
- Runtime: `file`; model `/tmp/realizationbench-run/eval/tuned-seed1.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/realizationbench-run/eval/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:54:16+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 73.7% (115/156) | 73.7% (115/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 98.7% (154/156) | 98.7% (154/156) |
| Validator pass (no errors) | 97.4% (152/156) | 97.4% (152/156) |
| content_type accuracy / macro-F1 | 97.4% / 0.98 | 97.4% / 0.98 |
| user_intent accuracy / macro-F1 | 96.8% / 0.94 | 96.8% / 0.94 |
| suggested_action accuracy / macro-F1 | 94.9% / 0.94 | 94.9% / 0.94 |
| ambiguity accuracy / macro-F1 | 99.4% / 0.99 | 99.4% / 0.99 |
| Entity spans P / R / F1 | 0.82 / 0.77 / 0.79 | 0.82 / 0.77 / 0.79 |
| Hallucinated entities (of predicted) | 0 / 151 | 0 / 151 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 6.7% (2/30) | 6.7% (2/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.93 | 1.00 / 0.93 |
| Abstention null entity P / R | 0.98 / 1.00 | 0.98 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 4) | 0 / 4 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.07 s, p90 0.15 s, total 13.3 s. Output tokens p50 73, p90 138, max 167, mean 87.0; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: schema_invalid 2, action_inconsistent 1, date_year_not_grounded 1

Validator error codes, NORMALIZED: schema_invalid 2, action_inconsistent 1, date_year_not_grounded 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 27/29 | 27/29 |
| completed_vs_evidence | 13/19 | 13/19 |
| contradiction | 9/10 | 9/10 |
| explicit_user_plan | 22/24 | 22/24 |
| grounded_extraction | 18/35 | 18/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 14/15 | 14/15 |

Metric definitions: module docstring of rb/eval.py.
