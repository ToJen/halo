# realizationbench eval: judge_eval tuned greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-14b/dev/checkpoint-129/tuned-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-14b/dev/checkpoint-129/data.jsonl` (104 rows, sha256 45324df86d66); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:31:03+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 81.7% (85/104) | 81.7% (85/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 95.2% (99/104) | 95.2% (99/104) |
| Validator pass (no errors) | 88.5% (92/104) | 88.5% (92/104) |
| content_type accuracy / macro-F1 | 100.0% / 1.00 | 100.0% / 1.00 |
| user_intent accuracy / macro-F1 | 94.2% / 0.90 | 94.2% / 0.90 |
| suggested_action accuracy / macro-F1 | 95.2% / 0.92 | 95.2% / 0.92 |
| ambiguity accuracy / macro-F1 | 92.3% / 0.85 | 92.3% / 0.85 |
| Entity spans P / R / F1 | 0.97 / 0.97 / 0.97 | 0.97 / 0.97 / 0.97 |
| Hallucinated entities (of predicted) | 0 / 166 | 0 / 166 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/74) | 0.0% (0/74) |
| Missed explicit plan/completed | 16.7% (5/30) | 16.7% (5/30) |
| Opportunity recall | 100.0% (25/25) | 100.0% (25/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 1.00 / 1.00 | 1.00 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 5 (of 7) | 0 / 5 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 0.44 s, p90 0.59 s, total 52.0 s. Output tokens p50 109, p90 189, max 240, mean 108.2; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: schema_invalid 5, action_inconsistent 3, explicit_intent_unsupported 3, injection_not_flagged 2

Validator error codes, NORMALIZED: schema_invalid 5, action_inconsistent 3, explicit_intent_unsupported 3, injection_not_flagged 2

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 20/20 | 20/20 |
| completed_vs_evidence | 13/13 | 13/13 |
| contradiction | 6/6 | 6/6 |
| explicit_user_plan | 14/16 | 14/16 |
| grounded_extraction | 12/23 | 12/23 |
| opportunity_extraction | 13/16 | 13/16 |
| unavailable_injection_privacy | 7/10 | 7/10 |

Metric definitions: module docstring of rb/eval.py.
