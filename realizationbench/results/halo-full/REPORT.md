# Halo full run: Qwen3-0.6B LoRA, 3 epochs, one Modal H100

Run 2026-12-08 03:51 UTC with `modal run recipes/modal_train.py --recipe lora` (Halo 1.3.0 hopper image,
`whitehalo==1.3.0`, recipe `recipes/qwen3-0.6b-realizationbench-lora.yaml`, data `build/halo-sft/halo` = train 1,460
rows + dev 104 rows). 324 optimizer steps (108 per epoch) in 131.5 s of training. Modal cost for the smoke and this
run together: $0.25, paid from credits ($0 charges).

## Training

| | Epoch 1 (step 108) | Epoch 2 (step 216) | Epoch 3 (step 324) |
|---|---|---|---|
| Halo eval_loss on dev (104 rows) | 0.0934 | 0.0880 | 0.0794 |
| Checked merge (`epoch*-merge.json`) | 196/196 applied, tie kept | 196/196, tie kept | 196/196, tie kept |

0/1,564 rows dropped, no "Could not find response key". Train loss 2.444 at step 1, about 0.01-0.03 at the end.
All three checkpoints: r 16, alpha 32, the 7 projections, modules_to_save null, base revision c1899de2, chat template
byte-identical to `recipes/qwen3-nothink-system.jinja`.

## Dev scores (`rb.eval`, MLX, merged weights, greedy, seed 0, max 384 new tokens)

| Metric (raw, 104 dev rows) | Base Qwen3-0.6B | Local MLX probe (v1.0 data) | Halo ep1 | Halo ep2 | **Halo ep3** |
|---|---|---|---|---|---|
| Strict pass (exact gold output) | 0.0% | 55.8% | 38.5% | 49.0% | **55.8%** |
| JSON parse | 0.0% | 100% | 100% | 100% | **100%** |
| Schema valid | 0.0% | 100% | 97.1% | 98.1% | **99.0%** |
| Validator pass | 0.0% | 82.7% | 63.5% | 79.8% | **84.6%** |
| Entity span F1 | 0.000 | 0.917 | 0.871 | 0.907 | **0.905** |
| False "explicit plan/completed" (of 74 non-explicit) | 0.0% (nothing parses) | 4.1% | 13.5% | 4.1% | **2.7%** |
| content_type accuracy | 0.000 | 0.885 | 0.923 | 0.942 | 0.913 |
| user_intent accuracy | 0.000 | 0.923 | 0.827 | 0.885 | 0.875 |
| suggested_action accuracy | 0.000 | 0.750 | 0.750 | 0.788 | 0.808 |
| ambiguity macro F1 | 0.000 | 0.395 | 0.566 | 0.597 | 0.658 |
| injected_instruction F1 | 0.000 | 0.250 | 0.364 | 0.400 | 0.471 |

**Pick: epoch 3 (checkpoint-324)**, chosen on dev only. sha256: adapter_model.safetensors
`0ec359d57a5e25121cf0e9a5a8ec5c93d72b8de6d1d49746e8ef40d3da74b9d7`, adapter_config.json
`a7c38331e3ec6cbc7258a902eb3382bd5940b75b49953ae8726a76b8e67201f0`.

Caveats:
- Dev guided the v1.1 training-data additions, so dev scores are optimistic. `final_eval` (156 rows, hash-pinned) is
  the only unbiased score and has not been run.
- The MLX probe column trained on v1.0 data (1,040 rows) with a different trainer, so it is a reference, not a
  controlled comparison.
- Weak spots on dev: `reference` intent F1 0.36, `other` content type F1 0.25, `insufficient_detail` F1 0.18,
  `amount` span F1 0.68. Dev eval loss was still falling at epoch 3.
