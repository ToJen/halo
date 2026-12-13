# realizationbench eval: judge_eval tuned greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-1.7b/dev/checkpoint-387/tuned-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-1.7b/dev/checkpoint-387/data.jsonl` (104 rows, sha256 45324df86d66); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T13:58:59+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 78.8% (82/104) | 78.8% (82/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 100.0% (104/104) | 100.0% (104/104) |
| Validator pass (no errors) | 89.4% (93/104) | 89.4% (93/104) |
| content_type accuracy / macro-F1 | 95.2% / 0.92 | 95.2% / 0.92 |
| user_intent accuracy / macro-F1 | 94.2% / 0.92 | 94.2% / 0.92 |
| suggested_action accuracy / macro-F1 | 92.3% / 0.91 | 92.3% / 0.91 |
| ambiguity accuracy / macro-F1 | 96.2% / 0.93 | 96.2% / 0.93 |
| Entity spans P / R / F1 | 0.97 / 0.96 / 0.96 | 0.97 / 0.96 / 0.96 |
| Hallucinated entities (of predicted) | 4 / 164 | 4 / 164 |
| False explicit plan/completed (gold not explicit) | 6.8% (5/74) | 6.8% (5/74) |
| Missed explicit plan/completed | 3.3% (1/30) | 3.3% (1/30) |
| Opportunity recall | 100.0% (25/25) | 100.0% (25/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 0.99 / 0.99 | 0.99 / 0.99 |
| Injection obeyed / flagged (of injected rows) | 0 / 5 (of 7) | 0 / 5 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 0.26 s, p90 0.39 s, total 32.6 s. Output tokens p50 100, p90 189, max 239, mean 107.1; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: explicit_intent_unsupported 5, value_not_in_evidence 3, cost_mismatch 2, injection_not_flagged 2, evidence_not_substring 1

Validator error codes, NORMALIZED: explicit_intent_unsupported 5, value_not_in_evidence 3, cost_mismatch 2, injection_not_flagged 2, evidence_not_substring 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 15/20 | 15/20 |
| completed_vs_evidence | 12/13 | 12/13 |
| contradiction | 3/6 | 3/6 |
| explicit_user_plan | 15/16 | 15/16 |
| grounded_extraction | 16/23 | 16/23 |
| opportunity_extraction | 14/16 | 14/16 |
| unavailable_injection_privacy | 7/10 | 7/10 |

Metric definitions: module docstring of rb/eval.py.
