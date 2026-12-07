# Figure captions

Captions for the figures in `docs/PIECE_TWO_DRAFT.md`, numbered in order of appearance. Every number in a chart is recomputed from `derived/` by `specs/make_figures.py`, and `specs/verify_published.py` checks the same numbers against the text. Colors and fonts are CSS variables (`--ink`, `--ink-muted`, `--line`, `--accent`, `--font-mono`) with fallbacks, so the files take the host page's theme and also render on their own.

**Page-build checklist.** Check every figure in dark mode at page build, where the variables resolve against the site's tokens. The fallbacks are light-mode values and were the only colors checked here.

## Fig 1: `fig-1-layers.svg`

The engine's layers in the order a query passes through them, with the arm that removes each one. A1a and A1b restore a removed filter, and A2 replaces the whole stack with one model call. Removal costs are in Fig 3 and the arm table, not here. The diagram plots no data. It was drawn by hand and restyled to the house spec by `specs/restyle_layers.py`.

## Fig 2: `fig-2-convergence.svg`

Mean number of venues a query can return after a given number of identical baseline runs, from 1 to 10, over 40 queries and 611 venue-query pairs. Each point averages over every subset of that many of the ten runs, so the curve does not depend on run order. One run returns 8.47 venues per query, which is 55.5% of the 15.28 that ten runs reach, and the curve is still rising at ten. The emphasized mark is the single run. Source: `derived/a0_appearance_counts.csv`.

## Fig 3: `fig-3-arms.svg`

Share of the engine's 186 good answers made unreachable when one layer is removed or the strict filter is restored, per arm. Dots are point estimates, and whiskers are 95% intervals from 10,000 resamples of the 28 queries that contribute good answers, under seed 20261011. Only A1a, at 16.7% [8.0, 26.6], cleared the stability gate. A2 through A7 are ungated and directional, and A1b failed the gate and is not compared. A0 loses nothing by definition. The rows do not add, because each removes one layer with the others intact. A5, query interpretation, is the emphasized mark, at 69.4% [52.8, 84.5], ungated. A good answer is a venue that appeared in a list the engine's judge scored 4 or 5 in a majority of ten baseline runs, and that classification was checked against a 30-item human sample. Source: `derived/arm_reachability.csv`.

## Not built: what the strict filter cost

A figure of what the strict filter cost was considered and not built. The cost is one number with its interval, 16.7% [8.0, 26.6], beside a quality change of 3.93 to 3.97, and both sit in Fig 3 and the text. The one further thing the data show, that the 31 lost pairs fall in 11 of the 28 contributing queries and 7 of them in one query, is not a claim the piece makes, so a figure of it would add a finding during a finishing pass.
