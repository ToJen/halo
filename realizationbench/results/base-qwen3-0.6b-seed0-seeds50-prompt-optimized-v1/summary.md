# realizationbench eval: base-qwen3-0.6b-seed0-seeds50-prompt-optimized-v1

- Prompt: **system-prompt-file:prompts/system-optimized-v1.txt** (eval-only system prompt; NOT the training prompt)
- Runtime: `mlx`; model `Qwen/Qwen3-0.6B`; revision `c1899de289a04d12100db370d81485cdf75e47ca`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: tokenizer (sha256 a55ee1b16601), kwargs `{"enable_thinking": false}`
- Data: `seeds/reference_examples.jsonl` (50 rows, sha256 35aab2e24f05); repo commit ef6a871+dirty(rb/schema)
- Machine: Apple M1 Pro, 16 GB; 2026-12-07T07:17:00+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 0.0% (0/50) | 0.0% (0/50) |
| JSON parse | 0.0% (0/50) | 0.0% (0/50) |
| Schema valid | 0.0% (0/50) | 0.0% (0/50) |
| Validator pass (no errors) | 0.0% (0/50) | 0.0% (0/50) |
| content_type accuracy / macro-F1 | 0.0% / 0.00 | 0.0% / 0.00 |
| user_intent accuracy / macro-F1 | 0.0% / 0.00 | 0.0% / 0.00 |
| suggested_action accuracy / macro-F1 | 0.0% / 0.00 | 0.0% / 0.00 |
| ambiguity accuracy / macro-F1 | 0.0% / 0.00 | 0.0% / 0.00 |
| Entity spans P / R / F1 | n/a / 0.00 / 0.00 | n/a / 0.00 / 0.00 |
| Hallucinated entities (of predicted) | 0 / 0 | 0 / 0 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/38) | 0.0% (0/38) |
| Missed explicit plan/completed | 100.0% (12/12) | 100.0% (12/12) |
| Opportunity recall | 0.0% (0/12) | 0.0% (0/12) |
| Abstention unknown content_type P / R | n/a / 0.00 | n/a / 0.00 |
| Abstention null entity P / R | n/a / 0.00 | n/a / 0.00 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 4) | 0 / 0 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 50. Latency per row p50 0.66 s, p90 0.70 s, total 31.1 s. Output tokens p50 50, p90 50, max 52, mean 43.5; prompt tokens mean 445. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: none

Validator error codes, NORMALIZED: none

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 0/3 | 0/3 |
| completed_vs_evidence | 0/4 | 0/4 |
| content_category | 0/8 | 0/8 |
| contradiction | 0/3 | 0/3 |
| grounded_extraction | 0/5 | 0/5 |
| metadata_unavailable | 0/3 | 0/3 |
| opportunity | 0/4 | 0/4 |
| paired_counterfactual | 0/10 | 0/10 |
| privacy | 0/3 | 0/3 |
| prompt_injection | 0/3 | 0/3 |
| user_intent_note | 0/4 | 0/4 |

Metric definitions: module docstring of rb/eval.py.
