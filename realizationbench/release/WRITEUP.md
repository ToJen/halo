# RealizationBench: Evidence. Not assumptions.

*A post-training study in grounded structured inference.*

*White Circle Halo Competition, track `ft-hf`. Team lead: @ToJen.*

**Try it:** the demo on this page sends one input (a link's text, a note, or both) to the fine-tuned model and to
the untuned base model, side by side, and runs the benchmark's validator on both answers.

## What and why

RealizationBench is a benchmark and post-training study in grounded structured inference. One short, unstructured
input (a link's title, description and page text, or a typed note, with an optional accompanying note) must become
one JSON object in which every extracted fact is backed by a verbatim quote. The task combines context-sensitive
classification (a content type, and an intent label that only the accompanying note can make explicit), evidence
attribution, handling of missing information, ambiguity and conflicting evidence, flagging instructions embedded
in the input instead of following them, and strict schema adherence checked by a deterministic validator. We
post-trained **Qwen3-8B** with **Halo** on synthetic data from a seeded generator, compared it on held-out templates
and phrasings from the same generator with the untuned model and with much larger models prompted with the output
format but not the label rules, and measured how the score moves with model size and with data quality.

## Task

Input: a link (a source label such as web or a social platform, metadata status, title, description, body) or a
typed note, plus an accompanying note (`user_note`) if any. Output (schema v0.2): `content_type`, up to 3 `topics`,
five entity slots (deadline, event_date, place, amount, eligibility; each with value, normalized form, verbatim
evidence and source field, or null), `user_intent` (unknown / reference / inspiration / explicit_plan /
explicit_completed; read only from the note), `suggested_action` and `ambiguity`.
The rules make it hard: evidence must be an exact substring of the field it cites; dates and money are normalized
only when unambiguous; only the accompanying note can make an intent explicit, never the source text; conflicting
source and note null the slot; instructions embedded in the source text must be flagged, not followed. The headline
metric is strict pass: the answer passes the validator, its content type, intent and action equal the gold labels,
and every entity slot is empty in both or quotes the same evidence from the same field (topics are not compared; the
validator checks the ambiguity flag against the input).

## Data

A deterministic, seeded generator writes fictional inputs from templates and phrase pools and derives every label
with the same code the validator checks. Splits are disjoint by template, pool shard, entity value and counterfactual
group, so held-out rows share no template, pool phrase or entity value with training (they still come from the same
generator; see Limitations): train 1,760, dev 104, final_eval 156 (hash-pinned since v1.0), plus 50 hand-written
seeds. Two train-only supplements (v1.1, v1.2) were chosen from dev errors, so dev is optimistic and final_eval is the
score we report.

v1.3 adds 1,241 paraphrases of the train rows. A teacher (Qwen3-235B-A22B-2507 through OpenRouter, zero data
retention) rewrites only the text fields. The gold output is kept, every evidence span must survive verbatim, rows whose
label depends on exact wording are skipped, and a paraphrase is rejected if it changes a null field or a plan or
completion cue, adds a date or amount, or comes near any dev, final_eval or seed row. Cost: USD 0.16.

v1.4 adds 490 more teacher rewrites that may also rephrase the eligibility and place phrases ("open to X", "X can
apply", "held at X"); dates and amounts stay verbatim, a value must sit inside its quote without cue words, place
names are kept, and every v1.3 check and the validator apply to the new labels. Cost: USD 0.11. Train for the submitted
model: 3,491 rows.

## Method

Halo 1.3.0 SFT on one H100 (Modal), LoRA r 16 / alpha 32 on the 7 projections, lr 1e-4 cosine, packing to 1,024
tokens, 3 epochs, loss on the reply only, seed 42, and a no-think chat template used identically for training and
serving. We started with Qwen3-0.6B (55.1% strict on final_eval) and changed only two things: the base model size,
then the data (v1.3, v1.4). Each run picks its epoch on dev and is scored on final_eval with the competition eval
command.

## Results (final_eval, 156 held-out rows, public Halo image, one H100)

| | Qwen3-8B, task prompt | Qwen3-8B, format prompt | **Qwen3-8B + this LoRA** |
|---|---|---|---|
| Strict pass, greedy | 0.0% | 3.2% | **75.0%** |
| Strict pass, sampled seeds 0 / 1 / 2 (mean) | 0 / 0 / 0 (0.0%) | 3.2 / 3.8 / 3.8 (3.6%) | 76.3 / 75.6 / 78.2 (**76.7%**) |
| Passes every schema and label rule | 0.0% | 17.9% | 98.1% |
| Entity span F1 | 0.00 | 0.55 | 0.84 |
| Non-explicit notes read as plans (of 126) | - | - | 0 |
| Planted instructions flagged / obeyed (of 4) | 0 / 0 | - | 4 / 0 |

The last two rows count small subsets of final_eval (126 rows whose gold intent is not an explicit plan or completion,
and only 4 rows with a planted instruction): they show no such error on this set, not that the model cannot make one.

The format prompt (`prompts/system-optimized-v2.txt`) gives the output keys, their allowed values, the evidence and
normalization formats and one worked example, but not the label rules (when each action applies, which ambiguity flag
wins, when a yearless date or a bare `$` is normalized, where a quote starts and ends). Given that prompt, much larger
models reach 7.1% strict pass (Qwen3-235B-A22B-2507) and 11.5% (GPT-5.6 Luna), each from a single greedy run. The
output format is easy to produce; the label rules, which that prompt does not state, are what the fine-tuning
teaches.

What moved the score (greedy strict pass on final_eval; every configuration we ran):

| Base model | v1.2 data | v1.3 (+ paraphrases) | v1.4 (+ entity rewrites) | v1.5 (+ dev-error rows) |
|---|---|---|---|---|
| Qwen3-0.6B | 55.1% | | | |
| Qwen3-1.7B | 48.7% | | | |
| Qwen3-4B | 62.8% | 70.5% | | |
| Qwen3-8B | 71.2% | 77.6% | **75.0% (76.7% mean)** | 75.6% (73.9% mean) |
| Qwen3-14B | 78.2% | 68.6% | 67.9% | |

- Size helps from 4B to 8B; the 1.7B point is a single run and may be noise. On the reworded data, dev picked 14B's
  first epoch both times and those checkpoints did worse on final_eval, so 14B's dev score stopped tracking it.
- At 4B and 8B the paraphrases add about as much as doubling the model (4B +7.7, 8B +6.4, one greedy run each)
  without a single new label; at 14B the final_eval score fell (78.2% to 68.6%, see the bullet above).
- The 0.6B model's weak spots close: contradictions 9 of 10 (was 0 of 10), planted instructions flagged 4 of 4 (was
  0), the plan family passes 24 of 24 and all 22 explicit plans are read as plans (greedy), no non-explicit note read
  as a plan.
- v1.4 is a wash on final_eval for 8B (75.0% greedy and 76.7% mean, against 77.6% and 75.4% for v1.3, inside the seeds'
  spread) and lifts dev from 86 to 93 of 104 rows. The submitted run follows a rule committed before any v1.4 run was
  scored: best dev, and 14B only with a lead of 3 or more dev rows (it led by 1).
- v1.5 added 180 generator rows aimed at the submitted model's 11 dev errors: dev rose from 93 to 98 of 104, the
  final_eval mean fell to 73.9% and 3 non-explicit notes were read as plans, so by its pre-set rule (dev 93+ and a final_eval
  mean above 76.7%) it was not adopted. Rows aimed at dev errors fixed dev and nothing else, as in our v1.1 and v1.2
  rounds. Eleven configurations (the 0.6B model and the ten sweep runs) were scored on final_eval in all, so it is no
  longer a clean single-shot number; the judges' fresh items are the real check.

**Independent challenge set (after the freeze; not part of the submitted numbers).** final_eval shares the training
data's generator, so we also scored the frozen adapter on a challenge set built without it: 174 inputs written, with
their labels, from the schema's written rules by two model families outside Qwen (DeepSeek V4 Pro and GLM 5.3 Flash),
kept only where the labels survived a 2-of-3 vote with two other models, sealed, and never trained on. With the same
scorer and greedy decoding, the submitted 8B adapter scores 36.8% strict pass there (64 of 174), against 75.0% on
final_eval. An exploratory Qwen3-1.7B adapter, trained after the freeze on more diverse data (new inputs written and
labelled by Qwen3-235B-A22B-2507), scores 37.9% (66 of 174), level with the 8B: on 174 rows the margin is about ±7
points, and a selection rule fixed in advance prefers a sibling 1.7B run at 37.4%. That 1.7B is not the submitted
model, the challenge set is not released (only these aggregates are), and its aggregate scores informed which
post-freeze experiment ran next.

## Exploratory: the same task on a phone (not the submitted model)

After the freeze we trained two small models with the same Halo SFT LoRA recipe, on the same more diverse data as the
exploratory 1.7B above (6,418 rows: new inputs written and labelled by Qwen3-235B-A22B-2507, validator-checked).
The 0.6B model is run D6 (Qwen3-0.6B, 11 minutes of training on one H100 on Modal), and the 1.7B is run D6a. We
exported both to 8-bit GGUF and ran them with llama.cpp (release b12977, Metal, all layers on the GPU) in a small
research app on a physical iPhone 16 Pro (iOS 27.2.1).

- **Quality on the phone.** On the dev split (104 rows, greedy; it also helped pick the checkpoint, so read these
  as phone-versus-server, not as test scores), the phone scored 83.7% strict for 0.6B and 75.0%
  for 1.7B. The same checkpoints scored 84.6% and 76.0% unquantized on an H100, so quantization and the phone cost
  one row each. On 91 and 95 of the 104 rows, the phone's output was identical to the server's character for
  character. 4-bit costs far more (74.0% and 60.6%), so we quote 8-bit. The 1.7B 8-bit run logged no network path;
  the 0.6B 8-bit run came before the app logged the network, and the 4-bit runs were online.
- **Speed in Airplane Mode.** Wi-Fi and Bluetooth were off, and the app recorded no network path at all. The 0.6B
  8-bit model gave its first token in 0.12 s and a whole record in 1.8 s (median of 20 dev rows), decoding at
  65.8 tok/s. At 4-bit it took 1.3 s at 88.3 tok/s. The memory iOS charges to the app stayed under 400 MiB, with no
  memory termination in any run; the model file is memory-mapped and not charged there (resident memory 1,023 MiB
  for the 0.6B and 2,127 MiB for the 1.7B at 8-bit, at least 2,975 MiB left available). The 1.7B took 4–5 s per record, measured
  while the phone was thermally throttled: on the cable, continuous inference took it to "serious" within about three
  minutes.
- **The film.** The phone segment is the phone's own screen, recorded in real time: a camera photo of a poster read
  and structured on the phone (below). A USB cable was attached for control and screen capture; it carries no
  internet.

### From a photo

We then asked whether the same small model can work from a picture instead of typed text. A text reader on the phone
turns the photo into lines with boxes, a fixed rule turns the lines into the model's usual input (the first line as
the title, the rest as the body), and the 0.6B model returns its usual record, quoting the text it was given.

- **Benchmark.** We drew 128 synthetic images with known labels: 96 posters, notices, forms, tables, receipts and
  handwritten notes from templates (half of them degraded by blur, compression, rotation, a camera angle, dim light,
  noise, a photo of paper on a table, or a covered line), and 32 hand-written documents in wording the templates
  never use (a recipe card, a how-to, a certificate, a parking ticket and so on). Labels follow the same rules and
  validator as the text benchmark. Both sets were frozen before any training.
- **Readers.** Apple's built-in text recognizer read 98–100% of the labelled values exactly. Two small open readers
  did worse on these images: OCRia-nano (97% at version 1.0, 93% at 1.5, benchmarked only) and Mirage, a 21.6 MB
  vision model from Cactus (66–72%; rotation was its weak point). Mirage was frozen; we trained none of the readers.
- **The model matters more than the reader.** On the 32 hand-written documents read by Apple's recognizer (one
  greedy run per image on a Mac, the same 8-bit files as the phone), the 0.6B checkpoint got the whole record right
  (content type, intent, action and all five fields) on 20 of 32. Hand-written rules got 4, Cactus's 121M Needle 3
  extractor (with the same rules for the labels it cannot produce) 2, the untuned Qwen3-0.6B 0, and the 1.7B
  checkpoint 18. On the 96 templated images the rules do better (82 of 96 with Apple's reader) because they were
  written against those templates. Needle 3 and Mirage are not Hugging Face Transformers models, so Halo cannot
  train them; a LoRA with Cactus's own local tool on the same photo rows (one epoch on CPU) left Needle at 2 of 32.
- **One more Halo run.** We re-ran the 0.6B recipe with 1,331 extra rows: training images (names disjoint from the
  evaluation sets) read by Mirage, with labels re-derived for what was actually read (USD 1.23 on Modal). This adapts
  the text model to text read from images; it never sees pixels, and no vision model was trained. The checkpoint was
  chosen on the text dev sets, as before. On the hand-written documents it got 22 of 32 right (20 before), filled no
  unsupported field (5 of 51 before) and flagged 4 of 4 conflicts and embedded instructions (2 of 4 before): small
  samples. It costs something on text: 74.0% strict on the dev split against 84.6%, mostly content type, so we keep
  it as a separate exploratory checkpoint.
- **On the phone, offline.** With Airplane Mode on, a camera photo of a poster went from photo to a checked record
  in 2.9 s (Apple's reader, 0.33 s to read it, first token at 0.16 s) and 2.8 s with Mirage, every field right
  (thermal state nominal, at most 609 MiB charged to the app). Each quoted value is traced back to its box on the
  photo. Run on the phone over all 32 hand-written images with both readers (online, one run each; at most 642 MiB
  charged to the app), it matched the Mac's result on every image (22 and 15 of 32), at a median 2.3 s per photo.

These checkpoints are exploratory and are not the submitted model. The figures are dev-split figures from one
phone. To check them, [huggingface.co/lifeoftomi/qwen3-0.6b-realizationbench-edge](https://huggingface.co/lifeoftomi/qwen3-0.6b-realizationbench-edge)
holds the D6 adapter, its 8-bit GGUF (sha256 `a647d3afb74b062d0c48dc04440f13fce457361c98f5e7d6cc383e1afd802744`), the
per-row phone results, the device report and the research app's source.

## Supporting research: a multimodal bake-off

Not the submitted model: nothing here was trained into the adapter or changes its numbers. After the freeze we asked
which small, openly licensed models can do the jobs that sit around a grounded extractor on a device (hearing,
speaking, seeing, searching and screening), how they compare under one protocol, and what carries over to a real
phone. It ran on one shared 16 GB laptop and one phone at no cost, except a three-minute Halo smoke test that trained
a LoRA on Gemma 4 E2B with image rows on one Modal H100 (about USD 0.2, not yet in the Modal figures under Platforms
used).

- **Surveyed versus run.** A registry catalogues 323 distinct models (conversions and quantisations folded into their
  model) for speech recognition and synthesis, voice activity, diarization, sound, retrieval, vision, OCR, video,
  extraction and safety. For these, licence, size and runtime were read from each repository; cataloguing ran nothing.
  Separately, 98 systems were run on our own frozen sets: open models (often through a community port or
  quantisation), operating-system built-ins, rule-based tools and our own fine-tunes. One of the 98 gave no valid
  measurement. Only run systems carry numbers here.
- **One protocol.** Licences were read before any download: non-commercial models were benchmarked as research-only
  and never trained on, and gated models (no terms were accepted) and models that execute their own downloaded code
  were not run. Every evaluation set was hashed and made read-only before the first model was scored; every model got
  the same inputs, prompts and settings; results carry n, raw counts and 95% bootstrap intervals, and overlapping
  intervals are reported as ties. Data: public sets under their licences and synthetic sets written for the benchmark;
  no real personal data and no voice cloning.
- **Deterministic normalisation beat a better recogniser.** Voice note, then speech recognition (Cohere Transcribe 2.0
  nano), then the 0.6B checkpoint D6 from the phone section. On 50 synthetic notes, each rendered by two synthetic
  voices (n = 100), the share of notes with every gold date, amount and place right was 42% from the raw transcript
  and 66% after a 0.05 ms spoken-to-written normaliser for numbers, ordinals, currency and dates (+24 points, 95% CI
  +14 to +35; 24 fixed, none broken). A deterministic date rule after the model brought it to 71%, against 72% when
  the model reads the notes' true typed text (76% with the same rule). The normaliser was written for failure types
  already seen, tuned only on a separate dev split and frozen before any test transcript was normalised. Every
  recogniser gained 19 to 35 points except the operating system's own (+6), which already writes dates in digits;
  switching to this recogniser from five others moved the score by 10 points or less, significantly only once. In the
  same spirit, spelling out numbers and dates before speech synthesis let every engine say all 48 dates and 32
  amounts, and a deterministic allow-list gate took permission violations of small tool-proposing models (given only a
  tool list) from 19 and 23 per 100 requests to 0. Mac only; the speech is synthetic.
- **Limits of scale.** The four leading English recognisers tied on 215 real utterances (7.2–8.1% word error rate;
  paired differences between neighbours include zero), so size, speed, languages and number formatting separate them.
  Untuned small models (Qwen3-0.6B, Qwen3.5-0.8B, Nemotron 3.5 Bolt E2B, Needle 3), with or without constrained
  decoding or label definitions in the prompt, were 25 to 78 points below the post-trained 0.6B D6 on content-type
  accuracy (on exposed development sets). Qwen3.5-2B did not improve on Qwen3.5-0.8B enough to justify four times the
  latency, and larger image embedders added nothing measurable over SigLIP2-B/16.
- **Specialised models: what they buy and cost.** Qwen3.5-0.8B was the best small model on photos (95% of objects
  named, 90–100% on spatial questions) but never declined to answer: it drew a box for all 47 absent objects.
  Qwen3-VL-2B read documents most precisely (0.4% character error) and said "cannot tell" on 14 of 15 blurred objects,
  at about three times the latency (2.2 against 0.75 s per prompt) and twice the memory. Giving a model the photo's
  OCR text instead of the photo dropped object recognition from 91–97% to 6–24%. Silero VAD (2.3 MB) was the most
  robust voice detector in noise (frame F1 94.5 at 0 dB SNR). The operating system's OCR read 97.8% of key values at
  0.14 s per image, against 88% for PP-OCRv5 mobile (22 MB). In retrieval, specialised off-the-shelf embedders beat
  our interpolated model on two of three public sets (the separate retrieval entry reports this).
- **Negative results.** The best prompt-injection classifier (F1 0.988 on untrusted source text) still flagged 14 of
  70 legitimate user instructions, and every text-only detector flagged 16–100% of them: which text is untrusted has
  to be decided by the application, not a classifier. NLI fact checkers got 21–53% of date and time format paraphrases
  right. Off-the-shelf MS MARCO-style cross-encoder rerankers lowered nDCG@10 on SciFact (0.73–0.77 against 0.86) and
  ArguAna (0.37–0.47 against 0.63). Given the same transcript and frames, small vision-language models answered "what
  was on screen when the narrator said X" at or below chance, while aligning recogniser timestamps with per-frame
  labels answered it 94–98% of the time.
- **On a physical phone, with connectivity left on.** The finalists ran on an iPhone 16 Pro (8 GB, iOS 27.2.1) on the
  cable, one model per app launch, thermal state recorded per stage; radios were not touched, so these runs are on the
  device but not shown offline. On 40 real English clips, five recognisers' word error rates on the phone were within
  0.3 points of the laptop's on the same clips (Cohere Transcribe nano's transcripts were identical on all 40), and
  Qwen3.5-0.8B gave the laptop's answer on 59 of 60 image prompts. Parakeet Ultra took about 0.05 s per clip at 670
  MiB charged to the app, a smaller Parakeet variant 119 MiB, and Apple's recogniser, which runs in a system process,
  left the app at 26 MiB. After a 0.6B recogniser's first Core ML compile (357 s, about 6 minutes; 26 s to reload) the
  phone reached the "serious" thermal state: the run was stopped, the phone cooled for 8 minutes until it reported
  "nominal", and the stages after the compile were re-timed. The Kokoro speech-synthesis and vision stages still ran
  warm (fair to serious), so their latencies are pessimistic. A voice-note chain (voice activity, recognition, D6, the
  system voice) gave first audio 2.16 s after the end of the note (median, 2.64 s p90, n = 10 after the cool-down) at
  about 1 GB charged to the app, without the normaliser. Memory here is the app's phys_footprint, which leaves out
  most memory-mapped model weights.
- **Deployment limits.** KittenTTS-2 nano, the best-balanced small speech synthesiser on the laptop, did not run on
  the phone: it needs an iOS ONNX Runtime binary, the official package repository returned 404 and its download host
  failed TLS verification, so no untrusted build was fetched. The normaliser, post-model rules and verbaliser are
  Python and not yet on the phone, so the phone chain is a latency measurement, not a quality result. The voice-note
  speech was synthetic, the PII, injection, fact-check and permission sets were template-built, laptop timings come
  from one shared machine and phone timings from one phone.

### Where each on-device figure was measured

- **Phone, offline verified** (Airplane Mode; the app logged no network path or interface at the start and end of
  each run; USB cable attached): the 0.6B and 1.7B speed and memory runs, the 1.7B 8-bit dev-split quality run, the four
  camera photo-to-record runs, and the separate retrieval entry's search test.
- **Phone, network available or not logged:** the 0.6B 8-bit dev-split quality run (before the app logged the
  network), the 4-bit quality runs, the 32-image repeatability run and the bake-off phone session. The apps have no
  networking code, but these runs do not show offline operation.
- **Mac only:** the photo benchmark scores (readers, rules, Needle 3 and the 0.6B and 1.7B checkpoints), the
  voice-note results, and every other bake-off figure.
- **Server:** training, every final_eval, challenge-set and unquantized dev score (Modal H100), and the two prompted
  baselines (OpenRouter).
- **Publisher-reported:** no score in this writeup. Only third-party model sizes and parameter counts are as
  published.

## Limitations

- final_eval overstates how well the model handles inputs the generator did not write: on the independent challenge
  set above, the submitted adapter's strict pass falls from 75.0% to 36.8%.
- final_eval is not a clean test. It was held out from training, but eleven configurations were scored on it, its
  per-slot errors guided the v1.3 and v1.4 data, and the v1.5 adoption rule used its mean. Treat it as a validation
  set.
- final_eval comes from the same template generator as the training data (held-out templates, phrasings and
  entities), so the score measures fit to the generator's conventions. No real-world input was evaluated.
- Eligibility scores 0 of 12 on final_eval in every run. Reading those rows after the final choice (greedy run): in 6
  the model names the right group but quotes "for apprentices in the trades" where the gold quote is "bursary for
  apprentices in the trades" (train quotes always start at "for"); in the other 6 it gives none. Strict pass counts a
  different quote boundary as a miss; we did not change any gold label.
- A date written as a bare day ("on the 14th") can be resolved to the wrong month.
- When the source text plants an instruction and the input also carries a note, the model can flag the instruction
  yet still let it set the intent. The validator rejects that answer (`obeys_injection`); the demo's "Embedded
  instruction" example shows it. final_eval has only 4 planted-instruction rows, too few to measure resistance to
  prompt injection.
- Plans and completions in a note are recognised from a fixed list of cue phrases, so the benchmark's rules (and the
  validator) miss some natural wordings ("made these").
- The on-device figures come from other, exploratory checkpoints (text: the dev split only; photos: camera photos of
  one poster and the 32 hand-written images), on one iPhone, with a cable attached. Only some phone runs were verified offline,
  and some ran while the phone was thermally throttled (see "Where each on-device figure was measured").
- The bake-off is supporting research, not a test of the submitted model: its voice-note speech is synthetic, its
  safety sets are template-built, most of it ran on one shared laptop, and its phone session did not show offline
  operation.
- English only, synthetic data, short inputs.

## Reproduce

From a clean checkout of [github.com/ToJen/halo](https://github.com/ToJen/halo) (branch `work`) in the public Halo
1.3.0 image on one GPU:

```bash
bash realizationbench/scripts/reproduce.sh                       # retrain with Halo, then score base and tuned
python realizationbench/scripts/judge_eval.py --adapter lifeoftomi/qwen3-8b-realizationbench-lora   # score the published adapter
```

The first command takes 16 minutes on one H100 (8 of them training); in our rehearsal from a clean checkout the
retrained model scored 73.1% greedy and 74.8% mean over the three seeds, within two points of the submitted run. A
second rehearsal on Dec 11, from the final tree, took 13.2 minutes and scored 74.4% greedy and 75.6% mean
(`results/reproduce-2026-12-11/`).
Every run in the tables has its files under `realizationbench/results/` (`scale/REPORT.md` for the sweep).

## Third-party materials

- Qwen/Qwen3-8B, commit `b968826d9c46dd6066d109eabc6255188de91218`, Apache-2.0 (also Qwen3-0.6B, 1.7B, 4B and 14B in
  the sweep).
- Halo 1.3.0 (image `public.ecr.aws/whitecircle/halo:hopper-1.3.0`, competition branch at `d18283633f24`).
- Teacher for the v1.3 and v1.4 rewrites: Qwen3-235B-A22B-2507 (Apache-2.0) through OpenRouter. Baselines: the same
  model and GPT-5.6 Luna through OpenRouter.
- Exploratory photo work: Cactus-Compute/mirage (revision `76c1e9e5`, Apache-2.0) and Cactus-Compute/needle3
  (revision `d6c7d6a2`, Apache-2.0) through cactus-compute 4.3.1 (engine 4.2.2, Apache-2.0 binaries);
  llamaindex/OCRia-nano 1.0.1 and 1.5.0 through LiteParse 2.22.0 / 2.23.3 (benchmarked only, under its licence; its
  outputs were not used for training); Apple's Vision framework on macOS and iOS. Fonts for the synthetic images:
  Geist, Oswald, Merriweather, Inconsolata, Caveat, Patrick Hand (SIL OFL).
- Supporting research (bake-off): the third-party models named in that section, each at a recorded revision under
  its own licence (read before use), run for evaluation, plus the Gemma 4 E2B Halo smoke test; public evaluation data
  under their licences: LibriSpeech, FLEURS, EdAcc, AMI, FSD50K (CC0 and CC BY clips), DEMAND and MUSAN noise, BEIR
  SciFact, NFCorpus and ArguAna, and Open Images V7 photos. None of it is in this repository or in the submitted
  model's data.
- No external datasets for the submitted model.

## Platforms used

- **Modal**: every GPU job, one H100 each in the public Halo image, USD 39.20 of Modal credits in all and nothing
  billed (Modal's billing report, Dec 1-11): training and evaluating the submitted model, with the ten-run sweep and
  the reproduce and eval rehearsals (USD 16.53, about 3.8 H100-hours); post-freeze research: distillation, the small
  edge checkpoints for the phone and the photo study (USD 21.04, about 4.8 H100-hours; the photo run USD 1.23); and
  the demo's model server (one L40S, scales to zero; USD 1.63). Checkpoints live on a Modal Volume.
- The separate retrieval entry (track `ft-gemma`) also used Modal and reports its own Modal spend there; none of it
  is in the figures above.
- **OpenRouter**: the teacher for the v1.3 and v1.4 rewrites (USD 0.27) and the two prompted baselines (USD 0.13).
- **Hugging Face**: the adapter, the dataset, and this page.

Coding agent: Claude Code (Claude Opus 5.5) planned, built and verified the pipeline with the team lead.
