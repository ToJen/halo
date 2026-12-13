# Halo smoke run: Qwen3-0.6B LoRA, 10 steps, one Modal H100

Pipeline check, not a quality result. Run 2026-12-08 03:46 UTC with `modal run recipes/modal_train.py --recipe smoke`
(image `public.ecr.aws/whitecircle/halo:hopper-1.3.0` + `whitehalo==1.3.0`, recipe `recipes/qwen3-0.6b-smoke.yaml`,
data `build/halo-sft/halo-smoke` = train 1,460 rows + the first 16 dev rows). Modal cost: $0.09, paid from credits.

| Check (recipes/README.md checklist) | Result |
|---|---|
| Rows rejected or dropped | 0 / 1,476 ("Filtered out 0/1476"); no "Could not find response key" |
| Trainable parameters | 10,092,544 (1.67% of 606,142,464), LoRA only; embed_tokens and every base weight frozen |
| Loss | finite at every step: train 2.444 (step 1) -> 1.667 (step 10); eval_loss 1.578 at step 10 |
| Masking | about 1,588 of 3,722 attended tokens per step are trained, consistent with the reply share of a row |
| Steps | 108 optimizer steps per epoch (packing merges ~13.5 rows per step), so the full recipe runs 324 steps |
| Adapter files | adapter_config.json, adapter_model.safetensors, chat_template.jinja, tokenizer.json, tokenizer_config.json |
| adapter_config | r 16, alpha 32, the 7 projections, modules_to_save null, base Qwen/Qwen3-0.6B at c1899de2 |
| Template | checkpoint chat_template.jinja is byte-identical to recipes/qwen3-nothink-system.jinja |
| Adapter vs base, train row 0 (`compare.json`) | 196/196 LoRA modules, all lora_B non-zero, logits differ (max 16.9), gold-reply NLL 3.997 -> 2.312 |
| Checked merge (`merge.json`) | 196/196 deltas applied, none zero, no LoRA left, lm_head/embed_tokens still tied |

sha256 (checkpoint-10): adapter_model.safetensors `4d94386b5fc6a7e1d9ffbe378e3c8a94bf3533e519cec26cc9d94c36d6442efd`,
adapter_config.json `a7c38331e3ec6cbc7258a902eb3382bd5940b75b49953ae8726a76b8e67201f0`,
chat_template.jinja `89db91159fe14bd8630fdd27b1ba92f32d7a639435f239ea55ad5bb55dbd002d`.

Watch in the full run: after only 10 steps the adapter's greedy reply to train row 0 still starts with prose
("assistant\nOkay, let's see...") instead of JSON. Expected this early (the local MLX probe needed hundreds of steps);
the full run's dev scores decide.

`modal_run.txt` is the console log with the local upload listing removed and paths scrubbed.
