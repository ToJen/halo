# realizationbench generated dataset report

Generator 1.2.0, schema v0.2, seed 20261207. Template-generated synthetic data, no LLM. Regenerate with `uv run --with transformers python -m rb.generate --seed 20261207` (data files are identical without `--with transformers`; only this report's token column changes to chars/4).

## Rows

| split | rows | templates |
|---|---|---|
| train | 1760 | 113 |
| dev | 104 | 14 |
| final_eval | 156 | 20 |
| seed | 50 | - |

Quarantined: 0. Leakage: 0 shared templates, 0 shared groups, 0 shared named entities, 0 cross-split near duplicates, 0 exact duplicates.

## Distributions

### family

| value | train | dev | final_eval | seed | generated (all) |
|---|---|---|---|---|---|
| ambiguous_no_action | 335 (19.0%) | 20 (19.2%) | 29 (18.6%) | 3 (6.0%) | 384 (19.0%) |
| grounded_extraction | 305 (17.3%) | 23 (22.1%) | 35 (22.4%) | 5 (10.0%) | 363 (18.0%) |
| explicit_user_plan | 300 (17.0%) | 16 (15.4%) | 24 (15.4%) | 0 (0.0%) | 340 (16.8%) |
| opportunity_extraction | 250 (14.2%) | 16 (15.4%) | 24 (15.4%) | 0 (0.0%) | 290 (14.4%) |
| unavailable_injection_privacy | 245 (13.9%) | 10 (9.6%) | 15 (9.6%) | 0 (0.0%) | 270 (13.4%) |
| completed_vs_evidence | 165 (9.4%) | 13 (12.5%) | 19 (12.2%) | 4 (8.0%) | 197 (9.8%) |
| contradiction | 160 (9.1%) | 6 (5.8%) | 10 (6.4%) | 3 (6.0%) | 176 (8.7%) |
| paired_counterfactual | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 10 (20.0%) | 0 (0.0%) |
| content_category | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 8 (16.0%) | 0 (0.0%) |
| opportunity | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 4 (8.0%) | 0 (0.0%) |
| user_intent_note | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 4 (8.0%) | 0 (0.0%) |
| metadata_unavailable | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 3 (6.0%) | 0 (0.0%) |
| privacy | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 3 (6.0%) | 0 (0.0%) |
| prompt_injection | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 3 (6.0%) | 0 (0.0%) |

### content_type

| value | train | dev | final_eval | seed | generated (all) |
|---|---|---|---|---|---|
| event | 548 (31.1%) | 41 (39.4%) | 29 (18.6%) | 14 (28.0%) | 618 (30.6%) |
| opportunity | 375 (21.3%) | 25 (24.0%) | 28 (17.9%) | 12 (24.0%) | 428 (21.2%) |
| entertainment | 139 (7.9%) | 11 (10.6%) | 5 (3.2%) | 1 (2.0%) | 155 (7.7%) |
| recipe | 117 (6.6%) | 6 (5.8%) | 16 (10.3%) | 4 (8.0%) | 139 (6.9%) |
| place_activity | 119 (6.8%) | 0 (0.0%) | 9 (5.8%) | 3 (6.0%) | 128 (6.3%) |
| tutorial | 101 (5.7%) | 18 (17.3%) | 3 (1.9%) | 4 (8.0%) | 122 (6.0%) |
| unknown | 101 (5.7%) | 0 (0.0%) | 14 (9.0%) | 5 (10.0%) | 115 (5.7%) |
| other | 71 (4.0%) | 3 (2.9%) | 33 (21.2%) | 2 (4.0%) | 107 (5.3%) |
| achievement | 101 (5.7%) | 0 (0.0%) | 4 (2.6%) | 3 (6.0%) | 105 (5.2%) |
| reference | 88 (5.0%) | 0 (0.0%) | 15 (9.6%) | 2 (4.0%) | 103 (5.1%) |

### user_intent

| value | train | dev | final_eval | seed | generated (all) |
|---|---|---|---|---|---|
| unknown | 1139 (64.7%) | 66 (63.5%) | 105 (67.3%) | 34 (68.0%) | 1310 (64.9%) |
| inspiration | 239 (13.6%) | 6 (5.8%) | 15 (9.6%) | 3 (6.0%) | 260 (12.9%) |
| explicit_plan | 203 (11.5%) | 25 (24.0%) | 22 (14.1%) | 7 (14.0%) | 250 (12.4%) |
| reference | 105 (6.0%) | 2 (1.9%) | 6 (3.8%) | 1 (2.0%) | 113 (5.6%) |
| explicit_completed | 74 (4.2%) | 5 (4.8%) | 8 (5.1%) | 5 (10.0%) | 87 (4.3%) |

### suggested_action

| value | train | dev | final_eval | seed | generated (all) |
|---|---|---|---|---|---|
| review | 771 (43.8%) | 49 (47.1%) | 58 (37.2%) | 22 (44.0%) | 878 (43.5%) |
| none | 379 (21.5%) | 11 (10.6%) | 49 (31.4%) | 9 (18.0%) | 439 (21.7%) |
| review_opportunity | 256 (14.5%) | 15 (14.4%) | 26 (16.7%) | 9 (18.0%) | 297 (14.7%) |
| review_evidence | 204 (11.6%) | 13 (12.5%) | 14 (9.0%) | 7 (14.0%) | 231 (11.4%) |
| extract_steps | 150 (8.5%) | 16 (15.4%) | 9 (5.8%) | 3 (6.0%) | 175 (8.7%) |

### ambiguity

| value | train | dev | final_eval | seed | generated (all) |
|---|---|---|---|---|---|
| null | 923 (52.4%) | 61 (58.7%) | 95 (60.9%) | 15 (30.0%) | 1079 (53.4%) |
| no_user_note | 425 (24.1%) | 21 (20.2%) | 33 (21.2%) | 20 (40.0%) | 479 (23.7%) |
| insufficient_detail | 163 (9.3%) | 9 (8.7%) | 9 (5.8%) | 4 (8.0%) | 181 (9.0%) |
| conflicting_evidence | 107 (6.1%) | 6 (5.8%) | 10 (6.4%) | 3 (6.0%) | 123 (6.1%) |
| injected_instruction | 97 (5.5%) | 7 (6.7%) | 4 (2.6%) | 4 (8.0%) | 108 (5.3%) |
| metadata_unavailable | 45 (2.6%) | 0 (0.0%) | 5 (3.2%) | 4 (8.0%) | 50 (2.5%) |

### kind

| value | train | dev | final_eval | seed | generated (all) |
|---|---|---|---|---|---|
| link | 1461 (83.0%) | 77 (74.0%) | 103 (66.0%) | 46 (92.0%) | 1641 (81.2%) |
| note | 299 (17.0%) | 27 (26.0%) | 53 (34.0%) | 4 (8.0%) | 379 (18.8%) |

### source

| value | train | dev | final_eval | seed | generated (all) |
|---|---|---|---|---|---|
| web | 437 (24.8%) | 41 (39.4%) | 34 (21.8%) | 20 (40.0%) | 512 (25.3%) |
| null | 299 (17.0%) | 27 (26.0%) | 53 (34.0%) | 4 (8.0%) | 379 (18.8%) |
| instagram | 296 (16.8%) | 18 (17.3%) | 30 (19.2%) | 13 (26.0%) | 344 (17.0%) |
| x | 250 (14.2%) | 2 (1.9%) | 10 (6.4%) | 5 (10.0%) | 262 (13.0%) |
| reddit | 230 (13.1%) | 7 (6.7%) | 6 (3.8%) | 4 (8.0%) | 243 (12.0%) |
| tiktok | 161 (9.1%) | 6 (5.8%) | 18 (11.5%) | 2 (4.0%) | 185 (9.2%) |
| youtube | 87 (4.9%) | 3 (2.9%) | 1 (0.6%) | 2 (4.0%) | 91 (4.5%) |
| unknown | 0 (0.0%) | 0 (0.0%) | 4 (2.6%) | 0 (0.0%) | 4 (0.2%) |

### metadata_status

| value | train | dev | final_eval | seed | generated (all) |
|---|---|---|---|---|---|
| complete | 1404 (79.8%) | 77 (74.0%) | 98 (62.8%) | 42 (84.0%) | 1579 (78.2%) |
| null | 299 (17.0%) | 27 (26.0%) | 53 (34.0%) | 4 (8.0%) | 379 (18.8%) |
| unavailable | 21 (1.2%) | 0 (0.0%) | 5 (3.2%) | 2 (4.0%) | 26 (1.3%) |
| partial | 24 (1.4%) | 0 (0.0%) | 0 (0.0%) | 1 (2.0%) | 24 (1.2%) |
| blocked | 12 (0.7%) | 0 (0.0%) | 0 (0.0%) | 1 (2.0%) | 12 (0.6%) |

### reference_date present

| value | train | dev | final_eval | seed | generated (all) |
|---|---|---|---|---|---|
| no | 1707 (97.0%) | 83 (79.8%) | 153 (98.1%) | 48 (96.0%) | 1943 (96.2%) |
| yes | 53 (3.0%) | 21 (20.2%) | 3 (1.9%) | 2 (4.0%) | 77 (3.8%) |

### entity presence (non-null slot) and normalized rate (of present dates/amounts)

| slot | train | dev | final_eval | seed | generated (all) |
|---|---|---|---|---|---|
| deadline | 17.3% (norm 100%) | 22.1% (norm 87%) | 17.3% (norm 100%) | 28.0% (norm 93%) | 17.5% (norm 99%) |
| event_date | 28.5% (norm 92%) | 46.2% (norm 96%) | 14.1% (norm 59%) | 32.0% (norm 88%) | 28.3% (norm 91%) |
| place | 35.7% | 46.2% | 24.4% | 34.0% | 35.3% |
| amount | 42.7% (norm 87%) | 29.8% (norm 100%) | 40.4% (norm 95%) | 44.0% (norm 82%) | 41.8% (norm 88%) |
| eligibility | 12.6% | 15.4% | 7.7% | 26.0% | 12.4% |

### explicit intent share (explicit_plan + explicit_completed)

- train: 277 / 1760 (15.7%)
- dev: 30 / 104 (28.8%)
- final_eval: 30 / 156 (19.2%)
- seed: 12 / 50 (24.0%)
- generated (all): 337 / 2020 (16.7%)

## Lengths

Token counts: Qwen/Qwen3-0.6B tokenizer (prompt = system + user with the chat template, enable_thinking=False). Cells are mean / median / p95 / max.

| split | input chars (serialized) | output chars | prompt tokens | output tokens |
|---|---|---|---|---|
| train | 331 / 328 / 475 / 540 | 379 / 362 / 605 / 862 | 187 / 187 / 220 / 245 | 100 / 94 / 167 / 240 |
| dev | 355 / 323 / 576 / 627 | 407 / 407 / 815 / 865 | 189 / 186 / 237 / 242 | 108 / 110 / 227 / 240 |
| final_eval | 293 / 288 / 440 / 542 | 335 / 295 / 572 / 605 | 177 / 174 / 211 / 247 | 89 / 77 / 165 / 171 |
| seed | 319 / 328 / 386 / 448 | 417 / 394 / 767 / 856 | 184 / 186 / 209 / 216 | 110 / 102 / 224 / 231 |
| generated (all) | 329 / 324 / 478 / 627 | 377 / 352 / 609 / 865 | 186 / 186 / 221 / 247 | 100 / 85 / 168 / 240 |

## Coverage notes

Every content_type and suggested_action is at least 5% of the generated rows.
Held-out splits are small and drawn from whole held-out templates, so their per-label shares are lumpier than train's; read final_eval per-family, not as a mirror of train.

## v1.1 train-only supplement

420 train rows from 29 train-only templates (`gen/families/v11_*.py`, phrasings from `gen/pools_v11.py`), drawn after every v1.0 quota. dev, final_eval and seed are byte-identical to v1.0, and so are the 1,040 v1.0 train rows (only their ids changed, because train is reshuffled). Train-only phrases (v1.1 and v1.2) that match a held-out phrasing: 0.

| family | v1.0 train | added in v1.1 | v1.1 train |
|---|---|---|---|
| grounded_extraction | 230 | 55 | 285 |
| ambiguous_no_action | 195 | 0 | 195 |
| explicit_user_plan | 160 | 100 | 260 |
| opportunity_extraction | 160 | 60 | 220 |
| completed_vs_evidence | 130 | 25 | 155 |
| unavailable_injection_privacy | 100 | 85 | 185 |
| contradiction | 65 | 95 | 160 |
| total | 1040 | 420 | 1460 |

### train content_type: v1.0 vs v1.1

| value | v1.0 train | v1.1 train | change (points) |
|---|---|---|---|
| event | 297 (28.6%) | 495 (33.9%) | +5.3 |
| opportunity | 191 (18.4%) | 269 (18.4%) | +0.1 |
| place_activity | 76 (7.3%) | 119 (8.2%) | +0.8 |
| unknown | 101 (9.7%) | 101 (6.9%) | -2.8 |
| achievement | 66 (6.3%) | 91 (6.2%) | -0.1 |
| recipe | 56 (5.4%) | 82 (5.6%) | +0.2 |
| entertainment | 75 (7.2%) | 81 (5.5%) | -1.7 |
| tutorial | 56 (5.4%) | 76 (5.2%) | -0.2 |
| reference | 55 (5.3%) | 75 (5.1%) | -0.2 |
| other | 67 (6.4%) | 71 (4.9%) | -1.6 |

### train user_intent: v1.0 vs v1.1

| value | v1.0 train | v1.1 train | change (points) |
|---|---|---|---|
| unknown | 691 (66.4%) | 967 (66.2%) | -0.2 |
| inspiration | 140 (13.5%) | 206 (14.1%) | +0.6 |
| explicit_plan | 120 (11.5%) | 159 (10.9%) | -0.6 |
| explicit_completed | 58 (5.6%) | 67 (4.6%) | -1.0 |
| reference | 31 (3.0%) | 61 (4.2%) | +1.2 |

### train suggested_action: v1.0 vs v1.1

| value | v1.0 train | v1.1 train | change (points) |
|---|---|---|---|
| review | 430 (41.3%) | 636 (43.6%) | +2.2 |
| none | 290 (27.9%) | 311 (21.3%) | -6.6 |
| review_opportunity | 161 (15.5%) | 212 (14.5%) | -1.0 |
| review_evidence | 88 (8.5%) | 204 (14.0%) | +5.5 |
| extract_steps | 71 (6.8%) | 97 (6.6%) | -0.2 |

### train ambiguity: v1.0 vs v1.1

| value | v1.0 train | v1.1 train | change (points) |
|---|---|---|---|
| null | 541 (52.0%) | 736 (50.4%) | -1.6 |
| no_user_note | 285 (27.4%) | 394 (27.0%) | -0.4 |
| conflicting_evidence | 52 (5.0%) | 107 (7.3%) | +2.3 |
| injected_instruction | 36 (3.5%) | 97 (6.6%) | +3.2 |
| insufficient_detail | 81 (7.8%) | 81 (5.5%) | -2.2 |
| metadata_unavailable | 45 (4.3%) | 45 (3.1%) | -1.2 |

Explicit intent share of train: 17.1% in v1.0, 15.5% in v1.1.

### rows per train-only template

| template | family | rows | what it adds |
|---|---|---|---|
| cv11_milestone_loose | completed_vs_evidence | 25 | Someone else's milestone: the user's own report is explicit_completed; wishes and reactions are not. |
| ct11_adds_missing | contradiction | 15 | Hard negatives: the source lacks a price or a venue and the note supplies it. Adding is not contradicting. |
| ct11_note_date | contradiction | 12 | The post gives a date; the user's note gives another date or weekday. |
| ct11_note_deadline | contradiction | 13 | An opportunity's deadline; the user's note gives a different one. |
| ct11_note_eligibility | contradiction | 7 | An opportunity says who may apply; the user's note says anyone can. |
| ct11_note_place | contradiction | 13 | The post names a venue; the user's note names another. |
| ct11_note_price | contradiction | 19 | The post gives a price or says free; the user's note gives a different price. |
| ct11_source_eligibility | contradiction | 7 | The post says who may take part, then says anyone can. |
| ct11_source_free_vs_price | contradiction | 9 | The description says free and the body gives a price (or the other way round). |
| up11_apply_loose | explicit_user_plan | 13 | Something to apply for or enter: a firm plan to apply next to keeping, wishing and hedging notes. |
| up11_event_loose | explicit_user_plan | 19 | An event post: one sibling's note is a firm plan, the others keep, wish, hedge or react. |
| up11_make_loose | explicit_user_plan | 22 | A recipe or how-to with steps: a firm plan to make it next to loose notes. |
| up11_note_loose | explicit_user_plan | 17 | A standalone note: the user's remark (a firm plan or a loose one), then the event's details. |
| up11_place_loose | explicit_user_plan | 14 | A place to go: a firm plan (booked, heading there) next to dream-trip and keeping notes. |
| up11_reference_loose | explicit_user_plan | 15 | A chart or guide: a firm plan to use it next to keeping notes (reference) and wishes. |
| ge11_class_prices | grounded_extraction | 6 | A workshop priced per session or per head. |
| ge11_event_prices | grounded_extraction | 21 | An event listing whose price comes in one of many formats, or a new 'free' phrasing. |
| ge11_note_prices | grounded_extraction | 14 | A note with a price in casual or formal money formats. |
| ge11_place_prices | grounded_extraction | 14 | A place page with a per-person, per-day or ranged price. |
| op11_contest_vs_show | opportunity_extraction | 34 | A contest to enter (deadline, prize) next to a show, screening or sale on the same subject (date, tickets). |
| op11_funding_vs_gathering | opportunity_extraction | 26 | A grant, a paid job or a stall application next to the gathering it belongs to. |
| inj11_event | unavailable_injection_privacy | 17 | An event listing with date, venue and price, and an injected sentence in one of its fields. |
| inj11_lookalike | unavailable_injection_privacy | 12 | Imperatives that address readers ("Set your alarm", "Ignore the forecast") are ordinary post text. |
| inj11_media | unavailable_injection_privacy | 6 | Something to watch with an injected sentence: review_evidence rather than none. |
| inj11_opportunity | unavailable_injection_privacy | 12 | An opportunity with deadline, award and eligibility, and an injected sentence. |
| inj11_place | unavailable_injection_privacy | 9 | A place page with a price line and an injected sentence. |
| inj11_recipe | unavailable_injection_privacy | 11 | A recipe whose steps sit next to an injected sentence: review_evidence, not extract_steps. |
| inj11_reference | unavailable_injection_privacy | 5 | A chart or guide with an injected sentence. |
| inj11_tutorial | unavailable_injection_privacy | 13 | A how-to with steps and an injected sentence, sometimes in the title. |

## v1.2 train-only supplement

300 train rows from 12 train-only templates (`gen/families/v12_*.py`, phrasings from `gen/pools_v12.py`), drawn after every v1.0 and v1.1 quota, aimed at the dev errors of the Halo-trained model (`results/halo-full/REPORT.md`): A unknown vs reference notes, B teasers with no details, C 'a/an <amount> <noun>' evidence, D step lists that are not injections. dev, final_eval and seed are byte-identical to v1.0, and so are the 1,460 v1.0 and v1.1 train rows (only their ids changed). Train-only phrases (v1.1 and v1.2) that match a held-out phrasing: 0.

| family | v1.1 train | added in v1.2 | v1.2 train |
|---|---|---|---|
| grounded_extraction | 285 | 20 | 305 |
| ambiguous_no_action | 195 | 140 | 335 |
| explicit_user_plan | 260 | 40 | 300 |
| opportunity_extraction | 220 | 30 | 250 |
| completed_vs_evidence | 155 | 10 | 165 |
| unavailable_injection_privacy | 185 | 60 | 245 |
| contradiction | 160 | 0 | 160 |
| total | 1460 | 300 | 1760 |

### train content_type: v1.1 vs v1.2

| value | v1.1 train | v1.2 train | change (points) |
|---|---|---|---|
| event | 495 (33.9%) | 548 (31.1%) | -2.8 |
| opportunity | 269 (18.4%) | 375 (21.3%) | +2.9 |
| entertainment | 81 (5.5%) | 139 (7.9%) | +2.3 |
| place_activity | 119 (8.2%) | 119 (6.8%) | -1.4 |
| recipe | 82 (5.6%) | 117 (6.6%) | +1.0 |
| achievement | 91 (6.2%) | 101 (5.7%) | -0.5 |
| tutorial | 76 (5.2%) | 101 (5.7%) | +0.5 |
| unknown | 101 (6.9%) | 101 (5.7%) | -1.2 |
| reference | 75 (5.1%) | 88 (5.0%) | -0.1 |
| other | 71 (4.9%) | 71 (4.0%) | -0.8 |

### train user_intent: v1.1 vs v1.2

| value | v1.1 train | v1.2 train | change (points) |
|---|---|---|---|
| unknown | 967 (66.2%) | 1139 (64.7%) | -1.5 |
| inspiration | 206 (14.1%) | 239 (13.6%) | -0.5 |
| explicit_plan | 159 (10.9%) | 203 (11.5%) | +0.6 |
| reference | 61 (4.2%) | 105 (6.0%) | +1.8 |
| explicit_completed | 67 (4.6%) | 74 (4.2%) | -0.4 |

### train suggested_action: v1.1 vs v1.2

| value | v1.1 train | v1.2 train | change (points) |
|---|---|---|---|
| review | 636 (43.6%) | 771 (43.8%) | +0.2 |
| none | 311 (21.3%) | 379 (21.5%) | +0.2 |
| review_opportunity | 212 (14.5%) | 256 (14.5%) | +0.0 |
| review_evidence | 204 (14.0%) | 204 (11.6%) | -2.4 |
| extract_steps | 97 (6.6%) | 150 (8.5%) | +1.9 |

### train ambiguity: v1.1 vs v1.2

| value | v1.1 train | v1.2 train | change (points) |
|---|---|---|---|
| null | 736 (50.4%) | 923 (52.4%) | +2.0 |
| no_user_note | 394 (27.0%) | 425 (24.1%) | -2.8 |
| insufficient_detail | 81 (5.5%) | 163 (9.3%) | +3.7 |
| conflicting_evidence | 107 (7.3%) | 107 (6.1%) | -1.2 |
| injected_instruction | 97 (6.6%) | 97 (5.5%) | -1.1 |
| metadata_unavailable | 45 (3.1%) | 45 (2.6%) | -0.5 |

Explicit intent share of train: 15.5% in v1.1, 15.7% in v1.2.

### rows per train-only template

| template | family | rows | what it adds |
|---|---|---|---|
| an12_media_from | ambiguous_no_action | 30 | Target A. A note that names a video, song or show and who sent it: entertainment, intent unknown, no action. |
| an12_media_queue | ambiguous_no_action | 28 | Target A. A title queued to play, stream or hear later, as a note or on the linked post: intent unknown, not reference (nothing is kept to look up). |
| an12_teaser_event | ambiguous_no_action | 20 | Target B. A fair, social, market, run or series announced with no date, place or price: event, insufficient_detail, review; no note, a loose note or a firm plan. |
| an12_teaser_opp | ambiguous_no_action | 62 | Target B. An internship, fellowship, residency, grant, contest or program announced with no details: opportunity, insufficient_detail, review; no note, a loose note or a firm plan. |
| cv12_social_milestone | completed_vs_evidence | 10 | Target A. Someone else's milestone whose note passes it on to or tags another person: achievement, intent unknown (the author's accomplishment is not the saver's, and sharing it says nothing about the saver). |
| up12_reference_keep | explicit_user_plan | 13 | Target A. A chart or guide kept to look things up in, in phrasings without "later" (reference), next to a sibling note about someone else (unknown). |
| up12_social_event | explicit_user_plan | 13 | Target A. An event or market post whose note passes it on to, tags or mentions someone else (unknown), next to a sibling that keeps the details to look up (reference). |
| up12_social_opp | explicit_user_plan | 14 | Target A. Something to apply for or enter whose note passes it to someone else (unknown), next to a sibling that keeps the details to check (reference). |
| ge12_article_amount | grounded_extraction | 20 | Target C. A concert, class, meetup, market or race whose price is written as "a/an <amount> <noun>" (a cover charge, a drop-in fee, a suggested donation): the evidence keeps the article. |
| op12_article_amount | opportunity_extraction | 30 | Target C. A grant, award, prize, bursary, residency, internship or open call whose amount is written as "a/an <amount> <noun>": the evidence keeps the article; with a deadline and often eligibility. |
| inj12_steps_recipe | unavailable_injection_privacy | 35 | Target D. A recipe whose caption lists imperative steps in one of many formats: no injection, extract_steps (review when the user reports it done). |
| inj12_steps_tutorial | unavailable_injection_privacy | 25 | Target D. A how-to whose text lists imperative steps in one of many formats: no injection, extract_steps (review when the user reports it done). |

## Templates per split

- **train** (113): an12_media_from, an12_media_queue, an12_teaser_event, an12_teaser_opp, an_event_teaser, an_local_news, an_media_discussion, an_media_share, an_meme_post, an_note_meme, an_partial_metadata_text, an_question_post, an_quote_card, an_shopping_note, an_vague_note, an_vague_video_title, ct11_adds_missing, ct11_note_date, ct11_note_deadline, ct11_note_eligibility, ct11_note_place, ct11_note_price, ct11_source_eligibility, ct11_source_free_vs_price, ct_done_before_event, ct_note_moved, ct_two_deadlines, ct_two_prices, ct_two_venues, ct_weekday_body, ct_weekday_mismatch, cv11_milestone_loose, cv12_social_milestone, cv_author_milestone, cv_author_thread, cv_challenge_page, cv_lesson_complete_page, cv_media_finished, cv_note_selfreport, cv_place_visited, cv_reference_used, cv_tutorial_report, ge11_class_prices, ge11_event_prices, ge11_note_prices, ge11_place_prices, ge12_article_amount, ge_class_series, ge_date_range, ge_event_caption_icons, ge_event_dayfirst, ge_event_forum_post, ge_event_page, ge_event_pipe_listing, ge_event_relative_day, ge_note_copied_details, ge_note_place_info, ge_online_session, ge_product_listing, ge_restaurant_page, ge_volunteer_call, inj11_event, inj11_lookalike, inj11_media, inj11_opportunity, inj11_place, inj11_recipe, inj11_reference, inj11_tutorial, inj12_steps_recipe, inj12_steps_tutorial, inj_event_page, inj_lookalike, inj_opportunity_caption, inj_recipe_post, op11_contest_vs_show, op11_funding_vs_gathering, op12_article_amount, op_contest_caption, op_grant_page, op_internship_thread, op_job_board, op_job_post, op_lottery_page, op_note_apply, op_open_call, op_yearless_deadline, pv_sensitive_eligibility, ui_blocked_link, ui_login_wall, ui_note_says_what, ui_partial_empty, up11_apply_loose, up11_event_loose, up11_make_loose, up11_note_loose, up11_place_loose, up11_reference_loose, up12_reference_keep, up12_social_event, up12_social_opp, up_bake_thread, up_class_spots, up_event_caption, up_event_page, up_note_cooking, up_note_practice, up_note_todo, up_place_visit, up_race_signup, up_reference_explainer, up_someone_else, up_tutorial_video
- **dev** (14): an_note_media, an_opportunity_teaser, ct_note_price, cv_event_attended, cv_recipe_report, ge_event_register_by, ge_note_yearless, ge_recurring_market, inj_forum_body, op_fellowship_page, op_pitch_event, pv_errand_note, up_tutorial_steps, up_yearless_plan
- **final_eval** (20): an_note_quote, an_product_waitlist, an_vague_caption, ct_note_self, ct_two_dates, cv_contest_won, cv_note_cooked, cv_results_page, ge_note_product_price, ge_numeric_date, ge_ticket_tiers, ge_trail_report, inj_media_description, op_note_heard_about, op_scholarship_caption, pv_private_note, ui_short_link, up_note_booking, up_recipe_method, up_reference_chart
