# realizationbench eval: judge_eval tuned greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-8b-v14/final/tuned-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-8b-v14/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T16:05:37+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 75.0% (117/156) | 75.0% (117/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 100.0% (156/156) | 100.0% (156/156) |
| Validator pass (no errors) | 98.1% (153/156) | 98.1% (153/156) |
| content_type accuracy / macro-F1 | 97.4% / 0.97 | 97.4% / 0.97 |
| user_intent accuracy / macro-F1 | 96.2% / 0.86 | 96.2% / 0.86 |
| suggested_action accuracy / macro-F1 | 93.6% / 0.92 | 93.6% / 0.92 |
| ambiguity accuracy / macro-F1 | 98.7% / 0.98 | 98.7% / 0.98 |
| Entity spans P / R / F1 | 0.85 / 0.83 / 0.84 | 0.85 / 0.83 / 0.84 |
| Hallucinated entities (of predicted) | 2 / 157 | 2 / 157 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 3.3% (1/30) | 3.3% (1/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 0.88 / 1.00 | 0.88 / 1.00 |
| Abstention null entity P / R | 0.99 / 1.00 | 0.99 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 4) | 0 / 4 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.13 s, p90 0.27 s, total 24.0 s. Output tokens p50 73, p90 140, max 164, mean 88.0; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: evidence_not_substring 2, action_inconsistent 1

Validator error codes, NORMALIZED: evidence_not_substring 2, action_inconsistent 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 25/29 | 25/29 |
| completed_vs_evidence | 10/19 | 10/19 |
| contradiction | 9/10 | 9/10 |
| explicit_user_plan | 24/24 | 24/24 |
| grounded_extraction | 23/35 | 23/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 14/15 | 14/15 |

Metric definitions: module docstring of rb/eval.py.
