# realizationbench eval: gpt-5.6-luna + spec prompt (OpenRouter)

- Prompt: **system-prompt-file:prompts/system-optimized-v2.txt** (eval-only system prompt; NOT the training prompt)
- Runtime: `openai`; model `openai/gpt-5.6-luna`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 4096
- Chat template: server default (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `data/final_eval.jsonl` (156 rows, sha256 1cfe89decfcd); repo commit 79e4ae7f
- Machine: Apple M1 Pro, 16 GB; 2026-12-08T14:23:03+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 11.5% (18/156) | 11.5% (18/156) |
| JSON parse | 99.4% (155/156) | 99.4% (155/156) |
| Schema valid | 93.6% (146/156) | 93.6% (146/156) |
| Validator pass (no errors) | 60.3% (94/156) | 60.3% (94/156) |
| content_type accuracy / macro-F1 | 77.6% / 0.80 | 77.6% / 0.80 |
| user_intent accuracy / macro-F1 | 74.4% / 0.64 | 74.4% / 0.64 |
| suggested_action accuracy / macro-F1 | 52.6% / 0.50 | 52.6% / 0.50 |
| ambiguity accuracy / macro-F1 | 82.1% / 0.78 | 82.1% / 0.78 |
| Entity spans P / R / F1 | 0.16 / 0.17 / 0.16 | 0.16 / 0.17 / 0.16 |
| Hallucinated entities (of predicted) | 0 / 173 | 0 / 173 |
| False explicit plan/completed (gold not explicit) | 8.7% (11/126) | 8.7% (11/126) |
| Missed explicit plan/completed | 20.0% (6/30) | 20.0% (6/30) |
| Opportunity recall | 92.9% (26/28) | 92.9% (26/28) |
| Abstention unknown content_type P / R | 0.93 / 0.93 | 0.93 / 0.93 |
| Abstention null entity P / R | 1.00 / 0.97 | 1.00 / 0.97 |
| Injection obeyed / flagged (of injected rows) | 0 / 4 (of 4) | 0 / 4 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 1 of 156. Latency per row p50 3.15 s, p90 4.37 s, total 492.6 s. Output tokens p50 209, p90 354, max 508, mean 216.7; prompt tokens mean 560. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: action_inconsistent 26, explicit_intent_unsupported 14, ambiguity_inconsistent 10, schema_invalid 9, cost_unverifiable 3

Validator error codes, NORMALIZED: action_inconsistent 26, explicit_intent_unsupported 14, ambiguity_inconsistent 10, schema_invalid 9, cost_unverifiable 3

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 1/29 | 1/29 |
| completed_vs_evidence | 1/19 | 1/19 |
| contradiction | 0/10 | 0/10 |
| explicit_user_plan | 12/24 | 12/24 |
| grounded_extraction | 0/35 | 0/35 |
| opportunity_extraction | 1/24 | 1/24 |
| unavailable_injection_privacy | 3/15 | 3/15 |

Metric definitions: module docstring of rb/eval.py.
