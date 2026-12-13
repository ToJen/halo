# realizationbench

A benchmark and dataset foundation for grounded structured inference: a small model reads one short, unstructured
input (a link's page metadata and text, or a typed note, with an optional accompanying note) and proposes grounded,
evidence-backed facts about it (what it is, deadlines, dates, places, costs, eligibility), each quoted verbatim from
the input. The gold labels follow three rules, and `rb/validate.py` checks any output against them: only the
accompanying note (`user_note`) can make the intent label an explicit plan or completion, never the source text;
instructions embedded in the source text are flagged, never followed; and the output is a proposal only, with no
field that changes the input.

Schema version: **v0.2** (`schema/`, documented in `schema/README.md`).

## Layout

| Path | What |
|---|---|
| `schema/` | Input and output JSON Schemas (2020-12) and their field-by-field documentation. |
| `rb/serialize.py` | Input normalization and truncation, canonical JSON, and the one prompt builder used for training and serving. |
| `rb/derive.py` | Deterministic derived facts (dates with an explicit or resolvable year, money with an unambiguous currency), kept separate from model inference. |
| `rb/validate.py` | Schema validation plus grounding, intent, injection, mutation, date, money, ambiguity, action and privacy checks, with structured error codes. |
| `seeds/reference_examples.jsonl` | 50 hand-authored synthetic reference examples. |
| `gen/` | Dataset factory templates: `pools.py` (fictional slot pools), `facts.py` (fact builders), `families/` (one module per scenario family). Generator v1.1 adds train-only templates (`families/v11_*.py`) and train-only phrase pools (`pools_v11.py`). |
| `rb/generate.py` | Deterministic, seeded, CPU-only dataset factory (no LLM): realization, validation, quarantine, dedup, group-disjoint splits, manifest and report. |
| `rb/dedup.py` | Canonical input hash and token 5-gram near-duplicate index. |
| `rb/export_sft.py` | Exports train and dev as Halo SFT JSONL (`messages` column) with the shared prompt builder. |
| `rb/teacher.py` | Teacher paraphrasing of train rows via OpenRouter (span-preserving, cached, budget-capped); wrote the v1.3 `data/train.paraphrased.jsonl`. `rb/teacher_entities.py` wrote the v1.4 `data/train.entity_rewrites.jsonl`. |
| `data/` | Generated splits, `manifest.json`, `REPORT.md`, and `sft/` exports. |
| `tests/` | pytest suite. |

## Run

```bash
uv run pytest
uv run python -m rb.validate seeds/reference_examples.jsonl   # validate any JSONL of {"input", "output"} rows
```

Needs Python 3.12 and [uv](https://docs.astral.sh/uv/). Runs on CPU; no network, no model.

## Generate the dataset

```bash
uv run python -m rb.generate --seed 20261207 && uv run python -m rb.export_sft
# same data files; REPORT.md token counts then use the Qwen3 tokenizer instead of chars/4:
uv run --with transformers python -m rb.generate --seed 20261207 && uv run python -m rb.export_sft
```

Writes `data/{train,dev,final_eval,seed}.jsonl`, `data/quarantine.jsonl`, `data/manifest.json` (generator and
schema versions, seed, row counts, sha256 per file, templates per split, pool shard sizes, exclusions, leakage
checks), `data/REPORT.md` (distributions and lengths per split) and `data/sft/{train,dev}.jsonl`. The same seed
always produces byte-identical files; `tests/test_generate.py` checks that the files in the repo match.

How it works:

- **Templates** (`gen/families/`) build scenario groups from fictional slot pools. Text is assembled from
  sentences that carry their own entity annotations, so every evidence span is an exact substring by
  construction. Labels follow `schema/README.md`: intent only from the note, the ambiguity precedence and the
  action rules are derived, and dates and money are normalized by `rb/derive.py`.
- **Paired counterfactuals**: siblings in a group differ only in the user's note (plan, share, hedge, done,
  someone else's plan, none) or one source sentence (deadline removed, injected sentence added, link
  unreadable, contradiction removed).
- **Checks**: every row must pass `rb.validate` with zero errors and zero warnings, the injection detector must
  agree with the label, every readable date or money expression must be labeled, and synthetic-hygiene checks
  must pass; failures go to `data/quarantine.jsonl` with an error code.
- **Splits**: whole templates are held out (about 80/8/12 percent of rows for train/dev/final_eval), and every
  named-entity and phrase pool is sharded so held-out templates only use held-out names, places, organizations,
  notes, captions and injected sentences. Exact and near duplicates (5-gram Jaccard >= 0.8) are rejected within
  and across splits; counterfactual siblings are exempt within their own group. The 50 seeds are frozen as their
  own `seed` split for wiring checks, not headline evaluation.
- **Train-only supplement (generator v1.1)**: 420 more train rows from 29 templates registered with
  `train_only=True`, aimed at the failure families of the local dev probe (`results/probe-mlx/REPORT.md`): hedged
  notes read as plans, note-vs-source contradictions, unflagged injected instructions, contests read as events, and
  money formats. They never take part in template assignment, pool sharding or the v1.0 quotas, and are drawn after
  every v1.0 row, so dev, final_eval, seed and the 1,040 v1.0 train rows are unchanged (`tests/test_v11.py` pins the
  hashes). Their phrasings come from `gen/pools_v11.py`; `phrase_leakage` in `rb/generate.py` checks on every run
  that none of them matches a held-out note, caption or injected sentence (result in `data/manifest.json`).
- Seven families: grounded_extraction, ambiguous_no_action, explicit_user_plan, opportunity_extraction,
  completed_vs_evidence, unavailable_injection_privacy, contradiction. The planned content_category family is
  not in this version; its quota is spread over the other seven (`FAMILY_QUOTAS` in `rb/generate.py`), and
  content-type variety comes from the fact builders those families use.

`rb/teacher.py` paraphrases train rows only (`--dry-run` prints the plan without network access). See its
docstring and `DATA_CARD.md`.

## Seeds

Each row is `{id, family, group_id, input, output, rationale}`. `family` is the scenario being tested, `group_id`
ties counterfactual variants together (split by `group_id` so variants never straddle train and eval), and
`rationale` explains the gold label for reviewers. The seeds are:

- the reference for labeling guidelines and for prompting a teacher model to write more data;
- fixtures for the validator (every seed passes with no warnings; tests break them on purpose);
- a small sanity eval, never the whole eval.

To turn a row into a chat-format training record: `rb.serialize.to_training_record(row)`. Use
`CHAT_TEMPLATE_KWARGS` (`enable_thinking=False`) with Qwen3-style chat templates: targets are plain JSON.

## Data and license

All examples are synthetic: the seeds are hand-authored, the generated splits are template-generated with no
language model, and the v1.3 and v1.4 training supplements (1,731 rows) are train rows reworded by a teacher model
(Qwen3-235B-A22B-2507, Apache-2.0). Data and code Apache-2.0. See `DATA_CARD.md`.
