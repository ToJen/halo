# realizationbench eval: final_eval: base Qwen3-0.6B (hub template, thinking off), greedy

- Prompt: **builder**
- Runtime: `mlx`; model `Qwen/Qwen3-0.6B`; revision `c1899de289a04d12100db370d81485cdf75e47ca`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: tokenizer (sha256 a55ee1b16601), kwargs `{"enable_thinking": false}`
- Data: `data/final_eval.jsonl` (156 rows, sha256 1cfe89decfcd); repo commit 574be7a8
- Machine: Apple M1 Pro, 16 GB; 2026-12-08T05:01:36+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 0.0% (0/156) | 0.0% (0/156) |
| JSON parse | 0.0% (0/156) | 100.0% (156/156) |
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

Runtime errors: 0 of 156. Latency per row p50 1.05 s, p90 1.28 s, total 161.7 s. Output tokens p50 108, p90 131, max 179, mean 105.4; prompt tokens mean 177. Rows that hit max_new_tokens: 0.
Normalization steps applied: {'unwrap_fence': 156}.

Validator error codes, RAW: none

Validator error codes, NORMALIZED: extra_key 156, schema_invalid 156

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
