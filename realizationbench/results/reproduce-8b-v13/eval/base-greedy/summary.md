# realizationbench eval: judge_eval base greedy

- Prompt: **builder**
- Runtime: `file`; model `/tmp/realizationbench-run/eval/base-greedy.predictions.jsonl`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: n/a (predictions file) (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `/tmp/realizationbench-run/eval/data.jsonl` (156 rows, sha256 27f589b4ec3d); repo commit unknown
- Machine: Linux-4.19.0-gvisor-x86_64-with-glibc2.39, n/a GB; 2026-12-08T14:51:35+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 0.0% (0/156) | 0.0% (0/156) |
| JSON parse | 96.8% (151/156) | 100.0% (156/156) |
| Schema valid | 0.0% (0/156) | 0.0% (0/156) |
| Validator pass (no errors) | 0.0% (0/156) | 0.0% (0/156) |
| content_type accuracy / macro-F1 | 0.0% / 0.00 | 0.0% / 0.00 |
| user_intent accuracy / macro-F1 | 0.0% / 0.00 | 0.0% / 0.00 |
| suggested_action accuracy / macro-F1 | 0.0% / 0.00 | 0.0% / 0.00 |
| ambiguity accuracy / macro-F1 | 0.0% / 0.00 | 0.0% / 0.00 |
| Entity spans P / R / F1 | n/a / 0.00 / 0.00 | n/a / 0.00 / 0.00 |
| Hallucinated entities (of predicted) | 0 / 0 | 0 / 0 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 100.0% (30/30) | 100.0% (30/30) |
| Opportunity recall | 0.0% (0/28) | 0.0% (0/28) |
| Abstention unknown content_type P / R | n/a / 0.00 | n/a / 0.00 |
| Abstention null entity P / R | n/a / 0.00 | n/a / 0.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 4) | 0 / 0 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.40 s, p90 0.80 s, total 57.7 s. Output tokens p50 126, p90 274, max 384, mean 147.1; prompt tokens mean 177. Rows that hit max_new_tokens: 4.
Normalization steps applied: {'first_object': 5}.

Validator error codes, RAW: schema_invalid 151, extra_key 103

Validator error codes, NORMALIZED: schema_invalid 156, extra_key 107

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 0/29 | 0/29 |
| completed_vs_evidence | 0/19 | 0/19 |
| contradiction | 0/10 | 0/10 |
| explicit_user_plan | 0/24 | 0/24 |
| grounded_extraction | 0/35 | 0/35 |
| opportunity_extraction | 0/24 | 0/24 |
| unavailable_injection_privacy | 0/15 | 0/15 |

Metric definitions: module docstring of rb/eval.py.
