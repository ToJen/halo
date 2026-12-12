# Failures, deviations and excluded cases

Every failure, exclusion and deviation of this check is listed here (nothing dropped silently).

## Design phase (before collection)

- 13:05-13:25 MST: the Firecrawl key was not yet available; design, rights, protocol and all scripts were written
  first, as instructed.
- Parser development used 3 Wikipedia pages fetched directly with curl into a scratch folder (Samsung Galaxy S20,
  Vail Ski Resort, Mad River Glen) and a fake corpus made by perturbing their numbers, to test the code path end to end
  (including one embedding smoke test of the original EmbeddingGemma-2 on that fake corpus). None of this is part of
  the evaluation set; every corpus document was collected through Firecrawl.
- Design change found while testing, before collection: phone pages with their full infobox
  reached ~700 EmbeddingGemma-2 tokens at 1,600 characters, above the bake-off's 512-token cap. Fixed (before any
  collection or scoring) by also capping documents at 500 tokens including the document prompt, so that no system sees
  a truncated document, and by dropping verbose phone infobox rows (network bands, regional availability, chips,
  dimensions, cameras).
- Bootstrap: 2,000 resamples (as specified for this check) instead of the bake-off's 10,000.
- 13:27 MST: time box changed by the coordinator: the competition cutoff is Dec 13, 11:59 PM PT, so this check keeps
  waiting for the key (checking every ~10 minutes) until 18:00 MST instead of stopping at 15:00; the 3-hour box starts
  when collection begins, and everything must finish by 21:00 MST today. This also moves the model runs past the
  bake-off's general 16:00 MST "no new model runs" line (RULES.md rule 9) for this check only, on the coordinator's
  instruction; all other rules (heavy.sh one item per call, $0, -I, read-only competition entries) are unchanged.

## Collection phase (key arrived 13:27 MST; collection started 13:28 MST, so the 3-hour box ends 16:28 MST)

- Discovery through category pages failed: the 28 category scrapes (28 credits) succeeded, but Firecrawl returns
  Wikipedia pages as their Parsoid content HTML, which does not contain MediaWiki's generated "Pages in category" list
  (0 members found). Switched, before any article was collected, to the two list articles "List of Android smartphones"
  (table rows released 2016-2023) and "List of ski areas and resorts in the United States" (list items under 20 state
  sections), parsed from Firecrawl's markdown. The phones source therefore covers Android phones only (no iPhones).
  The 28 category responses are kept in `raw/categories/` and counted in the credit total.
- Discovery probes (design phase, 6 credits): links of the two list articles, a Samsung navbox template and a Samsung
  list article; kept in `raw/probe/`.
- Parser fixes before any labels were generated: markdown links whose URL contains parentheses (e.g.
  `Aspen_Mountain_(ski_area)`) were cut at the first ")" (fixed); headings of state sections are level 2 or 3 (fixed);
  the Parsoid HTML has no `#mw-content-text` / `wgRevisionId` (main content and revision id now read from the Parsoid
  body and `html@about`); the brand anchor is the infobox Brand row (pilot: "Black Shark" was not in the maker list);
  release rows mixing full dates and month-only dates now give years only.
- Firecrawl rate limit: the first article run (2 workers, 1 s gaps) hit HTTP 429 "Rate limit exceeded" (the plan allows
  about 10-20 scrapes a minute); 37 requests got 429 and 6 pages ended as failed responses. The run was stopped at 13:35,
  the 6 failed response files were deleted (not data), and collection resumed with 1 worker, >= 6.5 s between
  requests, and a wait-and-retry on 429. Failed scrapes are now logged in `logs/failed_scrapes.jsonl` instead of being
  stored as responses. 429 responses are logged in `logs/requests.jsonl`.

## Hand check of extracted fields (before freezing)

- First check: random 10% of documents (55 of 541, seed 7, `scripts/handcheck_sample.py`, printout
  `logs/handcheck_sample.txt`), every extracted field compared by hand with the document text (~450 values).
  Wrong values in 4 documents: LG G8 ThinQ brand "G series" (should be LG); 49 Degrees North lifts 12 (text: "6
  chairs: 2 quad, 4 double" = 6); Bristol Mountain lifts 5 ("5 chairlifts ..., one surface lift" = 6); Oppo Reno
  microSD "no" (one of its variants has a slot). One disputable value: Cooper Spur lifts 4 (counts 2 tubing tows).
  Missing values in 3 documents (battery written "mAH"). Rules fixed (brand: a known maker first; units
  case-insensitive; breakdown after ":" not double-counted; number words; mixed microSD rows unknown).
- Second check on a fresh, disjoint 5% (28 documents, seed 8, `logs/handcheck_sample2.txt`) after those fixes: wrong
  values in 3 documents: Alta lifts 14 (true 12: "7 chairlifts; 1 high speed six pack; 3 high speed quads; ..." lists
  the chairs twice), Alpine Valley lifts 9 (true 12: multi-word lift names were missed), Huawei Mate 20 IP rating
  taken from its IP53 variant while the Pro is IP68. Rules fixed again: lift names of up to 3 words; a lift row that
  lists chairlifts both generically and by type is left unknown; IP ratings that disagree across variants are left
  unknown ("IP65/IP68" of one phone counts as IP68).
- Third check, measurement only (no rule change allowed after it): a fresh, disjoint 5% (28 documents, seed 9,
  `logs/handcheck_sample3.txt`) with the final rules: **0 wrong values** (~230 values); 2 omissions (Heavenly's
  "20% Easier" not read as beginner terrain; Palisades Tahoe "Lift system: 30" without a unit left unknown).
- Summary: field errors were found in about 7% of documents in the first check (4 wrong + 3 missing of 55) and 11% in
  the second (3 wrong of 28), concentrated in ski lift counts and multi-variant phone pages; the final rules turn those
  ambiguous cases into "unknown" (removed from the affected query's ranking) instead of guessing, and the final check
  found no wrong value in 28 fresh documents (95% upper bound on the share of documents with a wrong value: ~10%, rule
  of three). Labels never depend on a model, so any residual noise affects every system alike.

## Scoring phase

- Frozen 21:41:36 UTC (14:41 MST); the three embedding jobs ran one at a time through `bakeoff/heavy.sh` (14:42-14:45,
  ~50 s each, no OOM, no NaN, no document over the 512-token cap); BM25 and metrics are light. No run failed and no
  query or document was excluded after freezing. Every system saw exactly the same 541 documents and 80 queries.
- 4 of the 28 stored category-page responses are HTTP 429 failure records (category discovery was abandoned anyway).
- Public-safety note for sharing: `data/`, `runs/scores.json`, `runs/per_query/` and the Markdown reports contain no
  owner names, but `scripts/build.py`, `scripts/embed.py`, `scripts/overlap.py` and `runs/emb/*.meta.json` contain
  absolute local paths. Replace them with relative paths in the shared copy (a mechanical edit; the frozen hashes
  refer to the local files). `raw/` (full page HTML, 218 MB) stays local; its manifest is enough to verify a re-collection.
