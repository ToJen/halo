# Independent real-web retrieval check (built with Firecrawl): results

Scored 2026-12-12 14:42-14:45 MST, after the set was frozen at 21:41:36 UTC (14:41 MST; `FREEZE.json`). Evaluation
only: no model, checkpoint, interpolation weight or threshold was chosen or changed with these results, and they are
published as they came out.

## Headline

**On real web pages the submitted model ties its base model, beats BM25 clearly, and beats the plain fine-tune.**
On 80 constraint queries over 541 English Wikipedia pages (Android phone and US ski-area spec pages, collected with
Firecrawl, labels computed by code), the submitted interpolated model (alpha = 0.5) reaches nDCG@10 **0.648**
[95% CI 0.585, 0.708]. The original EmbeddingGemma-2 reaches 0.633 [0.570, 0.695]: the paired difference
(interpolated minus original) is **+0.014 [-0.017, +0.044]**, not significant, so by the reading rule fixed in advance
this is a **tie**. The interpolated model is better than per-query on 31 queries, worse on 32, equal on 17. It beats
BM25 (0.458; +0.190 [+0.124, +0.256]) and the plain, un-interpolated fine-tune (0.593; +0.054 [+0.021, +0.089]).

In plain words: the large gain the post-training gave on our synthetic listings (+0.119 nDCG@10 on the frozen
in-domain test) does **not** show up at a size we can detect on real pages written by people; the interpolation
does keep the model at least as good as its base there, while the plain fine-tune is measurably worse than both.

## Leaderboard (all 80 queries)

n = 80 queries over 541 documents; 95% CIs: percentile bootstrap over queries (2,000 resamples, seed 0); differences
are paired, **each system minus the interpolated model**. Raw counts: target rejection 50/80 (interpolated), 45/80
(original), 50/80 (plain fine-tune), 41/80 (BM25).

| system | nDCG@10 [95% CI] | R@10 [95% CI] | MRR@10 [95% CI] | target rejection [95% CI] | HN rejection | pair acc. | target above all near misses | Δ nDCG@10 vs interpolated [95% CI] | Δ R@10 | Δ MRR@10 | Δ target rejection | per-query better/equal/worse than interpolated |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **interpolated a = 0.5 (submitted)** | **0.648** [0.585, 0.708] | 0.807 [0.744, 0.865] | 0.675 [0.593, 0.755] | 0.625 [0.525, 0.725] | 0.762 | 0.734 | 0.400 | - | - | - | - | - |
| EmbeddingGemma-2 original | 0.633 [0.570, 0.695] | 0.774 [0.702, 0.840] | 0.652 [0.573, 0.729] | 0.562 [0.450, 0.662] | 0.738 | 0.721 | 0.350 | -0.014 [-0.044, +0.017] | -0.033 [-0.080, +0.005] | -0.023 [-0.076, +0.028] | -0.062 [-0.150, +0.013] | 32 / 17 / 31 |
| plain fine-tune (epoch 1) | 0.593 [0.531, 0.653] | 0.743 [0.681, 0.807] | 0.655 [0.572, 0.740] | 0.625 [0.525, 0.725] | 0.750 | 0.724 | 0.388 | **-0.054 [-0.089, -0.021]** | -0.064 [-0.110, -0.017] | -0.020 [-0.071, +0.031] | +0.000 [-0.087, +0.087] | 15 / 14 / 51 |
| BM25 (rank_bm25) | 0.458 [0.390, 0.526] | 0.559 [0.476, 0.642] | 0.538 [0.450, 0.628] | 0.512 [0.400, 0.613] | 0.738 | 0.661 | 0.362 | **-0.190 [-0.256, -0.124]** | -0.248 [-0.325, -0.174] | -0.137 [-0.232, -0.043] | -0.113 [-0.237, +0.013] | 19 / 6 / 55 |

Target rejection = the query's target document scores above all its designated hard negatives (up to 3 pages that
miss exactly one constraint); HN rejection = the best relevant page does; pair acc. = share of (relevant, hard
negative) pairs ordered correctly; "target above all near misses" uses every one-constraint-off page of the query
(62 on average), so it is much stricter.

Verdicts by the pre-registered rule (CI of interpolated minus system entirely above 0 = win, below = loss, else tie):
vs original **tie**; vs plain fine-tune **win**; vs BM25 **win**. On target-vs-near-miss rejection the interpolated
model is +0.062 over the original (50 vs 45 of 80), but the CI [-0.013, +0.150] includes 0.

## Breakdowns (descriptive; small n per cell, many cells)

nDCG@10; Δ = system minus interpolated, paired 95% CI.

| group | n | interpolated | original | plain fine-tune | BM25 | Δ original | Δ plain fine-tune | Δ BM25 |
|---|---|---|---|---|---|---|---|---|
| source = phones (near-domain: training had synthetic phone listings) | 40 | 0.654 | 0.669 | 0.581 | 0.554 | +0.014 [-0.032, +0.060] | -0.073 [-0.120, -0.026] | -0.100 [-0.190, -0.004] |
| source = ski areas (out of domain) | 40 | 0.641 | 0.598 | 0.605 | 0.361 | -0.043 [-0.087, -0.002] | -0.036 [-0.085, +0.014] | -0.280 [-0.377, -0.186] |
| type multi (2-3 constraints) | 42 | 0.577 | 0.568 | 0.533 | 0.367 | -0.009 [-0.052, +0.039] | -0.044 [-0.094, +0.003] | -0.210 [-0.310, -0.105] |
| type spec (one spec value) | 24 | 0.767 | 0.730 | 0.672 | 0.527 | -0.037 [-0.102, +0.023] | -0.094 [-0.152, -0.042] | -0.239 [-0.344, -0.136] |
| type temporal (year / month / opening) | 9 | 0.702 | 0.712 | 0.696 | 0.731 | +0.010 [-0.009, +0.029] | -0.006 [-0.097, +0.102] | +0.029 [-0.192, +0.256] |
| type feature (yes/no) | 3 | 0.437 | 0.418 | 0.411 | 0.314 | -0.019 | -0.026 | -0.123 |
| type weekday / level | 1 / 1 | 0.945 / 0.612 | 0.985 / 0.637 | 0.898 / 0.532 | 0.678 / 0.333 | - | - | - |
| has a spec constraint | 64 | 0.641 | 0.617 | 0.588 | 0.416 | -0.024 [-0.063, +0.014] | -0.053 [-0.089, -0.016] | -0.225 [-0.305, -0.149] |
| has a temporal constraint | 21 | 0.735 | 0.760 | 0.653 | 0.682 | +0.025 [-0.039, +0.100] | -0.082 [-0.166, -0.003] | -0.052 [-0.192, +0.091] |
| has a yes/no feature | 11 | 0.590 | 0.638 | 0.541 | 0.356 | +0.048 [-0.006, +0.115] | -0.049 [-0.117, +0.009] | -0.234 [-0.382, -0.095] |
| has a weekday | 6 | 0.488 | 0.540 | 0.378 | 0.415 | +0.051 [-0.040, +0.130] | -0.110 [-0.249, -0.015] | -0.073 [-0.333, +0.187] |
| has a terrain level | 6 | 0.500 | 0.442 | 0.479 | 0.499 | -0.058 [-0.166, +0.035] | -0.021 [-0.076, +0.050] | -0.001 [-0.249, +0.247] |

Read with care: about 20 subgroup comparisons, so one or two "significant" cells are expected by chance. The one cell
where the interpolated model is ahead of the original with a CI excluding 0 is the out-of-domain ski set (+0.043
[+0.002, +0.087]); on phones the original is slightly ahead (n.s.). Numeric spec constraints lean towards the
interpolated model, dates/weekdays/yes-no features lean towards the original; none of these differences is
significant on its own. Full tables: `runs/tables.md`; every number with CI: `runs/scores.json`; per-query scores:
`runs/per_query/*.jsonl`.

## How it relates to the other evidence

Consistent with the retrieval bake-off (`../bakeoff/retrieval/RESULTS.md`): the interpolated model is clearly better
than its base on the synthetic constraint task it was trained for (+0.119 nDCG@10), ties its base on SciFact, is
0.011-0.013 behind it on NFCorpus/ArguAna, and here ties it on real constraint queries (+0.014, n.s.). The plain
fine-tune, which is best in domain (0.825), is the worst dense model here (-0.054 [-0.089, -0.021] vs interpolated;
0.040 below the original as a point estimate), the same pattern as its public-set losses. So this check supports the decision to submit the interpolated
rather than the plain fine-tune, and it does not support a claim that the in-domain gain transfers to real pages.

## The set (frozen before scoring; `PROTOCOL.md`, `FREEZE.json`)

- 541 documents: 276 Android phone pages (released 2016-2023) and 265 US ski-area pages (20 states) from English
  Wikipedia, each pinned to a revision id; text = title + infobox rows as "Label: value" lines + lead, at most 1,600
  characters and 500 EmbeddingGemma-2 tokens (no system truncates any document; median 317 tokens).
- 80 queries (40 per source) from fixed templates and a seeded generator, e.g. "Samsung smartphone that first came out
  on a Friday and with a battery of at least 3,500 mAh", "ski hill in Vermont with a vertical drop of at least 1,250
  feet, with a summit above 3,000 feet and with more than 100 acres of skiable terrain".
- Labels by code over the whole corpus: 1-13 relevant pages per query (mean 4.45); 62 one-constraint-off near misses
  per query on average; 207 query-document pairs (2.6 per query) whose relevance cannot be decided from the text are
  removed from that query's ranking before scoring.
- Overlap with our retrieval training/dev/test data: 0 exact duplicates; 1 of 541 documents and 1 of 80 queries share
  any word 8-gram (generic phrases "4 GB of RAM and 128 GB of storage", "phone with at least 6 GB of RAM").
- Field extraction hand-checked on a random 10% and two further fresh 5% samples; the final check found 0 wrong values
  in 28 documents (details and the errors that were fixed before freezing: `FAILURES.md`).
- Systems exactly as in the bake-off's public-set runs: same model files/revisions, prompts, fp32 on MPS,
  sentence-transformers 6.3.0 / torch 2.15.0, 512-token cap (never reached), exhaustive cosine; BM25 = rank_bm25
  BM25Okapi with the bake-off tokenisation. Each embedding job ran once through `bakeoff/heavy.sh` (~50 s each);
  encoding is deterministic.

## Limitations

- **Small n**: 80 queries; per-system CIs are about +-0.06 and paired differences about +-0.03 nDCG@10, so a true
  difference of ~0.02-0.03 between the interpolated and original models could go undetected. Subgroups are smaller
  still and descriptive only.
- **Documents are spec sheets**, not listings: infobox rows plus a short lead. Constraint values are explicit and
  well-formatted, which favours general models and BM25-style matching more than the paraphrased listings in our
  training data. Template queries are not real user queries.
- **Coverage**: Android phones only (the discovery list has no iPhones); US ski areas only; no prices (Wikipedia rarely
  states them); no corrected values ("moved to Sunday"); only 1-11 queries for weekday, level and yes/no constraints.
- **Label noise**: rule-based extraction; the hand checks found and fixed errors in lift counts, brands and
  multi-variant pages; ambiguous cases are removed per query rather than guessed. Residual noise is possible and
  affects all systems alike.
- **Pre-training exposure**: Wikipedia is likely in the base model's pre-training data; this affects all three
  EmbeddingGemma-2 variants alike, not BM25.
- Wikipedia pages were fetched through Firecrawl with its default cache (pages up to 2 days old); the exact revisions
  used are recorded per document.
- Runs and timing on a shared Mac; quality numbers are unaffected.
