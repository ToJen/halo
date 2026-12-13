# Release candidate rc-v1.4.1: changes from rc-v1.4

Branch `release/rc-v1.4.1`, cut from tag `rc-v1.4` (commit 7129f227), for the owner to approve or reject. It applies
the 2026-12-08 audit of rc-v1.4. Documentation and wording only, plus two code changes: the generic mutation key
names in `rb/validate.py` (S1) and the demo server (S10). No adapter, training data, eval data, result file, score or
numeric manifest field changed. Nothing was pushed to the public fork, uploaded to Hugging Face or deployed to Modal.
Line numbers below are on this branch.

## Score identity check (S1)

`rb/validate.py` now names two mutation keys `rank` and `position` instead of two earlier key names.
Checks:

1. **Grep first.** No file under `realizationbench/results/` contains either old name, in any case or with `-`
   for `_`. The same holds for `data/` and `seeds/`. No stored prediction carries a `rank` or `position` key either:
   the only `"rank":` in `results/` is the LoRA rank in `results/probe-mlx/train_log.json`.
2. **Re-score everything.** `results/` holds 172 `summary.json` files written by `rb.eval`. Each was re-scored with
   `python -m rb.eval --runtime file`, once from the rc-v1.4 tree and once from this branch, with the same rows file
   (found by the sha256 the summary records) and the same predictions:
   - 146 runs: the recorded `<run>.predictions.jsonl`, whose sha256 matches the summary.
   - 24 runs: the `mlx` and `openai` runs (and runs whose recorded input is not in the tree). Their
     `{id, text, error, latency, tokens, finish_reason}` was rebuilt from the run's own `predictions.jsonl`.

   | Folder | Summaries | Re-scored | Old = new code | = stored strict / JSON / schema / validator | Rebuilt input | Not re-scorable |
   |---|---|---|---|---|---|---|
   | `results/api-baselines/` | 2 | 2 | 2 | 2 | 2 | 0 |
   | `results/base-qwen3-0.6b-seed0-seeds50*/` (3 folders) | 3 | 3 | 3 | 3 | 3 | 0 |
   | `results/baseline-spec-8b/` | 4 | 4 | 4 | 4 | 0 | 0 |
   | `results/final-eval/` | 9 | 9 | 9 | 9 | 9 | 0 |
   | `results/halo-full/`, `results/halo-v12/` | 6 | 6 | 6 | 6 | 6 | 0 |
   | `results/judge-eval-0.6b/` | 8 | 8 | 8 | 8 | 0 | 0 |
   | `results/probe-mlx/` | 6 | 4 | 4 | 4 | 4 | 2 |
   | `results/reproduce/`, `reproduce-0.6b/`, `reproduce-8b-v13/` | 24 | 24 | 24 | 24 | 0 | 0 |
   | `results/scale/` (10 runs × 11: dev checkpoints, base and tuned final) | 110 | 110 | 110 | 110 | 0 | 0 |
   | **Total** | **172** | **170** | **170** | **170** | 24 | 2 |

   - **Old = new code:** the whole `metrics` block of `summary.json` and every byte of the per-row
     `predictions.jsonl` (validator codes included) are identical between the two code versions.
   - **= stored:** `strict_pass_rate`, `json_parse_rate`, `schema_valid_rate` and `validator_pass_rate` (count, total
     and rate, raw and normalized views) equal the committed `summary.json`. `mutation_key_rows` is 0 in every run,
     with both code versions.
   - **The submitted run** (`results/scale/8b-v14/final/tuned-*`) re-scores to 75.0% greedy and 76.3 / 75.6 / 78.2%
     at seeds 0-2, with validator 98.1%, as committed.
   - **Not re-scorable:** `results/probe-mlx/sanity-{base,tuned}-train2` are 2-row sanity runs. Their rows file (an
     early `data/train.jsonl`, sha256 `dcaeaa3f...`) was never committed. Their predictions contain neither old key
     name, nor `rank` or `position`.
   - The `judge_summary.json` and `scale/*/summary.json` aggregates are built from these summaries, so they are
     unchanged too.

The test suite passes before and after: 250 passed.

## Audit items

| id | What changed (file:line on this branch) |
|---|---|
| S1 | `schema/README.md:45-49`: the preview-state paragraph now says how a link-preview step's states map onto the four `metadata_status` values (by what was read). `rb/validate.py:110`: `MUTATION_KEYS` has `rank` and `position` where two earlier key names were. The identity check is above. The other keys in the set were not changed. Owner step: re-upload `schema/README.md` to the HF dataset. |
| S2 | Eleven configurations (the 0.6B model and the ten sweep runs) are now named in: `release/WRITEUP.md:93`, `release/MODEL_CARD.md:52`, `results/scale/REPORT.md:85`, `competition/SUBMISSION.md:59`, `competition/submission.yaml:179` (notes), `demo/space/index.html:271` (rebuilt) and the new Limitations bullets. |
| S3 | final_eval is described as held out from training, scored for 11 configurations, with per-slot errors that guided the v1.3/v1.4 data: a validation set, not a clean test. Changed in `release/DATASET_CARD.md:50` (table) and `:72-75` (caveat), and `DATA_CARD.md:136-138`. |
| S4 | Two Limitations bullets: final_eval reuse and influence, and that final_eval comes from the same template generator, so no real-world input was evaluated. Added in `release/WRITEUP.md:98-102`, `release/MODEL_CARD.md:57-61`, `competition/submission.yaml:180` (`limitations`), `competition/SUBMISSION.md:59-63` and the `release/DATASET_CARD.md:72-75` caveat. |
| S5 | The baseline prompt is now described exactly. `prompts/system-optimized-v2.txt` gives the output keys, allowed values, evidence and normalization formats and one worked example. It does not give the label rules: when each action applies, which ambiguity flag wins, when a yearless date or a bare `$` is normalized, or where a quote starts and ends. The API baselines are now called single greedy runs. Changed in `release/WRITEUP.md:55,64-68`, `release/MODEL_CARD.md:45-49`, `release/X_POST.md:6-7`, `results/scale/REPORT.md:42-43,47-49`, `competition/SUBMISSION.md:25-26` and `competition/submission.yaml:179` (notes). |
| S6 | `release/MODEL_CARD.md:40`: the base row is now valid JSON 96.8% / schema-valid 0.0% / validator 0.0% (adapter 100% / 100% / 98.1%). `:42`: "nothing passes the schema". |
| S7 | Plan family 24/24, and all 22 explicit plans read as plans (greedy): `release/WRITEUP.md:85`, `results/scale/REPORT.md:68-69`. Eligibility greedy split is 6 right group with a different quote boundary, 6 none: `release/WRITEUP.md:103-106`, `release/MODEL_CARD.md:62-63`, `results/scale/REPORT.md:74-79` (which also gives 7 / 5 at seed 2), `competition/SUBMISSION.md:63-65`, `competition/submission.yaml:180`. Recounted from `results/scale/8b-v14/final/tuned-*/predictions.jsonl`: greedy 6/6, seed 0 6/6, seed 1 6/6, seed 2 7/5. Explicit plans: 22/22 greedy, 21/22 at seed 1. |
| S8 | `DATA_CARD.md:14-15` (two table rows) and `:29-37`: provenance of the 1,731 teacher-written rows (Qwen3-235B-A22B-2507, lineage fields, checks). `:150-152`: licence decided, CC-BY-4.0 data and Apache-2.0 code. `README.md:23,78,96-98`: the teacher is applied, and the licences are stated. Owner step: re-upload `DATA_CARD.md` to the HF dataset. |
| S9 | `release/DATASET_CARD.md:15-34`: `configs` now has three entries. `default` (default: true) holds train, dev, final_eval and seed, which share one column set (50 fields). `train_paraphrased` and `train_entity_rewrites` are configs of their own (split `train`), since they carry `lineage` (61 and 62 fields). `:53-55` explains this and shows a `load_dataset` call. The YAML parses, every listed file exists, and every config's files share one column set. `load_dataset` was **not** run: `datasets` (and pyarrow) are not installed here. Check the viewer right after the dataset is made public. Owner step: re-upload `DATASET_CARD.md` as the dataset README. |
| S10 | `demo/modal_serve.py` is rewritten (not deployed). `web` (`:147-208`) is a CPU-only endpoint with one container. It keeps the old endpoint's label (`realizationbench-demo-demo-web`), so the page's URL stays the same, and the `/health` and `/predict` request and response shapes are unchanged. It answers `/health`, CORS preflight, bad input and every 429 itself, and calls `Demo.predict` (`:136-144`, one L40S) only for allowed requests. The limits are kept in the `modal.Dict` `realizationbench-demo-limits`, so restarts and redeploys do not reset them: 12 requests per address per 10 minutes, 600 model requests per UTC day, and 2 GPU-hours per UTC day. The address is `request.client.host` (the connecting address Modal reports), never `X-Forwarded-For`, and only a salted hash of it is stored. For the GPU budget, each GPU container books its whole life (idle window included) when it stops (`:98-104`); a running container counts as it goes, and one that died without booking is capped and booked. The app definition loads under modal 1.7.0. An offline run with stub `modal`/`fastapi` modules checked each case: health, bad input and every refusal make no GPU call; `X-Forwarded-For` is ignored; no raw address is stored; the limits survive a new web container; the daily request cap and GPU budget refuse; a dead session does not block forever. Owner step: `modal deploy` after approval, then check that the endpoint URL equals `API` in `demo/space/index.html:324`. |
| S11 | `competition/submission.yaml:128` (`partner.used`): "a ten-run sweep (Qwen3 1.7B to 14B, v1.2 to v1.5 data)", next to the 0.6B runs already listed. This matches the writeup's Platforms used section. |
| S12 | Not in this RC's scope. Changed files against base_commit are now 942 files, 99.26 MB (decimal) / 94.66 MiB, about 0.7 MB under 100 MB. |
| N5 | `release/model/LICENSE`: the Apache-2.0 text, byte-identical to the repository's `APACHE-2.0.txt`, for the HF model repo. `release/MODEL_CARD.md:96-98`: the card points to it and credits the tokenizer files (Qwen, from Qwen/Qwen3-8B, Apache-2.0) and the chat template's origin (Halo 1.3.0's `jinja-templates/qwen3/qwen3-multiturn.jinja` plus a system turn). `release/README.md:6` lists the file. Owner step: upload `LICENSE` and the new card to the model repo. |
| N6 | "(Apache-2.0)" now follows the teacher in `release/WRITEUP.md:134`, `release/MODEL_CARD.md:76`, `release/DATASET_CARD.md:59`, `DATA_CARD.md:30` and `README.md:98`. |
| N7 | `release/README.md:16`: "no trajectories". |
| N15 | `release/X_POST.md:6-7`: 3.6% -> 76.7%, and 11.5% and 7.1% for the larger models (the old 11% and 7% rounded the competitors down). |
| N1-N4, N8-N14, N16 | No change (notes the audit marks acceptable, optional or owner's final steps). |

`release/README.md:5-8` now marks the HF copies of the model card, dataset card (with `schema/README.md` and
`DATA_CARD.md`) and writeup as the rc-v1.4 versions. `demo/space/index.html` was rebuilt with `demo/build_page.py`
(markdown 3.10); only its writeup block changed.

## Manifest

`competition/submission.yaml` changes only `partner.used`, `notes` and `limitations`. It still validates against
the competition template (`d1828363:competition/submission.yaml`) with the audit's checker:

- same keys and types, every `extra` value quoted;
- schema 1, track `ft-hf`, repeats 3;
- value 76.7 = mean of the three sampled points;
- no problems found.

SUBMISSION.md states no number that the manifest does not hold.

## Accepted (2026-12-08, owner delegated the decision)

The owner asked for "the most logical decision" on this RC; it was accepted, with the two items this file first left
open:

- `competition/submission.yaml` `description`: "3.2% when told the full format" is now "3.2% when given the output
  format and one example" (as in `notes`), and "(0.6B to 14B, three training sets)" is now "(0.6B to 14B, v1.2 to v1.5
  data)". The manifest still has the same keys and types.
- `release/model/LICENSE-HALO`: the repository's Halo License, byte-identical to `LICENSE`, for the HF model repo,
  because its chat template is derived from a Halo file (Halo License section 5). `release/MODEL_CARD.md` says so.

Still nothing here is public: the fork push, making the HF repos public, the X post and "final" wait for the owner.
