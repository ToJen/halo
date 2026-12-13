---
license: apache-2.0
language:
- en
task_categories:
- text-generation
tags:
- synthetic
- structured-output
- information-extraction
- white-circle-halo-competition
pretty_name: RealizationBench
size_categories:
- 1K<n<10K
configs:
- config_name: default
  default: true
  data_files:
  - split: train
    path: data/train.jsonl
  - split: dev
    path: data/dev.jsonl
  - split: final_eval
    path: data/final_eval.jsonl
  - split: seed
    path: data/seed.jsonl
- config_name: train_paraphrased
  data_files:
  - split: train
    path: data/train.paraphrased.jsonl
- config_name: train_entity_rewrites
  data_files:
  - split: train
    path: data/train.entity_rewrites.jsonl
---

# RealizationBench

Synthetic dataset and benchmark for grounded structured inference, built for the **White Circle Halo Competition**
(track `ft-hf`): given one short, unstructured input (a link's page metadata and text, or a typed note, with an
optional accompanying note), produce one grounded JSON object (content type, topics, evidence-backed deadline /
event date / place / amount / eligibility, an intent label, a suggested action and an ambiguity flag). In the gold
outputs, every extracted value is quoted verbatim from the input, only the accompanying note can make the intent explicit, missing
or conflicting information leaves a slot null, and instructions embedded in the source text are flagged, never
obeyed.

| Config / split | Rows | Use |
|---|---|---|
| default / train | 1,760 | training (1,040 base rows + 420 v1.1 + 300 v1.2 train-only rows aimed at dev error families) |
| train_paraphrased / train | 1,241 | v1.3: the same train rows reworded by a teacher model, gold labels unchanged |
| train_entity_rewrites / train | 490 | v1.4: train rows reworded with the eligibility and place phrases rephrased; those entities' value and evidence follow the new text. train + train_paraphrased + this split trained the submitted model |
| default / dev | 104 | checkpoint choice and error analysis |
| default / final_eval | 156 | held out from training, but scored for 11 configurations, and its per-slot errors guided the v1.3/v1.4 data; treat it as a validation set, not a clean test |
| default / seed | 50 | hand-written reference examples |

The two teacher splits are their own configs because they carry an extra `lineage` column (teacher model, provider
settings, prompt hash, temperature, timestamp, source row; `mode` in the v1.4 rows), e.g.
`load_dataset("lifeoftomi/realizationbench", "train_paraphrased", split="train")`.

- **How it was made:** a deterministic, seeded, CPU-only generator (`rb/generate.py`, generator 1.2.0, seed
  20261207) writes every row of train, dev and final_eval; no language model wrote or labelled any of them. v1.3
  adds `train_paraphrased`: `rb/teacher.py` asked Qwen3-235B-A22B-2507 (Apache-2.0; through OpenRouter, zero data retention) to
  reword the text fields of train rows only. The gold output is kept, every entity evidence span must survive
  verbatim, rows whose label depends on exact wording (injections, contradictions, empty text) are skipped, and a
  paraphrase is rejected if it changes a null field, a plan or completion cue, adds a date or amount, or comes near any
  dev, final_eval or seed row. 1,241 of 1,528 eligible rows passed (USD 0.16). v1.4 adds `train_entity_rewrites`
  (`rb/teacher_entities.py`): the same teacher may also rephrase the eligibility and place phrases; dates and amounts
  stay verbatim, the value must sit inside its quote without cue words, place names are kept, and every v1.3 check
  applies to the new labels (490 rows after dropping 10 exact input duplicates of train rows; USD 0.11). Every row
  passes the schema and label validator.
- **Leakage controls:** splits are disjoint by template, phrase pool shard, entity values and counterfactual group;
  exact and 5-gram near-duplicate checks across splits; every train-only phrase is checked against every held-out
  phrase. The paraphrases have no exact or near duplicate in dev, final_eval or seed (highest 5-gram Jaccard 0.375,
  threshold 0.8). dev, final_eval and seed are hash-pinned and identical since v1.0.
- **Caveat:** dev guided the two train-only supplements (v1.1, v1.2), so dev scores are optimistic. final_eval was
  held out from training, but it was scored for 11 configurations, and its per-slot errors guided the v1.3/v1.4 data;
  treat it as a validation set, not a clean test. It also comes from the same template generator as train (held-out
  templates), so it measures fit to the generator's conventions; no real-world input is in it.
- **Content:** fictional people, organizations, venues and towns; no real personal data, no phone numbers, emails or
  handles. Platform names appear only as a source label.
- Format of each row, label rules and generator: see `DATA_CARD.md`, `schema/README.md` and the code at
  [github.com/ToJen/halo](https://github.com/ToJen/halo) (branch `work`, folder `realizationbench/`).

## License

Apache-2.0 for the data and the generator code.
