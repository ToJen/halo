# Submission

<!-- One page at most. This file says in words what submission.yaml says in fields, so keep the two in step:
update this file in the same commit as the manifest, and state no number here that the manifest does not hold. -->

## Track

- Track: ft-hf
- Model: Qwen/Qwen3-8B
- Category (optimization tracks): <!-- data-processing | tokenization | sft-step-time | async-rl | weight-sync | other -->
- Reference row (optimization tracks): <!-- the row ID, the same value as extra.reference_row in submission.yaml -->
- Best-use tracks: modal, openrouter
- Team lead: @ToJen
- Branch of the public fork that holds the final code: work

## What changed and why

Halo is unchanged; the submission adds `realizationbench/`: a dataset generator, teacher rewriters, Halo SFT
recipes, an eval harness, a demo and the scripts below. RealizationBench is a benchmark for grounded structured
inference. We post-trained Qwen/Qwen3-8B with Halo 1.3.0 (LoRA r16, 3 epochs, one H100) to turn one short
unstructured input (a link's page text or a typed note, with an optional accompanying note) into one schema-valid JSON
object with a content type, evidence-grounded deadline, date, place, amount and eligibility (verbatim quotes), an
intent label, an action and an ambiguity flag. The task's rules: only the accompanying note may make the intent
explicit, missing or conflicting evidence leaves a slot null, and instructions embedded in the source text must be
flagged, not followed.
The training data is
the generator's train split plus teacher rewrites of it (1,241 paraphrases with labels unchanged, 490 that also rephrase
eligibility and place), which teach the same facts in more wordings; the held-out set uses templates and phrasings no
training row uses, from the same generator. Given the output format and one example but not the label rules, the untuned model scores 3.2%
greedy, and qwen3-235b-a22b-2507 7.1% and gpt-5.6-luna 11.5% (one greedy run each).

## Result

Strict pass rate on realizationbench final_eval (passes the validator; content type, intent and action equal gold;
every entity slot null in both or the same evidence from the same field), % of 156 rows:
**0.0 (base Qwen/Qwen3-8B) -> 76.7 (adapter)**, mean of 3 repeats. Conditions: eval_command on one H100 in the
public Halo 1.3.0 image, bf16, batch 64, max 384 new tokens, sampling temperature 0.7 top-p 0.95 at seeds 0, 1, 2;
base with its own template and the task prompt; adapter = checkpoint-786 of the v1.4 run, training seed 42.

- greedy: 0.0 -> 75.0
- sampled seed 0: 0.0 -> 76.3
- sampled seed 1: 0.0 -> 75.6
- sampled seed 2: 0.0 -> 78.2

Not part of this result: the writeup's section "Supporting research: a multimodal bake-off" covers post-freeze
research on other, small open models (speech, audio, retrieval, vision, safety) with frozen sets, confidence
intervals, licence gates and one physical phone.

## How to reproduce

```bash
bash realizationbench/scripts/reproduce.sh
```

One GPU, measured on an H100: 16.0 minutes for the whole command (dataset build, Halo training of the recipe
`realizationbench/recipes/qwen3-8b-realizationbench-lora.yaml` on `realizationbench/data/sft-v14`, then scoring base
and the new checkpoint). In that rehearsal the retrained model scored 73.1 greedy and 74.8 mean over the 3 seeds.
To score the published adapter only (finetune.eval_command):
`python realizationbench/scripts/judge_eval.py --adapter lifeoftomi/qwen3-8b-realizationbench-lora`.

## What it builds on

Nothing published by others beyond Halo 1.3.0 (the training stack) and the Qwen3 models (the base, and
qwen3-235b-a22b-2507 as the rewrite teacher through OpenRouter).

## Limits

final_eval was held out from training but is not a clean test: eleven configurations were scored on it, its per-slot
errors guided the v1.3 and v1.4 data, and the v1.5 adoption rule used its mean (a later dev-guided round was not
adopted: 73.9% mean); the submitted run was chosen on dev by a rule committed beforehand. final_eval comes from the
same template generator as train (held-out templates), so it measures fit to the generator's conventions; no
real-world input was evaluated. Eligibility scores 0 of 12 on final_eval: in 6 rows (greedy) the group is right but the
quote starts at "for" where the gold quote also takes the award noun ("bursary for ..."), in the other 6 none is
given; gold labels were not changed. A bare day ("on the 14th") can resolve to the wrong month. With a planted
instruction and an accompanying note together, the model can flag the instruction yet let it set the intent (the validator
rejects it); final_eval has only 4 planted-instruction rows. English, synthetic data, short inputs.

## Acknowledgment

<!-- Filled once per participant, after reading the Competition Terms and the README of this branch. -->

- Rules read and accepted by: @ToJen, 2026-12-07
