# X post draft (owner posts it from their own account; its URL goes in finetune.post)

Evidence. Not assumptions. Post-trained Qwen3-8B to turn short unstructured inputs into grounded JSON: every fact quoted from the input, every answer checked by a validator.

One H100, 8 minutes of LoRA training with White Circle's Halo:
- 3.6% -> 76.7% of 156 held-out benchmark inputs (same generator as the training data) turned into a record that passes the validator and matches the reference labels and quotes (same model: output format and one example in the prompt vs fine-tuned; mean of 3 runs)
- GPT-5.6 Luna and a 235B model given the same prompt (format and one example, not the label rules): 11.5% and 7.1%, one greedy run each
- On that set: 0 of 126 non-explicit notes read as plans, 4 of 4 planted instructions flagged (only 4 such rows)

Try it, plus the writeup, data and model: https://huggingface.co/spaces/lifeoftomi/realizationbench-demo

#HaloCompetition

## 280-character versions (X counts the link as 23)

Text only (279):

Evidence. Not assumptions. We post-trained Qwen3-8B with White Circle's Halo to turn short unstructured text into grounded JSON, every fact quoted and validator-checked: 3.6% → 76.7% on 156 held-out inputs after 8 min of LoRA on one H100. https://huggingface.co/spaces/lifeoftomi/realizationbench-demo #HaloCompetition

With the phone (279; only if the photo section is published):

Evidence. Not assumptions. Qwen3-8B post-trained with Halo turns text into grounded JSON, every fact quoted and checked: 3.6% → 76.7% on 156 held-out inputs (8 min LoRA, one H100). A 0.6B sibling reads a photo offline on an iPhone in 3 s. https://huggingface.co/spaces/lifeoftomi/realizationbench-demo #HaloCompetition
