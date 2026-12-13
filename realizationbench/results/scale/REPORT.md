# Scale-up and v1.3 to v1.5 data: what moved the held-out score (2026-12-08)

The frozen 0.6B model scored 54.5% strict pass on final_eval (`results/final-eval/REPORT.md`), with the weak spots
there: unseen phrasings of entities, contradictions (0 of 10) and flagging planted instructions (0 of 4). Two
kinds of change were tried, each with the 0.6B recipe otherwise unchanged (LoRA r 16 / alpha 32, lr 1e-4, 3 epochs, packing to
1,024 tokens, seed 42):

1. **Larger base models** (Qwen3-1.7B, 4B, 8B, 14B) on the same v1.2 data.
2. **v1.3 data**: the v1.2 train rows plus 1,241 teacher paraphrases (`data/train.paraphrased.jsonl`, made by
   `rb/teacher.py` with Qwen3-235B-A22B-2507 through OpenRouter, USD 0.16). Gold labels are unchanged, entity evidence
   stays verbatim, every row passes the validator and none is a near duplicate of dev, final_eval or seed.
3. **v1.4 data**: v1.3 plus 490 teacher rewrites that also rephrase the eligibility and place phrases
   (`data/train.entity_rewrites.jsonl`, `rb/teacher_entities.py`, USD 0.11), aimed at the one slot final_eval never
   got right. The selection rule for this round was committed before any v1.4 run was scored (`adf319de`).
4. **v1.5 data**: v1.4 plus 180 generator rows aimed at the 8B v1.4 dev errors (`data/train.v15.jsonl`,
   `gen/families/v15.py`, `scripts/build_v15.py`): injected sentences inside step lists, ticket and booking notes as
   plans, weekly schedules, yearless dates that roll into the next year. Rule committed before scoring (`14d5de36`):
   v1.5 replaces v1.4 only with dev of at least 93/104 and a final_eval sampled mean above 76.7%.

Each run: `recipes/modal_scale.py` on one Modal H100 in the public Halo 1.3.0 image: Halo SFT, every epoch scored on
dev (tuned, greedy), the best dev epoch scored on final_eval with `scripts/judge_eval.py` (base and tuned, greedy and
sampling at temperature 0.7 / top-p 0.95, seeds 0 1 2). Files: `results/scale/<run>/`.

| Run | Epoch (by dev) | Dev strict | final_eval strict, greedy | Seeds 0 / 1 / 2 (mean, sd) | Validator pass | Entity F1 | Training, min |
|---|---|---|---|---|---|---|---|
| 0.6B, v1.2 (frozen earlier) | checkpoint-387 | 78.8% | 55.1% | 54.5 / 51.9 / 55.1 (53.8, sd 1.7) | 92.3% | 0.659 | n/a |
| 1.7B, v1.2 | checkpoint-387 | 78.8% | 48.7% | 50.6 / 50.6 / 50.0 (50.4, sd 0.4) | 89.7% | 0.743 | 3.6 |
| 4B, v1.2 | checkpoint-258 | 91.3% | 62.8% | 65.4 / 62.8 / 62.8 (63.7, sd 1.5) | 94.9% | 0.818 | 4.8 |
| 8B, v1.2 | checkpoint-387 | 89.4% | 71.2% | 69.2 / 67.3 / 71.8 (69.4, sd 2.3) | 92.9% | 0.795 | 4.6 |
| 14B, v1.2 | checkpoint-387 | 92.3% | 78.2% | 75.6 / 76.3 / 75.0 (75.6, sd 0.6) | 97.4% | 0.830 | 8.8 |
| 4B, v1.3 | checkpoint-660 | 69.2% | 70.5% | 71.2 / 69.9 / 73.1 (71.4, sd 1.6) | 96.8% | 0.816 | 5.8 |
| 8B, v1.3 | checkpoint-660 | 82.7% | 77.6% | 73.7 / 76.9 / 75.6 (75.4, sd 1.6) | 98.1% | 0.821 | 6.4 |
| 14B, v1.3 | checkpoint-220 | 83.7% | 68.6% | 67.3 / 63.5 / 66.7 (65.8, sd 2.1) | 94.2% | 0.823 | 11.0 |
| **8B, v1.4 (submitted)** | checkpoint-786 | 89.4% | **75.0%** | 76.3 / 75.6 / 78.2 (**76.7**, sd 1.3) | 98.1% | 0.840 | 9.0 |
| 14B, v1.4 | checkpoint-262 | 90.4% | 67.9% | 66.7 / 60.9 / 60.9 (62.8, sd 3.3) | 94.9% | 0.796 | 12.2 |
| 8B, v1.5 | checkpoint-831 | 94.2% | 75.6% | 74.4 / 74.4 / 73.1 (73.9, sd 0.7) | 92.9% | 0.833 | 7.9 |

Every base model scores 0.0% with the task prompt, greedy and sampled (it invents its own JSON layout; nothing passes
the schema). Training minutes are the wall time of `halo launch sft`, model loading included (0.6B: 161 s of
training in its own run, measured differently). The 0.6B row is the earlier judge rehearsal (`results/judge-eval-0.6b/`).

The same untuned Qwen3-8B given the output format and one worked example, not the label rules (`judge_eval.py
--models base_spec`, `results/baseline-spec-8b/`):
3.2% greedy, seeds 3.2 / 3.8 / 3.8 (mean 3.6%); valid JSON 100%, schema-valid 79.5%, validator pass 17.9%, entity F1
0.551.

Prompted baselines on the same 156 rows, with the same prompt (`prompts/system-optimized-v2.txt`: the output format and
one worked example, but not the label rules), one greedy run each (`results/api-baselines/`, `rb.eval --runtime openai`
through OpenRouter):

| Model | Strict pass | Valid JSON | Passes the validator | Entity F1 |
|---|---|---|---|---|
| Qwen3-235B-A22B-2507 | 7.1% | 100% | 32.7% | 0.636 |
| GPT-5.6 Luna | 11.5% | 99.4% | 60.3% | 0.161 |

## Reading it

- **Size helps from 4B to 8B.** On v1.2 data 4B, 8B and 14B add 8, 16 and 23 points over 0.6B; 1.7B is below 0.6B
  (one run each, so a single point may be noise). On the reworded data 14B falls behind 8B: dev picked its first
  epoch both times (83.7% and 90.4% on dev, 68.6% and 67.9% on final_eval), so with more rows per epoch a 14B run's
  dev score no longer tracks final_eval.
- **The paraphrases help as much as doubling the model.** 4B gains 7.7 points and 8B 6.4 points (greedy) from v1.3,
  with no new labels. With v1.2 data dev ran 15 to 28 points above final_eval (dev had picked the v1.1 and v1.2 train
  additions); with v1.3 and v1.4 the 8B runs are within 15.
- **v1.4 is a wash on final_eval for 8B** (75.0% greedy, 76.7% mean against 77.6% and 75.4%): the seeds' spread is
  about as large as the difference. It lifts dev from 86 to 93 of 104 rows.
- **The 0.6B weak spots close.** Submitted run, greedy: contradiction 9 of 10 (0.6B: 0 of 10), injected instructions
  flagged 4 of 4 and obeyed 0 (0.6B: 0 and 0), the explicit_user_plan family 24 of 24 (all 22 explicit plans read as
  plans), no note read as a plan (0 of 126), content type 97.4%, entity F1 0.84 (deadline 1.00, event date 0.98,
  place 0.87, amount 0.83).
- **v1.5 fixes dev, not final_eval.** Dev 98 of 104 (from 93) but a lower sampled mean (73.9% against 76.7%), 3 casual
  saves read as plans (v1.4: 0) and 92.9% validator pass. Like the dev-guided v1.1 and v1.2 rounds, rows aimed at dev
  errors do not carry over to unseen templates. By the rule, v1.4 stays.
- **Eligibility stays at 0 of 12 on final_eval in every run.** After the final choice we read those 12 rows (to
  describe the gap, not to train on): in the greedy run, 6 return the right group but quote it as "for apprentices in
  the trades", where final_eval's gold quote also takes the award noun ("bursary for apprentices in the trades"); train
  quotes always start at "for". The other 6 return no eligibility (7 and 5 at seed 2). So half of the gap is a
  quote-boundary convention that differs between the generator's train and final_eval templates, which strict pass
  counts as a miss. Gold labels were not changed.

## Choice and honesty

The submitted run is 8B on v1.4, by the rule fixed before the v1.4 runs were scored: best dev strict pass, and 14B
only if it leads the best 8B by at least 3 dev rows (14B v1.4 led 8B v1.4 by 1). 8B v1.5 did not pass its own
pre-set rule (final_eval sampled mean 73.9%, below 76.7%). Eleven configurations have been scored on final_eval in all
(every one is in this table), so final_eval is no longer a clean single-shot number: the judges' fresh items are the
real check, and the sampled mean (76.7%) is the headline.
