# Independent real-web retrieval check, built with Firecrawl: protocol

Written 2026-12-12 13:20 MST, before any model was scored on this set; frozen with the data (see `FREEZE.json`).
Evaluation only: no training, no checkpoint change, no interpolation weight, threshold or other choice is made from
these results. The submitted model and its alpha were fixed before this check was designed. The result is published
whether the submitted model wins, ties or loses.

## Question

The submitted retriever (EmbeddingGemma-2 post-trained with Halo, weight-interpolated with its base at alpha 0.5) was
trained and tested on synthetic listings: rank the documents that satisfy every hard constraint in a query (amount,
date, weekday, spec value, level, yes/no feature) above near-duplicates that miss one. Does that gain carry over to
real web pages written by people, which the model never saw in post-training and whose structure we did not design?

## Corpus (collected with the Firecrawl API, v2)

Two public, openly licensed sources with naturally structured facts (English Wikipedia, CC BY-SA 4.0; rights in
`DATA_RIGHTS.md`):

1. **phones**: articles linked from the first column of the tables in "List of Android smartphones" whose release-date
   cell is in 2016-2023. Near-domain: the training data had synthetic phone listings (fictional brands); these are
   real pages.
2. **ski**: the first link of each list item under the sections of 20 US states (Colorado, Utah, Vermont, California,
   Montana, Idaho, New Hampshire, Michigan, Washington, Wyoming, New York, Maine, Oregon, Wisconsin, Minnesota,
   Pennsylvania, New Mexico, Alaska, Massachusetts, Nevada) in "List of ski areas and resorts in the United States".
   Out of domain: no ski or travel listings in training.

Discovery: Firecrawl `/v2/scrape` of the two list articles (markdown); members are parsed from Firecrawl's markdown
(table rows / list items, red links and fragment-only links dropped). (Category pages were tried first but Firecrawl
returns their page content without MediaWiki's generated member list; see `FAILURES.md`.) Titles starting with
"List of"/"Comparison of"/"Timeline of"/"History of" or containing ":" or "(disambiguation)" are dropped. Per source the
discovered URLs are sorted, shuffled with seed 20261212 and the first 300 are scraped (`/v2/scrape`, markdown +
rawHtml, onlyMainContent, default cache age). Firecrawl returns Wikipedia articles as the Parsoid page HTML (with the
revision id), which is what `build.py` parses. One worker, >= 6.5 s between requests (the Firecrawl plan allows about 10 scrapes a minute; HTTP 429 is
answered by waiting the advertised retry-after), retries on 5xx/timeouts. Settings: `config/collect_config.json`; code: `scripts/collect.py`; every request is logged (no key)
in `logs/requests.jsonl`; credit balance before/after in `logs/credits.jsonl`.

**Document text** (`scripts/build.py`, deterministic, fixed before scoring): the page title, then one
"Label: value" line per row of the page's first infobox (header, image and caption rows, Website/Coordinates/Logo/
Slogan/Codename rows, and, for phones only, verbose rows such as network bands, regional availability, chip/CPU/GPU,
dimensions, cameras and connectivity are skipped; each value cut to 160 characters), then the lead paragraphs, with
citation markers removed; the whole text cut at a word boundary to 1,600 characters and further (5% steps) until the
EmbeddingGemma-2 document prompt + text is at most 500 tokens, so **no system sees a truncated document** (the
bake-off's 512-token cap is therefore never reached). A page is kept only if it has an infobox with at least 3 rows,
an anchor value (phone brand from the infobox Brand row, else a known maker named in Developer/Manufacturer or the title; ski: the list
section's US state, which must also appear in the text) and at least 2 constraint
fields; redirects to an already kept revision are dropped. Each document keeps its URL and revision id (permalink).

## Fields and labels (from code only)

Fields are extracted with regular expressions **from the document text itself** (so every label is visible to every
system): phones: brand, release year / month / weekday (all dates in "First released"; if some dates lack a day, years
only), RAM GB, battery mAh, screen
inches, weight g (every value written in the row, so a page describing several variants keeps all of them), microSD
slot yes/no, IP rating (IP67/68 yes / explicit none), launch price USD; ski areas: state, top/base elevation and
vertical drop (ft, metres converted), lifts (an "N total" figure, else the top-level items summed without
double-counting breakdowns), runs, skiable acres, beginner / intermediate / advanced-or-expert terrain % (summed when
advanced and expert are listed separately), night
skiing yes/no, snowmaking yes/no, opening year. A random 10% of documents is checked by hand against the text before
freezing (result in `RESULTS.md`/`FAILURES.md`); extraction rules are not changed after any model is scored.

**Queries** (`scripts/gen_queries.py`, seed 20261212, 40 per source): draw a target document (without replacement),
the anchor (brand / state) and 1, 2 or 3 constraints (probabilities 0.45 / 0.45 / 0.10, at most one per attribute
family) whose thresholds come from the target's own values (e.g. battery >= target rounded down to 500 mAh; weight <
target rounded up to the next 10 g; released in / before / after a year; came out on a weekday; at least N lifts; at
least T% advanced terrain; offers night skiing; opened before a decade). Fixed English templates, no paraphrasing
model ("Samsung phone released in 2020 and with a battery of at least 4,500 mAh", "ski area in Vermont with at least 5
lifts and without night skiing").

**Labels over the whole corpus**, three-valued per constraint (satisfied / violated / undecidable; undecidable = the
field is missing, or the page lists variants that disagree): relevant = every constraint satisfied (anchor included);
near miss = exactly one constraint violated and the rest satisfied; documents with no violated but some undecidable
constraint are **removed from that query's ranking before scoring** (condensed-list evaluation); everything else is
non-relevant. A query is kept if it has 1-15 relevant documents and at least one near miss. Designated hard negatives:
up to 3 near misses per query (seeded), near misses on a non-anchor constraint first. Query types: `spec` (spec
value), `amount` (price), `temporal` (year/month/opening year), `weekday`, `level` (terrain level %), `feature`
(yes/no), `multi` (2-3 constraints). Corrected values ("moved to Sunday") do not occur naturally in these sources and
are not tested.

## Overlap check

`scripts/overlap.py`: exact duplicates (normalised) and word 8-gram containment (queries also 5-gram) of every new
document and query against every text in the retrieval train/dev/test splits (corpus, queries, training pairs and
triplets). Counts are reported; nothing is dropped on this basis unless an exact duplicate is found (none expected:
the training data is synthetic with fictional brands). Pre-training exposure of the base model to Wikipedia is
possible for all three EmbeddingGemma-2 variants alike and cannot be ruled out.

## Systems (all frozen; same code, prompts and settings as the retrieval bake-off's public-set runs)

| key | system | exact identity |
|---|---|---|
| bm25 | BM25Okapi (rank_bm25 0.2.2), eval.py tokenisation, full document text | code |
| eg2 | google/embeddinggemma-2 (original) | revision f9972ac22e696a105c482202646979e33e4b5a1e |
| eg2-ft | plain Halo LoRA fine-tune, epoch 1 ("0.825 in-domain") | `research/retrieval-halo/export/embeddinggemma2-rbx-lora`, weights sha256 8e639288... |
| eg2-wise | submitted WiSE interpolation, alpha 0.5 | `research/retrieval-halo/export/embeddinggemma2-rbx-wise-a0.5`, weights sha256 77996611... |

Dense models: the bake-off's own loader/encoder (`BK/retrieval/scripts/embed_eval.py` load()/enc(), registry
`common.py`): sentence-transformers, fp32 on MPS, text tower only, query prompt `task: search result | query: `,
document prompt `title: none | text: `, max_seq_length 512, L2-normalised, exhaustive cosine, ties by corpus order.
Each model runs as one job through `bakeoff/heavy.sh`.

## Metrics and statistics (fixed now; `scripts/score.py`)

- **Primary: nDCG@10** (binary relevance) over all queries.
- Secondary: R@10, MRR@10; **target rejection** (target scored above all designated hard negatives); hard-negative
  rejection (best relevant above all designated hard negatives); pairwise accuracy (relevant vs designated hard
  negatives); target above every near miss.
- 95% CIs: percentile bootstrap over queries, 2,000 resamples, numpy `default_rng(0)`. Differences are **paired**
  (each system minus the interpolated model, same resampled queries).
- Breakdowns: by query type and by source (small n per cell; descriptive).
- Reading rule, fixed in advance: the interpolated model **wins** against a system if the 95% CI of (interpolated -
  system) nDCG@10 is entirely above 0, **loses** if entirely below 0, otherwise **tie (no significant difference)**;
  a difference under 0.01 nDCG@10 is not practically meaningful. Main comparison: interpolated vs original
  EmbeddingGemma-2 (does the post-training gain transfer to real pages?). Also reported: vs BM25 and vs the plain
  fine-tune.

## Freeze

`scripts/freeze.py` records sha256 + UTC time of this protocol, the collection script and config, the raw Firecrawl
snapshot (manifest of every response file), the build/query/metric/embedding scripts, extracted fields, corpus,
queries, qrels and the overlap report in `FREEZE.json`, and makes them read-only. It refuses to run if any model output
exists. Only then are the models scored.

## Frozen set (filled in before freezing, before any model was scored)

- Collected (Firecrawl, 13:28-14:38 MST): 300 + 300 article pages, all scraped successfully; kept 541 documents
  (276 phones, 265 ski areas); rejected and why: `data/build_report.json` (no infobox 28, too few fields / wrong
  infobox 26, duplicate redirect 5). Documents are 326-1,599 characters and at most 500 EmbeddingGemma-2 tokens
  including the document prompt (so the 512 cap never truncates).
- Queries: 80 (40 phones, 40 ski); types: multi 42, spec 24, temporal 9, feature 3, weekday 1, level 1; constraints
  of each kind over all queries: spec 85, temporal 21, feature 11, weekday 6, level 6. Mean 4.45 relevant documents,
  62.3 near misses (one-constraint-off) and 2.6 undecidable (removed) documents per query; 79 queries have 3
  designated hard negatives, 1 has 1. Generator log: `data/gen_report.json`.
- Overlap with the retrieval train/dev/test data: 0 exact duplicates; 1 of 541 documents shares any 8-gram (max
  containment 0.012, a generic "4 GB of RAM and 128 GB of storage" phrase); 1 of 80 queries shares an 8-gram ("phone
  with at least 6 GB of RAM", containment 0.5) and 12 share a 5-gram (template phrases such as "with at least 6 GB of").
  No content overlap; the phrasing overlap is the expected one between template constraint phrases.
- Field hand check: see `FAILURES.md` ("Hand check of extracted fields"): random 10% (55 documents), then two fresh 5%
  samples; extraction rules were fixed twice from the first two checks, before freezing; the final fresh check (28
  documents) found 0 wrong values and 2 omissions. Per-document fields were never edited by hand.
- Breakdowns added before freezing: also by constraint kind present in the query (`has=<kind>`), because most queries
  combine kinds.
