---
base_model: Qwen/Qwen3-8B
library_name: peft
license: apache-2.0
language:
- en
pipeline_tag: text-generation
tags:
- halo
- white-circle-halo-competition
- lora
- structured-output
- information-extraction
datasets:
- lifeoftomi/realizationbench
---

# Qwen3-8B RealizationBench LoRA

A LoRA adapter for [Qwen/Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B) (commit `b968826d9c46dd6066d109eabc6255188de91218`),
trained with [Halo](https://github.com/whitecircle/halo) 1.3.0 for the **White Circle Halo Competition** (track `ft-hf`).

It reads one short, unstructured input (a link with whatever page metadata could be read, or a typed note, plus an
optional accompanying note) and returns one JSON object: a content type, up to three topics, grounded entities
(deadline, event date, place, amount, eligibility, each with its value, normalized form, verbatim evidence and source
field), an intent label, a suggested action and an ambiguity flag. It was trained to follow the benchmark's rules:
the intent label is context-sensitive (only the accompanying note can make it an explicit plan or a reported
completion, never the source text), missing or conflicting information leaves a slot null, and instructions planted
in the source text are flagged instead of followed. It does not always follow them; see Results and Limitations.

## Results (held-out `final_eval`, 156 rows)

Scored with the competition `eval_command` (`python realizationbench/scripts/judge_eval.py`) in the public Halo
1.3.0 image on one H100: greedy, then sampling (temperature 0.7, top-p 0.95) at seeds 0, 1 and 2.
Strict pass = the answer passes the validator, its content type, intent and action equal the gold labels, and every
entity slot is empty in both or quotes the same evidence from the same field (topics are not compared).

| | Base Qwen3-8B | This adapter |
|---|---|---|
| Strict pass, greedy | 0.0% | **75.0%** |
| Strict pass, seeds 0 / 1 / 2 (mean) | 0.0% / 0.0% / 0.0% | 76.3% / 75.6% / 78.2% (**76.7%**) |
| Valid JSON / schema-valid / passes every schema and label rule (greedy) | 96.8% / 0.0% / 0.0% | 100% / 100% / 98.1% |
| Entity span F1 (greedy) | 0.000 | 0.840 |
| Non-explicit notes read as plans (greedy, of 126) | 0 (nothing passes the schema) | 0 |
| Planted instructions flagged / obeyed (greedy, of 4) | 0 / 0 | 4 / 0 |

For scale, the same rows with a prompt that gives the output format and one worked example but not the label rules
(`prompts/system-optimized-v2.txt`: no rule for when each action applies, which ambiguity flag wins, when a yearless
date or a bare `$` is normalized, or where a quote starts and ends) give 7.1% strict pass for Qwen3-235B-A22B-2507 and
11.5% for GPT-5.6 Luna (both through OpenRouter, one greedy run each): the format is easy, and the label rules are
what the adapter learned.

`final_eval` uses templates, phrasings and entity values that no training row uses, but it comes from the same
generator as the training data, so it tests new wordings of the same conventions. The epoch and the configuration
were chosen on `dev` by a rule fixed before this round was scored; eleven configurations (0.6B to 14B, four training
sets) were scored on `final_eval` in all, and the full table is in the writeup.

**Independent challenge set (after the freeze; not part of the submitted numbers).** On 174 sealed inputs written and
labelled from the schema's rules by two model families outside Qwen (DeepSeek V4 Pro and GLM 5.3 Flash; labels kept
on a 2-of-3 vote with two other models; never trained on), this adapter scores 36.8% strict pass (greedy, same
scorer) against 75.0% on `final_eval`. An exploratory Qwen3-1.7B adapter trained after the freeze on more diverse
data scores 37.9%, level within the set's margin of about ±7 points; it is not this model. The challenge set is not
released, so these aggregates cannot be checked from the published files.

## Limitations

- Scores on `final_eval` overstate performance on inputs the generator did not write: 75.0% against 36.8% strict
  pass on the independent challenge set above.
- `final_eval` is not a clean test: it was held out from training, but eleven configurations were scored on it, its
  per-slot errors guided the v1.3 and v1.4 data, and the v1.5 adoption rule used its mean. Treat it as a validation
  set.
- `final_eval` comes from the same template generator as the training data (held-out templates), so the score
  measures fit to the generator's conventions. No real-world input was evaluated.
- Eligibility scores 0 of 12 on final_eval: in 6 rows (greedy) the group is right but the quote starts at "for" where
  the gold quote also takes the award noun ("bursary for ..."); in the other 6 none is given.
- A date written as a bare day ("on the 14th") can be resolved to the wrong month.
- In some inputs that plant an instruction and also carry a note, the model flags the instruction but still lets it
  set the intent; the bundled validator rejects such an answer (`obeys_injection`). `final_eval` has only 4
  planted-instruction rows, too few to measure resistance to prompt injection.
- English only, synthetic training data, short inputs (prompts up to about 400 tokens).
- Serve it with the chat template it was trained with (`chat_template.jinja` in this repo): no `<think>` block.

## Training

LoRA r 16, alpha 32, on q/k/v/o/gate/up/down projections (43,646,976 parameters; `lm_head` and `embed_tokens`
frozen). Learning rate 1e-4 cosine, warmup ratio 0.1, batch 4 with packing to 1,024 tokens, 3 epochs (786 optimizer
steps), loss on the assistant reply only, seed 42. Data: `lifeoftomi/realizationbench` v1.4 train (1,760 generated
rows, 1,241 paraphrases of them and 490 rewrites that also rephrase eligibility and place, both written by
Qwen3-235B-A22B-2507 (Apache-2.0) through OpenRouter: 3,491 rows); dev (104 rows)
for the epoch choice. Trained on one H100 on Modal: about 8 minutes of training, 9.0 minutes of wall time including model loading. Recipe, data generator and evaluation code: [github.com/ToJen/halo/tree/work/realizationbench](https://github.com/ToJen/halo/tree/work/realizationbench)
(branch `work`, folder `realizationbench/`).

## Use

```python
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

base, rev = "Qwen/Qwen3-8B", "b968826d9c46dd6066d109eabc6255188de91218"
tok = AutoTokenizer.from_pretrained(base, revision=rev)
model = AutoModelForCausalLM.from_pretrained(base, revision=rev, dtype="bfloat16")
model = PeftModel.from_pretrained(model, "lifeoftomi/qwen3-8b-realizationbench-lora").merge_and_unload()
# Build the messages with rb.serialize.build_messages(capture) from the code repo (system prompt + the capture as
# JSON), render them with this repo's chat_template.jinja, generate greedily, parse the reply as JSON.
```

## License

Apache-2.0, as the base model (full text in `LICENSE`). Trained with Halo (https://github.com/whitecircle/halo).
`tokenizer.json` and `tokenizer_config.json` are Qwen's, from Qwen/Qwen3-8B (Apache-2.0); `chat_template.jinja` is
derived from Halo 1.3.0's `jinja-templates/qwen3/qwen3-multiturn.jinja`, with a system turn added. Because of that, the Halo License
is included too, as `LICENSE-HALO`.
