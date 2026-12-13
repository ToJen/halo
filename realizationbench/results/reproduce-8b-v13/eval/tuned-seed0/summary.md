# realizationbench eval: judge_eval tuned seed0

- Prompt: **builder**
- Runtime: `file`; model `/tmp/realizationbench-run/eval/tuned-seed0.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/realizationbench-run/eval/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:54:02+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 72.4% (113/156) | 72.4% (113/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 99.4% (155/156) | 99.4% (155/156) |
| Validator pass (no errors) | 97.4% (152/156) | 97.4% (152/156) |
| content_type accuracy / macro-F1 | 100.0% / 1.00 | 100.0% / 1.00 |
| user_intent accuracy / macro-F1 | 95.5% / 0.92 | 95.5% / 0.92 |
| suggested_action accuracy / macro-F1 | 94.9% / 0.94 | 94.9% / 0.94 |
| ambiguity accuracy / macro-F1 | 99.4% / 0.99 | 99.4% / 0.99 |
| Entity spans P / R / F1 | 0.82 / 0.77 / 0.79 | 0.82 / 0.77 / 0.79 |
| Hallucinated entities (of predicted) | 1 / 152 | 1 / 152 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 6.7% (2/30) | 6.7% (2/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 1.00 | 1.00 / 1.00 |
| Abstention null entity P / R | 0.98 / 1.00 | 0.98 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 4) | 0 / 4 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.07 s, p90 0.15 s, total 13.3 s. Output tokens p50 74, p90 138, max 166, mean 87.2; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: action_inconsistent 1, evidence_not_substring 1, date_year_not_grounded 1, schema_invalid 1

Validator error codes, NORMALIZED: action_inconsistent 1, evidence_not_substring 1, date_year_not_grounded 1, schema_invalid 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 26/29 | 26/29 |
| completed_vs_evidence | 13/19 | 13/19 |
| contradiction | 7/10 | 7/10 |
| explicit_user_plan | 23/24 | 23/24 |
| grounded_extraction | 19/35 | 19/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 13/15 | 13/15 |

Metric definitions: module docstring of rb/eval.py.
