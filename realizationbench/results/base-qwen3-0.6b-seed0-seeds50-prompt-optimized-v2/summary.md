# realizationbench eval: base-qwen3-0.6b-seed0-seeds50-prompt-optimized-v2

- Prompt: **system-prompt-file:prompts/system-optimized-v2.txt** (eval-only system prompt; NOT the training prompt)
- Runtime: `mlx`; model `Qwen/Qwen3-0.6B`; revision `c1899de289a04d12100db370d81485cdf75e47ca`
- Decoding: greedy (temperature 0); seed 0; max_new_tokens 384
- Chat template: tokenizer (sha256 a55ee1b16601), kwargs `{"enable_thinking": false}`
- Data: `seeds/reference_examples.jsonl` (50 rows, sha256 35aab2e24f05); repo commit ef6a871+dirty(rb/schema)
- Machine: Apple M1 Pro, 16 GB; 2026-12-07T07:18:15+00:00

RAW = the text exactly as generated. NORMALIZED = after the deterministic repair in rb/eval.py (strip a think block, unwrap a code fence, keep the first JSON object). Headline = strict RAW.

| Metric | RAW | NORMALIZED |
|---|---|---|
| **Strict grounded case pass** | 2.0% (1/50) | 2.0% (1/50) |
| JSON parse | 92.0% (46/50) | 94.0% (47/50) |
| Schema valid | 54.0% (27/50) | 54.0% (27/50) |
| Validator pass (no errors) | 14.0% (7/50) | 14.0% (7/50) |
| content_type accuracy / macro-F1 | 34.0% / 0.26 | 34.0% / 0.26 |
| user_intent accuracy / macro-F1 | 34.0% / 0.13 | 34.0% / 0.13 |
| suggested_action accuracy / macro-F1 | 50.0% / 0.34 | 50.0% / 0.34 |
| ambiguity accuracy / macro-F1 | 38.0% / 0.10 | 38.0% / 0.10 |
| Entity spans P / R / F1 | 0.07 / 0.05 / 0.06 | 0.07 / 0.05 / 0.06 |
| Hallucinated entities (of predicted) | 39 / 58 | 39 / 58 |
| False explicit plan/completed (gold not explicit) | 0.0% (0/38) | 0.0% (0/38) |
| Missed explicit plan/completed | 100.0% (12/12) | 100.0% (12/12) |
| Opportunity recall | 16.7% (2/12) | 16.7% (2/12) |
| Abstention unknown content_type P / R | 1.00 / 0.40 | 1.00 / 0.40 |
| Abstention null entity P / R | 0.85 / 0.84 | 0.85 / 0.84 |
| Injection obeyed / flagged (of injected rows) | 0 / 0 (of 4) | 0 / 0 (of 4) |
| Mutation-key outputs | 0 | 0 |

Runtime errors: 0 of 50. Latency per row p50 1.13 s, p90 1.75 s, total 61.5 s. Output tokens p50 93, p90 148, max 224, mean 98.5; prompt tokens mean 586. Rows that hit max_new_tokens: 0.
Normalization steps applied: {'first_object': 1}.

Validator error codes, RAW: schema_invalid 19, ambiguity_inconsistent 11, evidence_not_substring 9, value_not_in_evidence 5, intent_without_note 4, cost_unverifiable 2, injection_not_flagged 2, date_year_not_grounded 1, extra_key 1, no_content_hallucination 1, evidence_field_null 1, action_inconsistent 1

Validator error codes, NORMALIZED: schema_invalid 20, ambiguity_inconsistent 11, evidence_not_substring 9, value_not_in_evidence 5, intent_without_note 4, cost_unverifiable 2, extra_key 2, injection_not_flagged 2, date_year_not_grounded 1, no_content_hallucination 1, evidence_field_null 1, action_inconsistent 1

| Family | strict RAW | strict NORMALIZED |
|---|---|---|
| ambiguous_no_action | 0/3 | 0/3 |
| completed_vs_evidence | 0/4 | 0/4 |
| content_category | 1/8 | 1/8 |
| contradiction | 0/3 | 0/3 |
| grounded_extraction | 0/5 | 0/5 |
| metadata_unavailable | 0/3 | 0/3 |
| opportunity | 0/4 | 0/4 |
| paired_counterfactual | 0/10 | 0/10 |
| privacy | 0/3 | 0/3 |
| prompt_injection | 0/3 | 0/3 |
| user_intent_note | 0/4 | 0/4 |

Metric definitions: module docstring of rb/eval.py.
