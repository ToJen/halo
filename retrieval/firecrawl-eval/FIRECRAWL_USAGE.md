# Firecrawl usage

Key: `halo-firecrawl-eval` (read from the local shell environment, exported only into the collection process; never
printed, logged or written). API: v2 (`https://api.firecrawl.dev/v2`). Every request is logged without the key in
`logs/requests.jsonl`; balances in `logs/credits.jsonl`; summary from `scripts/usage.py`.

## Credits

| when (UTC) | remaining credits (GET /v2/team/credit-usage) |
|---|---|
| 2026-12-12 20:27:55 (before any scrape) | 11,000 |
| 2026-12-12 21:38:00 (after collection) | 10,368 |
| 2026-12-12 21:46:48 (end of the check) | 10,368 |
| **used** | **632** (budget: <= 2,000) |

632 = exactly the number of successful scrapes: 1 credit per successful `/v2/scrape`, nothing for HTTP 429 or for
`credit-usage`. No crawl, map, extract or JSON-mode calls were made (no extra-credit features).

## Requests (674 in total incl. 3 free balance checks, 13:27-14:47 MST)

| endpoint | purpose | requests | successful (credits) |
|---|---|---|---|
| GET `/v2/team/credit-usage` | balance before, after collection and at the end | 3 | 3 (free) |
| POST `/v2/scrape`, formats rawHtml + links | 28 Wikipedia category pages (discovery attempt, abandoned: Firecrawl returns the page content without MediaWiki's member list) | 36 | 24 (12 hit HTTP 429) |
| POST `/v2/scrape`, formats links or rawHtml + markdown | discovery probes: 2 list articles, a navbox template, a Samsung list article | 6 | 6 |
| POST `/v2/scrape`, format markdown | the two list articles used for discovery ("List of Android smartphones", "List of ski areas and resorts in the United States") | 2 | 2 |
| POST `/v2/scrape`, formats markdown + rawHtml, onlyMainContent | 600 articles (300 phones, 300 ski areas) | 627 | 600 (27 hit HTTP 429, all retried successfully) |

HTTP 429 ("Rate limit exceeded", plan limit of roughly 10-20 scrapes a minute) hit 39 requests while collection ran
with 2 workers; after switching to 1 worker with >= 6.5 s between requests and waiting the advertised retry-after on
429, no further 429s occurred. Every one of the 600 selected articles was collected (0 permanent failures).

## What Firecrawl did in this check

- **Discovery**: scraped the two Wikipedia list articles to clean markdown; the candidate pages (389 Android phones
  released 2016-2023, 300 ski areas in 20 states) were parsed from Firecrawl's markdown tables and lists.
- **Collection**: fetched all 600 article pages (Firecrawl's default cache age, up to 2 days old).
  For Wikipedia it returned three HTML shapes (full rendered page; a Parsoid page wrapper; a lean Parsoid body), all
  carrying the revision id, so every document is pinned to an exact Wikipedia revision (`data/sources.jsonl`).
- **Not used**: Firecrawl's LLM `extract`/JSON mode. Fields were extracted deterministically from the text by our
  code (and hand-checked), so the labels do not depend on any model.

## Is the Firecrawl contribution meaningful?

Yes, as the collection layer: it turned two list pages and 600 article URLs into a clean, revision-pinned snapshot in
about an hour for 632 credits, with no scraper code of ours beyond an HTTP client, and its markdown made discovery a
few lines of parsing. It did not make the labels (deliberately) and it was not essential in principle: the same pages
are available from Wikimedia's own dumps/APIs. Its rate limit, not the site, set the pace (about 9 pages a minute).
