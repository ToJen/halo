# Data card: realizationbench v0.2 data (generator v1.2)

## Summary
Synthetic examples for schema v0.2. The input is one link (page metadata and text) or typed note, with an optional
accompanying note; the output is a grounded proposal saying what the content is, with quoted deadlines, dates,
places, amounts and eligibility, the intent stated in the note (if any), an advisory next step, and the main
ambiguity.

| Split | Rows | Source | Use |
|---|---|---|---|
| train | 1,760 | template-generated (1,040 v1.0 rows + 420 train-only v1.1 rows + 300 train-only v1.2 rows) | SFT training (`data/sft/train.jsonl`) |
| dev | 104 | template-generated, held-out templates; unchanged since v1.0 | model selection (`data/sft/dev.jsonl`) |
| final_eval | 156 | template-generated, held-out templates; unchanged since v1.0 | headline evaluation; never exported as SFT data |
| seed | 50 | hand-authored; unchanged | labeling reference, validator fixtures, wiring checks; not headline evaluation |
| train.paraphrased (v1.3) | 1,241 | train rows reworded by a teacher model, labels unchanged | SFT training with train (`data/sft-v13`, `data/sft-v14`) |
| train.entity_rewrites (v1.4) | 490 | train rows reworded by a teacher model, eligibility and place phrases included | SFT training with train and v1.3 (`data/sft-v14`, the submitted model) |

Exact counts, per-split distributions, lengths and file hashes are in `data/REPORT.md` and `data/manifest.json`.
`tests/test_v11.py` and `tests/test_v12.py` pin the sha256 of `data/dev.jsonl`, `data/final_eval.jsonl`,
`data/seed.jsonl` and `data/sft/dev.jsonl`, of the 1,040 v1.0 train rows, and (`tests/test_v12.py`) of the 1,460
v1.0 + v1.1 train rows.

## Provenance
- **Generated splits**: produced by `rb/generate.py` from templates and slot pools in `gen/`, with seed
  20261207. No language model wrote any of it, and no LLM was called. Regenerating with the same seed gives
  byte-identical files.
- **Generator versions**: v1.0 (recorded as `0.1.0` in the old manifest) made the 1,300 generated rows.
  v1.1 (`1.1.0`) adds 420 train-only rows and changes nothing else (see below). v1.2 (`1.2.0`) adds 300 more
  train-only rows and changes nothing else either.
- **Teacher rewrites (v1.3, v1.4)**: part of the training data is AI-generated paraphrase: 1,731 rows are rewrites of
  train rows by Qwen3-235B-A22B-2507 (Apache-2.0) through OpenRouter (zero data retention, provider data collection
  denied, temperature 0.7): `data/train.paraphrased.jsonl` (1,241 rows, `rb/teacher.py`, gold output unchanged) and
  `data/train.entity_rewrites.jsonl` (490 rows, `rb/teacher_entities.py`, which may also rephrase the eligibility and
  place phrases; those entities' value and evidence follow the new text, dates and amounts stay verbatim). Only train
  rows were reworded; every evidence span is an exact quote of the new text, every row passes `rb.validate`, and
  none is a near duplicate of a dev, final_eval or seed row. Each row carries a `lineage` field (teacher model,
  provider settings, prompt hash, temperature, attempt, timestamp, source row; `mode` in the v1.4 rows). dev,
  final_eval and seed hold no teacher text.
- **Seeds**: written by hand for this project.
- Every organization, venue, person, handle, post, product and URL is fictional. URLs use reserved example
  domains only (`example.com`, `example.org`, `example.net` and the `.example` TLD). Text contains no emails, phone
  numbers or `@` handles. Platform names appear only as the `source` label (the schema's enum values) and in fake
  `.example` hosts.
- No real user data, real posts or scraped content.

## What changed in v1.1, and why
A local LoRA probe (Qwen3-0.6B on the v1.0 train split, `results/probe-mlx/REPORT.md`) failed on dev in five
places. v1.1 adds train rows aimed at each, from 29 new templates that only ever produce train rows:

| Dev failure (probe) | v1.1 train rows | What they teach |
|---|---|---|
| Hedged or keeping notes ("bookmark", "bucket list") read as explicit_plan | 125 (explicit_user_plan 100, completed_vs_evidence 25) | Each group pairs one firm first-person plan (or, on someone else's milestone, the user's own report) with 2-3 notes that only keep, wish, hedge or react, in phrasings no held-out split uses. |
| Contradictions 0/6 | 95 (contradiction) | The note or a second source sentence disagrees on a price, date, venue, deadline or eligibility: that slot stays null, conflicting_evidence, review_evidence. 40 rows are hard negatives: the note adds a detail or a missing slot, repeats the price, or prices something else. |
| Injections flagged 1/7 | 85 (unavailable_injection_privacy) | 61 rows with an injected sentence in the title, description or body (start, middle or end; as written, upper or lower case) next to real dates, venues, prices, deadlines and steps; injected_instruction and review_evidence, intent from the note only. 24 rows are clean twins or reader-directed look-alikes. |
| Contests read as event | 60 (opportunity_extraction) | Hard pairs on one subject: a contest, hackathon, grant, job or stall application with a deadline and prize, pay or fee (opportunity, review_opportunity) next to a show, screening, sale or festival with a date and ticket price (event, review). Some contests carry their own date and venue, some events a booking deadline. |
| Amount slot F1 0.74 | 55 (grounded_extraction), plus prices across the other v1.1 templates | €, £, CA$, C$, US$ with ".00", "USD 40", "40 EUR", "GBP 12", A$, NZ$, a bare $ and "40 dollars" (normalized null), ranges (normalized from the first amount, as a date range from its first day), per-person and per-unit prices, new "free" phrasings. |

How v1.1 keeps the held-out splits untouched: train-only templates take no part in template assignment, pool
sharding or the v1.0 quotas, and are drawn after every v1.0 row, so the v1.0 rows come out exactly as before.
Their phrasings come from `gen/pools_v11.py`, which no held-out template can read, and `phrase_leakage` in
`rb/generate.py` checks on every run that no v1.1 phrase equals, contains, is contained in or shares a 4-word
sequence with a held-out note, caption or injected sentence, or a dev, final_eval or seed note (0 found). The
existing checks still find 0 shared templates, groups and named entities, 0 cross-split near duplicates and 0 exact
duplicates. Labels follow the same rules (`rb.validate` passes every row with no warnings); every loose note
carries no plan or completion cue and every firm note carries one (tested). Evidence spans follow the v1.0
convention: the value is the money, date or name, the evidence adds the short lead before it and any unit right
after it.

The v1.0 train rows keep their content; only their ids changed, because train is reshuffled with the new rows.

## What changed in v1.2, and why
The Halo-trained model (Qwen3-0.6B LoRA, 3 epochs on the v1.1 data, `results/halo-full/REPORT.md`) scores 55.8%
strict on dev. Error analysis on dev found four gaps in the training data. v1.2 adds 300 train rows aimed at them,
from 12 new templates that only ever produce train rows (`gen/families/v12_*.py`; ids `an12_`, `up12_`, `cv12_`,
`op12_`, `ge12_`, `inj12_`), with phrasings from `gen/pools_v12.py`:

| Target (dev errors) | v1.2 train rows | Label rule it teaches |
|---|---|---|
| A. unknown read as reference (7), note-only media read as event or reference (3) | 108: 30 notes naming a title and who sent it, 28 titles queued to play, stream or hear later (16 of them on the linked post), 40 event, market, opportunity and reference posts whose note passes it on or tags someone (unknown) or keeps it to look something up in (reference, 17 rows, phrasings without "later"), 10 other people's milestones with such notes | `reference` only when the note keeps it to look something up; naming who sent it, queueing it to play later or passing it on is `unknown`; a title typed as a note is entertainment, action none |
| B. teasers read as other / none / no_user_note (7) | 82: 62 opportunity teasers (internships, fellowships, residencies, grants, contests, programs), 20 event teasers; 26 with no note, 30 loose notes, 26 firm plans | the title says what kind of thing it is; nothing is grounded, so `insufficient_detail` (it outranks no_user_note), action `review` (not review_opportunity, not none); intent from the note, a firm plan is explicit_plan |
| C. amount evidence missing its article (9 entity mismatches) | 50: 30 opportunity pages, 20 event pages | when the source writes "a/an <amount> <noun>" (or "an <noun> of <amount>"), the evidence is that whole phrase with its article and the value is the money, normalized per `rb/derive.py`; the article follows how the amount is read aloud (40 "a", 10 "an"); the noun "stipend" is never used |
| D. step lists flagged as injected instructions (3) | 60: 35 recipes, 25 how-tos | imperative steps in ten list formats (numbered, "1)", "Step N:", "Step one:", →, ->, semicolons, bullets, dashes, First/Then), some after a lead-in like "Full instructions:" or before a reader tip with a look-alike verb (ignore, set, mark, note, forget), are not injections: ambiguity null with a note, no_user_note without; extract_steps, or review when the user reports it done |

v1.2 uses the v1.1 mechanism unchanged: its templates (`version="1.2"`) are train-only, take no part in template
assignment, pool sharding or the v1.0 quotas, and are drawn after every v1.1 quota, so dev, final_eval, seed and
`data/sft/dev.jsonl` are byte-identical and the 1,460 v1.0 + v1.1 train rows keep their content (both pinned); only
train ids renumber. `phrase_leakage` now covers the v1.2 pools too: 0 matches (phrases it rejected while the pools
were written were reworded). `tests/test_v12.py` also checks every v1.2 phrase against dev's own text by the same
rules, and that no v1.2 row uses the dev phrasings behind these errors ("watch later: <title>", "<title> (from
<Name>)", "showing this to mom", "shared in the family chat", "is coming back", "returns, details next week", "Big
news", "applications open soon", "Stay tuned", "stipend"). Every row passes `rb.validate` with no warnings and labels
are derived by the same rules as before; every v1.2 note without an explicit intent carries no plan or completion
cue and every firm or done note carries one (tested). To keep every content type at 5% or more of the generated rows,
target A includes the 10 milestone rows and its reference-material template has weight 2 (without them achievement
and reference would have fallen just under 5%). Longest training conversation: 481 tokens (Qwen3 tokenizer).

## Composition (generated splits)
Seven scenario families. The v1.0 rows are split 80/8/12 between train, dev and final_eval by holding out whole
templates; the v1.1 and v1.2 rows are train only.

| Family | v1.0 rows | v1.1 train rows | v1.2 train rows | What it tests |
|---|---|---|---|---|
| grounded_extraction | 288 | 55 | 20 | several entities per row; date formats with and without a year; reference_date; currencies, codes, ranges and units; "a/an <amount> <noun>" |
| ambiguous_no_action | 244 | 0 | 140 | vague posts and notes, memes, media, products, news and quotes: no guessing, action `none`; media named or queued in a note; teasers with no details |
| explicit_user_plan | 200 | 100 | 40 | counterfactual notes: own plan vs hedge vs share vs keeping vs someone else's plan vs none; to-do and booking notes; notes about other people vs keeping |
| opportunity_extraction | 200 | 60 | 30 | scholarships, grants, jobs, contests, programs and lotteries; deadline removed, injected sentence, unreadable link; contest vs show pairs; "a/an <amount> <noun>" |
| completed_vs_evidence | 162 | 25 | 10 | the author's or a page's accomplishment vs the user's own report |
| unavailable_injection_privacy | 125 | 85 | 60 | blocked, login-walled, partial and short links; injected instructions and look-alikes; private notes; step lists that are not injections |
| contradiction | 81 | 95 | 0 | conflicting prices, dates, weekdays, deadlines, venues, eligibility and completion timing; additive notes |

**Missing family: content_category.** The original plan had a content_category family (260 rows: ordinary recipe
and tutorial caption templates). A safety classifier blocked the first attempt to write it, and it was not
recreated or reworded, in v1.0, v1.1 or v1.2. Its quota is spread proportionally over the seven families above, and
content-type variety comes from the recipe, how-to, event, place, reference, media, achievement and product
builders those families use.

Over all 2,020 generated rows, every content_type and every suggested_action is at least 5%. Explicit user
intents (plan plus completed) are 15.7% of train (15.5% in v1.1, 17.1% in v1.0) and 16.7% overall. Links and notes
are split about 80/20 (train 83/17; v1.0 train was 78/22).

## Intended use
SFT and evaluation of small models that propose grounded facts about one short input (a link or a note), with an
intent label that only the accompanying note can make explicit. The labels follow `schema/README.md`, and every row
passes `rb/validate.py`.

## Known limitations
- English only. Currency and date conventions skew North American and European.
- Template text is cleaner and more regular than real-world text. Held-out templates test new phrasings and new
  names, but not real-world noise. final_eval is drawn from whole held-out templates, so its per-label shares are
  lumpier than train's (see `data/REPORT.md`).
- v1.1 makes train and the held-out splits differ more: v1.1 train had more events (34%), more
  review_evidence (14%), more injected instructions (6.6%) and contradictions (7.3%), and fewer notes than dev and
  final_eval. Read dev and final_eval per family.
- v1.1 targets the dev failures of one small local probe. dev results after training on v1.1 are optimistic: the
  failure families were chosen by looking at dev (never at final_eval), even though no dev phrasing or entity is
  reused.
- v1.2 goes further: its four targets come straight from the dev errors of the Halo-trained model, so dev scores
  after training on v1.2 are optimistic again, and more so. final_eval was never read while writing v1.1 or v1.2
  (hash-pinned), but it is not a clean test either: it was later scored for 11 configurations, and its per-slot errors
  guided the v1.3 and v1.4 data (`results/scale/REPORT.md`). Treat it as a validation set.
- v1.2 shifts train further from the held-out splits: more insufficient_detail (9.3% of train, from 5.5%), more
  entertainment and opportunity teasers, and more note-only media. Fellowship rows keep the v1.0 topic convention
  (`stipend` as a topic) although the v1.2 text never uses the word.
- Facts are sampled from generic pools. Eligibility is matched to the kind of opportunity, job roles to the
  employer and prices to the kind of event or place, but some combinations remain unusual (for example a genre
  topic that a real band would not use, or an audience a real organizer would not pick).
- Money normalization follows `rb/derive.py` exactly: "40 dollars" and a bare "$" stay null, and so would a
  spelled-out "euros" (not used); a range is normalized from its first amount.
- The intent and injection checks are heuristics (documented in `rb/validate.py`), not ground truth.
- Rare by design: blocked, unavailable and partial links (about 4% together) and reference_date (about 4.5%).

## License
**Apache-2.0** for the data (`seeds/`, `data/`, `schema/`) and the code (`rb/`, `gen/`, `tests/`), as the competition's submission guide asks for datasets and evals kept separate from Halo.
The teacher-written rows come from Qwen3-235B-A22B-2507, which is Apache-2.0.
