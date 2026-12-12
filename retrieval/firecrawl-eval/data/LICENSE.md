# Licence and attribution of this dataset

Everything in this `data/` folder is released under **CC BY-SA 4.0** (https://creativecommons.org/licenses/by-sa/4.0/).
Attribution text, as written in `../DATA_RIGHTS.md` before the freeze:

> Document texts are excerpts of English Wikipedia articles (infobox rows reformatted as "Label: value" lines and the
> lead section, truncated), by Wikipedia contributors, licensed under CC BY-SA 4.0
> (https://creativecommons.org/licenses/by-sa/4.0/). Each document lists its article title, URL, revision id and a
> permalink to that revision in `data/sources.jsonl`; the full list of authors is in each article's history
> (`history` field). Changes: citation markers removed, verbose infobox rows dropped, text truncated. This derived
> dataset (documents, fields, queries and relevance labels) is released under CC BY-SA 4.0.

- Per-document attribution: `sources.jsonl` (fields `title`, `url`, `oldid`, `permalink`, `history`, `licence`,
  `attribution`), one line per document in `corpus.jsonl`.
- Source pages: English Wikipedia, collected through the Firecrawl API on 2026-12-12; Wikimedia Terms of Use:
  https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use.
- No images are included. The scripts in `../scripts/` are code, not part of this dataset.
