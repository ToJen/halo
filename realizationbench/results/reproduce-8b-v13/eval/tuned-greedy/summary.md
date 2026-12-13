# realizationbench eval: judge_eval tuned greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/realizationbench-run/eval/tuned-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/realizationbench-run/eval/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:53:49+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 75.0% (117/156) | 75.0% (117/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 100.0% (156/156) | 100.0% (156/156) |
| Validator pass (no errors) | 98.7% (154/156) | 98.7% (154/156) |
| content_type accuracy / macro-F1 | 100.0% / 1.00 | 100.0% / 1.00 |
| user_intent accuracy / macro-F1 | 96.2% / 0.92 | 96.2% / 0.92 |
| suggested_action accuracy / macro-F1 | 93.6% / 0.92 | 93.6% / 0.92 |
| ambiguity accuracy / macro-F1 | 100.0% / 1.00 | 100.0% / 1.00 |
| Entity spans P / R / F1 | 0.82 / 0.78 / 0.80 | 0.82 / 0.78 / 0.80 |
| Hallucinated entities (of predicted) | 0 / 153 | 0 / 153 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 6.7% (2/30) | 6.7% (2/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 1.00 | 1.00 / 1.00 |
| Abstention null entity P / R | 0.99 / 1.00 | 0.99 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 4) | 0 / 4 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.07 s, p90 0.15 s, total 12.5 s. Output tokens p50 75, p90 138, max 167, mean 87.5; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: action_inconsistent 1, date_year_not_grounded 1

Validator error codes, NORMALIZED: action_inconsistent 1, date_year_not_grounded 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 27/29 | 27/29 |
| completed_vs_evidence | 10/19 | 10/19 |
| contradiction | 10/10 | 10/10 |
| explicit_user_plan | 23/24 | 23/24 |
| grounded_extraction | 21/35 | 21/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 14/15 | 14/15 |

Metric definitions: module docstring of rb/eval.py.
