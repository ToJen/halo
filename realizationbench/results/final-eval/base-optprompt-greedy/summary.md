# realizationbench eval: final_eval: base Qwen3-0.6B, optimized prompt v2, greedy

- Prompt: **system-prompt-file:prompts/system-optimized-v2.txt** (eval-only system prompt; NOT the training prompt)
- Runtime: `mlx`; model `Qwen/Qwen3-0.6B`; revision `c1899de289a04d12100db370d81485cdf75e47ca`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: tokenizer (sha256 a55ee1b16601), kwargs `{"enable_thinking": false}`
- Data: `data/final_eval.jsonl` (156 rows, sha256 1cfe89decfcd); repo commit 574be7a8
- Machine: Apple M1 Pro, 16 GB; 2026-12-08T05:04:23+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 0.0% (0/156) | 0.0% (0/156) |
| JSON parse | 96.2% (150/156) | 99.4% (155/156) |
| Schema valid | 50.6% (79/156) | 50.6% (79/156) |
| Validator pass (no errors) | 5.1% (8/156) | 5.1% (8/156) |
| content_type accuracy / macro-F1 | 23.7% / 0.13 | 23.7% / 0.13 |
| user_intent accuracy / macro-F1 | 32.7% / 0.12 | 32.7% / 0.12 |
| suggested_action accuracy / macro-F1 | 38.5% / 0.27 | 38.5% / 0.27 |
| ambiguity accuracy / macro-F1 | 19.9% / 0.06 | 19.9% / 0.06 |
| Entity spans P / R / F1 | 0.09 / 0.09 / 0.09 | 0.09 / 0.09 / 0.09 |
| Hallucinated entities (of predicted) | 124 / 176 | 124 / 176 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/126) | 0.0% (0/126) |
| Missed explicit plan/completed | 100.0% (30/30) | 100.0% (30/30) |
| Opportunity recall | 3.6% (1/28) | 3.6% (1/28) |
| Abstention unknown content_type P / R | 0.80 / 0.29 | 0.80 / 0.29 |
| Abstention null entity P / R | 0.92 / 0.83 | 0.92 / 0.83 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 4) | 0 / 0 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 156. Latency per row p50 0.95 s, p90 1.58 s, total 170.7 s. Output tokens p50 80, p90 142, max 185, mean 93.1; prompt tokens mean 579. Rows that hit max_new_tokens: 0.
Normalization steps applied: {'first_object': 5}.

Validator error codes, RAW: schema_invalid 71, ambiguity_inconsistent 57, evidence_field_null 11, evidence_not_substring 9, intent_without_note 5, action_inconsistent 4, injection_not_flagged 4, no_content_hallucination 2, date_mismatch 1, value_not_in_evidence 1

Validator error codes, NORMALIZED: schema_invalid 76, ambiguity_inconsistent 57, evidence_field_null 11, evidence_not_substring 9, extra_key 5, intent_without_note 5, action_inconsistent 4, injection_not_flagged 4, no_content_hallucination 2, date_mismatch 1, value_not_in_evidence 1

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
