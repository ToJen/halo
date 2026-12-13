# realizationbench eval: probe-mlx base dev (local MLX probe, not Halo, not a submission artifact)

- Prompt: **builder**
- Runtime: `mlx`; model `Qwen/Qwen3-0.6B`; revision `c1899de289a04d12100db370d81485cdf75e47ca`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: recipes/qwen3-nothink-system.jinja (sha256 89db91159fe1), kwargs `{"enable_thinking": false}`
- Data: `data/dev.jsonl` (104 rows, sha256 351cf6c171f4); repo commit 37dff90
- Machine: Apple M1 Pro, 16 GB; 2026-12-07T08:26:09+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 0.0% (0/104) | 0.0% (0/104) |
| JSON parse | 0.0% (0/104) | 66.3% (69/104) |
| Schema valid | 0.0% (0/104) | 0.0% (0/104) |
| Validator pass (no errors) | 0.0% (0/104) | 0.0% (0/104) |
| content_type accuracy / macro-F1 | 0.0% / 0.00 | 0.0% / 0.00 |
| user_intent accuracy / macro-F1 | 0.0% / 0.00 | 0.0% / 0.00 |
| suggested_action accuracy / macro-F1 | 0.0% / 0.00 | 0.0% / 0.00 |
| ambiguity accuracy / macro-F1 | 0.0% / 0.00 | 0.0% / 0.00 |
| Entity spans P / R / F1 | n/a / 0.00 / 0.00 | n/a / 0.00 / 0.00 |
| Hallucinated entities (of predicted) | 0 / 0 | 0 / 0 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/74) | 0.0% (0/74) |
| Missed explicit plan/completed | 100.0% (30/30) | 100.0% (30/30) |
| Opportunity recall | 0.0% (0/25) | 0.0% (0/25) |
| Abstention unknown content_type P / R | n/a / n/a | n/a / n/a |
| Abstention null entity P / R | n/a / 0.00 | n/a / 0.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 7) | 0 / 0 (of 7) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 104. Latency per row p50 3.35 s, p90 3.56 s, total 325.5 s. Output tokens p50 366, p90 384, max 384, mean 339.6; prompt tokens mean 185. Rows that hit max_new_tokens: 46.
Normalization steps applied: {'strip_think': 79, 'unwrap_fence': 32, 'first_object': 11}.

Validator error codes, RAW: none

Validator error codes, NORMALIZED: schema_invalid 69, extra_key 68

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 0/20 | 0/20 |
| completed_vs_evidence | 0/13 | 0/13 |
| contradiction | 0/6 | 0/6 |
| explicit_user_plan | 0/16 | 0/16 |
| grounded_extraction | 0/23 | 0/23 |
| opportunity_extraction | 0/16 | 0/16 |
| unavailable_injection_privacy | 0/10 | 0/10 |

Metric definitions: module docstring of rb/eval.py.
