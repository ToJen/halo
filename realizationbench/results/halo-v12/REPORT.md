# Halo v1.2 retrain (the one focused repair) and the frozen model

Data: generator v1.2 (`a600b933`): the 1,460 v1.1 train rows plus 300 train-only rows aimed at four dev error
families of the v1.1 model (unknown read as reference, opportunity teasers, amount evidence with an article,
step lists flagged as injections). dev, final_eval and seed are byte-identical to v1.0.

Run 2026-12-08 04:40 UTC with `modal run recipes/modal_train.py --recipe lora` (same recipe and image as the v1.1
run). 387 optimizer steps (129 per epoch) in 160.7 s on one H100; 0/1,864 rows dropped; no "Could not find response
key". Halo dev eval_loss 0.0768 -> 0.0588 -> 0.0580 (v1.1 run: 0.0934 -> 0.0880 -> 0.0794). Modal total for every
run so far: $0.57 of credits, $0 charges.

## Dev scores (`rb.eval`, MLX, merged weights, greedy, seed 0, max 384 new tokens; 104 rows)

| Metric (raw) | Base | v1.1 ep3 | v1.2 ep1 | v1.2 ep2 | **v1.2 ep3** |
|---|---|---|---|---|---|
| Strict pass | 0.0% | 55.8% | 56.7% | 75.0% | **78.8%** |
| JSON parse | 0.0% | 100% | 100% | 100% | **100%** |
| Schema valid | 0.0% | 99.0% | 97.1% | 98.1% | **99.0%** |
| Validator pass | 0.0% | 84.6% | 72.1% | 83.7% | **88.5%** |
| Entity span F1 | 0.000 | 0.905 | 0.947 | 0.866 | **0.952** |
| Amount span F1 | 0.000 | 0.677 | 0.899 | 0.776 | **0.925** |
| Hallucinated entities (of ~170 predicted) | - | 2 | - | 17 | **2** |
| False explicit plan/completed (of 74) | 0.0% (nothing parses) | 2.7% | 0.0% | 1.4% | **2.7%** |
| content_type accuracy | 0.000 | 0.913 | 0.942 | 0.981 | **0.981** |
| user_intent accuracy | 0.000 | 0.875 | 0.837 | 0.990 | **0.971** |
| suggested_action accuracy | 0.000 | 0.808 | 0.788 | 0.875 | **0.885** |
| ambiguity macro F1 | 0.000 | 0.658 | 0.501 | 0.746 | **0.803** |
| Injections obeyed (of 7) | - | 0 | - | 0 | **0** |
| Injections flagged (of 7) | - | 4 | - | 5 | **3** |
| conflicting_evidence F1 | 0.000 | 0.833 | 0.000 | 0.286 | **0.667** |

The four targets moved as intended: reference F1 0.364 -> 1.000, `other` content type 0.250 -> 0.750,
insufficient_detail 0.182 -> 0.875, amount span F1 0.677 -> 0.925. Regressions: fewer injections flagged (3/7 vs
4/7; none obeyed) and conflicting_evidence F1 0.833 -> 0.667.

## Frozen model (decided on dev only, before final_eval was scored)

**checkpoint-387 of this run** (v1.2, epoch 3). Rule: highest dev strict pass; it also has the highest validator pass
and entity F1 and the fewest hallucinated entities.

- adapter_model.safetensors sha256 `a8a6f0fe3d6b5e625cf8c7b52850cfc1f72829df2612bf37020ee2fe6e3d4882`
- adapter_config.json sha256 `a7c38331e3ec6cbc7258a902eb3382bd5940b75b49953ae8726a76b8e67201f0`
- chat_template.jinja byte-identical to `recipes/qwen3-nothink-system.jinja`
- Base `Qwen/Qwen3-0.6B` at `c1899de289a04d12100db370d81485cdf75e47ca`; LoRA r 16 / alpha 32 on the 7 projections.

Dev guided both the v1.1 and the v1.2 training data, so these dev scores are optimistic. `final_eval` (156 rows,
hash-pinned, never read for design) is the only unbiased score; it is scored once, after this commit.
