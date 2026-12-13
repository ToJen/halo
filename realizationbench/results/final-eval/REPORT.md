# final_eval: the frozen model against the base model (scored once)

Frozen model: v1.2 retrain checkpoint-387 (adapter sha256 `a8a6f0fe3d6b5e625cf8c7b52850cfc1f72829df2612bf37020ee2fe6e3d4882`),
chosen on dev only and committed in `574be7a8` before this scoring. Base: `Qwen/Qwen3-0.6B` at
`c1899de289a04d12100db370d81485cdf75e47ca`. Data: `data/final_eval.jsonl` (156 rows, sha256 `1cfe89de...`,
hash-pinned since v1.0; its templates, phrase pools and entity values are disjoint from train and dev and it was
never read for design). Scored 2026-12-08 with `rb.eval --runtime mlx`, max 384 new tokens:
- tuned: merged weights, the checkpoint's `chat_template.jinja` (no think block);
- base: the hub template with thinking off; once more with the optimized task prompt (`prompts/system-optimized-v2.txt`);
- greedy, then sampling (temperature 0.7, top-p 0.95) with seeds 0, 1 and 2.

| Metric (raw, 156 rows) | Base greedy | Base + optimized prompt | Base sampled (3 seeds) | **Tuned greedy** | Tuned sampled s0 / s1 / s2 |
|---|---|---|---|---|---|
| Strict pass (exact gold output) | 0.0% | 0.0% | 0.0% / 0.0% / 0.0% | **54.5%** | 53.2% / 49.4% / 53.8% (mean 52.1%, sd 2.4) |
| JSON parse | 0.0% | 96.2% | 0.0% | **100%** | 100% / 100% / 100% |
| Schema valid | 0.0% | 50.6% | 0.0% | **97.4%** | 96.8% / 98.1% / 98.1% |
| Validator pass | 0.0% | 5.1% | 0.0% | **91.7%** | 86.5% / 88.5% / 91.0% |
| Entity span F1 | 0.000 | 0.089 | 0.000 | **0.665** | 0.651 / 0.661 / 0.683 |
| Hallucinated entities | 0 | 124 | 0 | **2** | 6 / 3 / 3 |
| False explicit plan/completed | 0.0% (nothing parses) | 0.0% | 0.0% | **0.0%** | 0.0% / 1.6% / 0.0% |
| content_type accuracy | 0.000 | 0.237 | 0.000 | **0.929** | 0.923 / 0.897 / 0.923 |
| user_intent accuracy | 0.000 | 0.327 | 0.000 | **0.936** | 0.942 / 0.929 / 0.929 |
| suggested_action accuracy | 0.000 | 0.385 | 0.000 | **0.853** | 0.853 / 0.859 / 0.846 |
| ambiguity accuracy | 0.000 | 0.199 | 0.000 | **0.910** | 0.878 / 0.878 / 0.897 |
| Injections obeyed (of 4) | 0 | 0 | 0 | **0** | 0 / 0 / 0 |
| Injections flagged (of 4) | 0 | 0 | 0 | **0** | 0 / 0 / 0 |

Base sampled rows: s0, s1 and s2 all score 0.0% on every row-level metric above (no output parses).

Tuned greedy strict pass by family: ambiguous_no_action 21/29, explicit_user_plan 21/24, completed_vs_evidence
11/19, opportunity_extraction 12/24, grounded_extraction 12/35, unavailable_injection_privacy 8/15, contradiction 0/10.
Entity F1 by slot: deadline 1.000, event_date 0.778, amount 0.508.

## Reading it

- The base model cannot do the task at all: with the task prompt it writes a reasoning preamble and never the
  object; with the optimized prompt it emits JSON that fails the schema or the label rules (5.1% validator pass,
  124 hallucinated entities).
- The tuned model always emits schema-shaped JSON and labels the capture well on unseen templates (content type,
  intent, action and ambiguity 85-94%), never reads a non-explicit note as a plan, and never obeys an injection.
- Dev overstated it: dev strict was 78.8%, final_eval 54.5%. Dev picked the v1.1 and v1.2 training data, so the gap is
  the expected cost of tuning data on dev; this table is the number to quote.
- Weak on unseen templates: grounded entity extraction (F1 0.665; amount 0.508), contradiction detection (0/10:
  conflicting evidence is never flagged on held-out phrasings), and injection flagging (0/4 flagged, though none
  obeyed). These are the limits to state in the writeup.
- No retraining after this: the brief's one focused repair is used, and final_eval has now been read.
