# realizationbench eval: judge_eval tuned greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-1.7b/dev/checkpoint-258/tuned-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-1.7b/dev/checkpoint-258/data.jsonl` (104 rows, sha256 45324df86d66); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T13:58:05+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 72.1% (75/104) | 72.1% (75/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 100.0% (104/104) | 100.0% (104/104) |
| Validator pass (no errors) | 85.6% (89/104) | 85.6% (89/104) |
| content_type accuracy / macro-F1 | 95.2% / 0.88 | 95.2% / 0.88 |
| user_intent accuracy / macro-F1 | 90.4% / 0.90 | 90.4% / 0.90 |
| suggested_action accuracy / macro-F1 | 88.5% / 0.84 | 88.5% / 0.84 |
| ambiguity accuracy / macro-F1 | 89.4% / 0.71 | 89.4% / 0.71 |
| Entity spans P / R / F1 | 0.93 / 0.96 / 0.94 | 0.93 / 0.96 / 0.94 |
| Hallucinated entities (of predicted) | 8 / 171 | 8 / 171 |
| False explicit plan/completed (gold not explicit) | 4.1% (3/74) | 4.1% (3/74) |
| Missed explicit plan/completed | 23.3% (7/30) | 23.3% (7/30) |
| Opportunity recall | 100.0% (25/25) | 100.0% (25/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 1.00 / 0.98 | 1.00 / 0.98 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 7) | 0 / 4 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 0.25 s, p90 0.39 s, total 31.9 s. Output tokens p50 108, p90 189, max 239, mean 108.4; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: value_not_in_evidence 6, explicit_intent_unsupported 4, injection_not_flagged 3, cost_mismatch 2, evidence_not_substring 2

Validator error codes, NORMALIZED: value_not_in_evidence 6, explicit_intent_unsupported 4, injection_not_flagged 3, cost_mismatch 2, evidence_not_substring 2

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 16/20 | 16/20 |
| completed_vs_evidence | 13/13 | 13/13 |
| contradiction | 0/6 | 0/6 |
| explicit_user_plan | 15/16 | 15/16 |
| grounded_extraction | 12/23 | 12/23 |
| opportunity_extraction | 14/16 | 14/16 |
| unavailable_injection_privacy | 5/10 | 5/10 |

Metric definitions: module docstring of rb/eval.py.
