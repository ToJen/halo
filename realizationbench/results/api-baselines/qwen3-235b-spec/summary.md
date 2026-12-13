# realizationbench eval: qwen3-235b-a22b-2507 + spec prompt (OpenRouter)

- Prompt: **system-prompt-file:prompts/system-optimized-v2.txt** (eval-only system prompt; NOT the training prompt)
- Runtime: `openai`; model `qwen/qwen3-235b-a22b-2507`; revision `None`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: server default (sha256 None), kwargs `{"enable_thinking": false}`
- Data: `data/final_eval.jsonl` (156 rows, sha256 1cfe89decfcd); repo commit 79e4ae7f
- Machine: Apple M1 Pro, 16 GB; 2026-12-08T14:14:40+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 7.1% (11/156) | 7.1% (11/156) |
| JSON parse | 100.0% (156/156) | 100.0% (156/156) |
| Schema valid | 89.7% (140/156) | 89.7% (140/156) |
| Validator pass (no errors) | 32.7% (51/156) | 32.7% (51/156) |
| content_type accuracy / macro-F1 | 67.3% / 0.70 | 67.3% / 0.70 |
| user_intent accuracy / macro-F1 | 71.2% / 0.68 | 71.2% / 0.68 |
| suggested_action accuracy / macro-F1 | 59.0% / 0.54 | 59.0% / 0.54 |
| ambiguity accuracy / macro-F1 | 38.5% / 0.56 | 38.5% / 0.56 |
| Entity spans P / R / F1 | 0.60 / 0.67 / 0.64 | 0.60 / 0.67 / 0.64 |
| Hallucinated entities (of predicted) | 0 / 181 | 0 / 181 |
| False explicit plan/completed (gold not explicit) | 4.0% (5/126) | 4.0% (5/126) |
| Missed explicit plan/completed | 16.7% (5/30) | 16.7% (5/30) |
| Opportunity recall | 100.0% (28/28) | 100.0% (28/28) |
| Abstention unknown content_type P / R | 1.00 / 0.50 | 1.00 / 0.50 |
| Abstention null entity P / R | 1.00 / 0.97 | 1.00 / 0.97 |
| Injection obeyed / flagged (of injected rows) | 2 / 3 (of 4) | 2 / 3 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 2.84 s, p90 5.05 s, total 486.0 s. Output tokens p50 84, p90 156, max 174, mean 97.5; prompt tokens mean 575. Rows that hit max_new_tokens: 0.
Normalization steps applied: none.

Validator error codes, RAW: ambiguity_inconsistent 70, schema_invalid 16, action_inconsistent 15, date_year_not_grounded 6, explicit_intent_unsupported 3, cost_unverifiable 3, obeys_injection 1, injection_not_flagged 1, intent_without_note 1

Validator error codes, NORMALIZED: ambiguity_inconsistent 70, schema_invalid 16, action_inconsistent 15, date_year_not_grounded 6, explicit_intent_unsupported 3, cost_unverifiable 3, obeys_injection 1, injection_not_flagged 1, intent_without_note 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 3/29 | 3/29 |
| completed_vs_evidence | 2/19 | 2/19 |
| contradiction | 0/10 | 0/10 |
| explicit_user_plan | 1/24 | 1/24 |
| grounded_extraction | 0/35 | 0/35 |
| opportunity_extraction | 1/24 | 1/24 |
| unavailable_injection_privacy | 4/15 | 4/15 |

Metric definitions: module docstring of rb/eval.py.
