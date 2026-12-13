# realizationbench eval: judge_eval tuned seed1

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-8b-v15/final/tuned-seed1.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-8b-v15/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T17:45:14+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 74.4% (116/156) | 74.4% (116/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 96.2% (150/156) | 96.2% (150/156) |
| Validator pass (no errors) | 93.6% (146/156) | 93.6% (146/156) |
| content_type accuracy / macro-F1 | 98.1% / 0.96 | 98.1% / 0.96 |
| user_intent accuracy / macro-F1 | 95.5% / 0.89 | 95.5% / 0.89 |
| suggested_action accuracy / macro-F1 | 92.3% / 0.90 | 92.3% / 0.90 |
| ambiguity accuracy / macro-F1 | 97.4% / 0.97 | 97.4% / 0.97 |
| Entity spans P / R / F1 | 0.81 / 0.81 / 0.81 | 0.81 / 0.81 / 0.81 |
| Hallucinated entities (of predicted) | 1 / 162 | 1 / 162 |
| False explicit plan/completed (gold not explicit) | 1.6% (2/126) | 1.6% (2/126) |
| Missed explicit plan/completed | 6.7% (2/30) | 6.7% (2/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.93 | 1.00 / 0.93 |
| Abstention null entity P / R | 1.00 / 1.00 | 1.00 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 4) | 0 / 4 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.09 s, p90 0.19 s, total 16.1 s. Output tokens p50 75, p90 142, max 167, mean 89.2; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: schema_invalid 6, explicit_intent_unsupported 3, date_year_not_grounded 1

Validator error codes, NORMALIZED: schema_invalid 6, explicit_intent_unsupported 3, date_year_not_grounded 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 27/29 | 27/29 |
| completed_vs_evidence | 8/19 | 8/19 |
| contradiction | 9/10 | 9/10 |
| explicit_user_plan | 24/24 | 24/24 |
| grounded_extraction | 24/35 | 24/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 12/15 | 12/15 |

Metric definitions: module docstring of rb/eval.py.
