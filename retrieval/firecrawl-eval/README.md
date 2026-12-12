# Independent real-web check (built with Firecrawl): shared copy

**Mac-only, evaluation only.** 80 constraint queries over 541 English Wikipedia pages (Android phones, US ski areas),
collected with the Firecrawl API, labels computed by code. The set was frozen at 2026-12-12 21:41:36 UTC, before any
model was scored, and the models were scored 14:42-14:45 MST on a MacBook (MPS, float32). The submitted model was
fixed before this check was designed, and no model, weight or threshold was chosen from its results.

- Results: `RESULTS.md`. Protocol (written before scoring): `PROTOCOL.md`. Every failure and deviation: `FAILURES.md`.
- Data rights: `DATA_RIGHTS.md`; licence and attribution of the data: `data/LICENSE.md` (CC BY-SA 4.0, with a
  per-document permalink to the Wikipedia revision in `data/sources.jsonl`). Firecrawl usage: `FIRECRAWL_USAGE.md`.

## What is here

| path | what |
|---|---|
| `data/` | corpus (541 documents), extracted fields, 80 queries, qrels, sources with permalinks, build/generation/overlap reports, `LICENSE.md` |
| `scripts/` | collection (`collect.py`, needs `FIRECRAWL_API_KEY`), `build.py`, `gen_queries.py`, `overlap.py`, `embed.py`, `score.py`, `freeze.py`, `handcheck_sample.py`, `usage.py` |
| `config/collect_config.json` | collection settings |
| `runs/scores.json`, `runs/tables.md`, `runs/per_query/` | every number with its CI, the tables, per-query scores |
| `runs/emb/*.meta.json` | encoder settings, versions and timings per model (the embedding matrices are not included) |
| `raw/SNAPSHOT_MANIFEST.sha256` | sha256 of every raw Firecrawl response (the responses themselves, 218 MB, stay local) |
| `FREEZE.json` | the original freeze record, unchanged |
| `COPY_MANIFEST.json` | sha256 of every file in this copy and how it relates to `FREEZE.json` |

## This copy and FREEZE.json

`FREEZE.json` lists the sha256 of the files as frozen. Every frozen file copied here matches it, except three scripts
whose absolute local paths were replaced for sharing (nothing else changed): `scripts/build.py` (tokenizer location,
now `EG2_TOKENIZER`, default the Hub id at the same revision), `scripts/embed.py` (the bake-off loader folder, now
`BAKEOFF_SCRIPTS`) and `scripts/overlap.py` (the retrieval data folder, now `RR_DATA`, default this repository's
`retrieval/data`). Also edited: the model path in `runs/emb/eg2-ft.meta.json` and `eg2-wise.meta.json`, and a local
file name in `FIRECRAWL_USAGE.md` and `FAILURES.md` (none of these four is in `FREEZE.json`). `COPY_MANIFEST.json`
gives the frozen and the copied sha256 of each file. Not copied: the raw responses and the other `raw/` files,
`logs/` (including the hand-check printouts) and the embedding matrices.

Checked on the copy: `score.py` on the original embeddings reproduces `runs/scores.json`, `runs/tables.md` and
`runs/per_query/` byte for byte, and `overlap.py` with its default (`retrieval/data` of this repository) reproduces
`data/overlap_report.json` byte for byte.

## Re-running

```bash
python -I retrieval/firecrawl-eval/scripts/overlap.py retrieval/firecrawl-eval        # standard library only
BAKEOFF_SCRIPTS=<folder> python -I retrieval/firecrawl-eval/scripts/embed.py retrieval/firecrawl-eval eg2-wise
python -I retrieval/firecrawl-eval/scripts/score.py retrieval/firecrawl-eval          # numpy + rank_bm25
```

`embed.py` reuses the retrieval bake-off's loader, which is not in this repository. Its settings, enough to produce
equivalent embeddings: sentence-transformers, float32, text tower only (`vision_config=None, audio_config=None`),
`max_seq_length` 512 (never reached: documents are at most 500 tokens), prompts `task: search result | query: ` and
`title: none | text: `, normalised embeddings, written as `runs/emb/<key>.npz` with arrays `D`, `Q`, `doc_ids`,
`query_ids`. `build.py` needs the raw Firecrawl responses; a re-collection may return newer revisions than the ones
recorded in `data/sources.jsonl`.
