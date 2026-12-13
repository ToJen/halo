# realizationbench eval: judge_eval tuned seed0

- Prompt: **builder**
- Runtime: `file`; model `/tmp/scale-4b/final/tuned-seed0.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/scale-4b/final/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:04:49+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 65.4% (102/156) | 65.4% (102/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 100.0% (156/156) | 100.0% (156/156) |
| Validator pass (no errors) | 96.2% (150/156) | 96.2% (150/156) |
| content_type accuracy / macro-F1 | 95.5% / 0.94 | 95.5% / 0.94 |
| user_intent accuracy / macro-F1 | 90.4% / 0.68 | 90.4% / 0.68 |
| suggested_action accuracy / macro-F1 | 91.7% / 0.87 | 91.7% / 0.87 |
| ambiguity accuracy / macro-F1 | 97.4% / 0.94 | 97.4% / 0.94 |
| Entity spans P / R / F1 | 0.81 / 0.81 / 0.81 | 0.81 / 0.81 / 0.81 |
| Hallucinated entities (of predicted) | 0 / 162 | 0 / 162 |
| False explicit plan/completed (gold not explicit) | 1.6% (2/126) | 1.6% (2/126) |
| Missed explicit plan/completed | 23.3% (7/30) | 23.3% (7/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.93 | 1.00 / 0.93 |
| Abstention null entity P / R | 1.00 / 1.00 | 1.00 / 1.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 3 (of 4) | 0 / 3 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.10 s, p90 0.20 s, total 17.9 s. Output tokens p50 78, p90 139, max 167, mean 89.1; prompt tokens mean 173. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: explicit_intent_unsupported 5, injection_not_flagged 1

Validator error codes, NORMALIZED: explicit_intent_unsupported 5, injection_not_flagged 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 23/29 | 23/29 |
| completed_vs_evidence | 11/19 | 11/19 |
| contradiction | 8/10 | 8/10 |
| explicit_user_plan | 17/24 | 17/24 |
| grounded_extraction | 20/35 | 20/35 |
| opportunity_extraction | 12/24 | 12/24 |
| unavailable_injection_privacy | 11/15 | 11/15 |

Metric definitions: module docstring of rb/eval.py.
