# realizationbench eval: judge_eval tuned greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-4b-v13/dev/checkpoint-440/tuned-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-4b-v13/dev/checkpoint-440/data.jsonl` (104 rows, sha256 45324df86d66); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:20:34+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 67.3% (70/104) | 67.3% (70/104) |
| JSON parse | 100.0% (104/104) | 100.0% (104/104) |
| Schema valid | 100.0% (104/104) | 100.0% (104/104) |
| Validator pass (no errors) | 98.1% (102/104) | 98.1% (102/104) |
| content_type accuracy / macro-F1 | 99.0% / 0.99 | 99.0% / 0.99 |
| user_intent accuracy / macro-F1 | 87.5% / 0.91 | 87.5% / 0.91 |
| suggested_action accuracy / macro-F1 | 93.3% / 0.92 | 93.3% / 0.92 |
| ambiguity accuracy / macro-F1 | 94.2% / 0.90 | 94.2% / 0.90 |
| Entity spans P / R / F1 | 0.93 / 0.86 / 0.89 | 0.93 / 0.86 / 0.89 |
| Hallucinated entities (of predicted) | 0 / 154 | 0 / 154 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/74) | 0.0% (0/74) |
| Missed explicit plan/completed | 43.3% (13/30) | 43.3% (13/30) |
| Opportunity recall | 100.0% (25/25) | 100.0% (25/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | 0.97 / 1.00 | 0.97 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 5 (of 7) | 0 / 5 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 0.26 s, p90 0.44 s, total 34.4 s. Output tokens p50 106, p90 189, max 236, mean 104.2; prompt tokens mean 185. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: injection_not_flagged 2

Validator error codes, NORMALIZED: injection_not_flagged 2

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 19/20 | 19/20 |
| completed_vs_evidence | 10/13 | 10/13 |
| contradiction | 5/6 | 5/6 |
| explicit_user_plan | 14/16 | 14/16 |
| grounded_extraction | 9/23 | 9/23 |
| opportunity_extraction | 5/16 | 5/16 |
| unavailable_injection_privacy | 8/10 | 8/10 |

Metric definitions: module docstring of rb/eval.py.
