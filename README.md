# What each retrieval layer buys, and what strictness costs a discovery engine

An ablation study over the layered retrieval architecture of a local discovery engine, pre-registered before the arms ran.

---

## The question

A discovery engine had a filter requiring venues to carry an occasion label before they could be returned. It was removed in July 2026. **A discovery engine should probably be loose, because room for error is also room for the user to find something they were not looking for.** This study measures what that strictness cost, and what each other retrieval layer contributes.

## What was found

**The strict filter puts roughly 16.7% [8.0, 26.6] of the engine's good answers out of reach, and buys 0.04 points of judged quality for it**, from 3.93 to 3.97 on a 5-point scale, which is inside the run-to-run spread. The interval is 95%, from resampling the 28 queries that contribute good answers. The classification that figure rests on was checked against a 30-item blind human pass, and the evidence that it is unbiased is directional rather than a precision score: **the judge scored higher than the human on 5 items and lower on 6**, and on the 19 cases where two model graders disagreed, **the human sided with the judge 17 times and with the other grader twice.** The figure sits in the middle of that range and should not be quoted without it.

**That figure covers 28 of the 40 benchmark queries.** For the other 12, no venue was in a list scored good in a majority of runs, so they contribute to no percentage in the results table. **A recall-of-good-answers metric is blind to every query that has no good answers**, which is where architecture would matter most. That leaves 16.7% [8.0, 26.6] standing, on the classification the 30-item human pass checked, and bounds what it is about. The loss of those queries comes from composition: the metric and the answer-set rule were frozen separately, each defensible alone, and only together do they discard queries. **A freeze records each decision as it is made, and since an interaction between two decisions is never itself a decision, pre-registration has no moment at which to lock it**, which makes this a gap it structurally cannot close.

**The layer ordering is the opposite of where effort was going.** Removing query interpretation costs 69.4% of good answers. Removing the cluster layer, the most elaborate machinery in the system, costs 11.3%.

**"Ungated" describes the instrument these arms were measured with and says nothing about the arms themselves.** Six of the nine arms are labeled directional because the budget funded 5 runs for them and the stability gate needs 10. Measured at the narrower split those six were measured at, **the baseline itself fails the gate**, at 0.708 mean and 0.800 median against a 0.90 median bar, and the L3 arm clears it at 0.791 and 0.908. So what the six share is an instrument weak enough to fail the system it was calibrated on, rather than any demonstrated instability, and an earlier version of this study's reproducibility table ranked 0.791 beneath the baseline's 0.795 as though the two numbers were comparable. **That changes how every directional figure here should be read.**

**The motivating question turned out to be the wrong one**, because strictness was the least interesting thing measured and the study's larger result is about measurement rather than architecture.

## The finding that matters most

**A single run captures 55.5% of the venues this engine can return for a query.**

Across ten identical runs, same commit, same catalog, same queries, nothing changed, the reachable set per query grew from 8.47 venues to 15.28 and was still growing at the tenth. The engine sets no temperature and no seed at any model call site.

Roughly 30 recorded engine versions of this system were each benchmarked on **single runs**. So that recorded trajectory is a sample of a sample, and version-to-version movement inside the noise band was never signal. **That is a correction to the measurement history the project had been steering by, and it is larger than anything in the results table.**

**This number was published wrong twice, and the first time it was wrong in the study's own way.** It read 47.0% first, computed on answer sets keyed on venue name, so **the headline came from the very dataset this study's own findings say cannot be read as approximately right.** It read 56.0% second, computed by growing the union in directory order, so the curve depended on which run happened to be first. Both were caught by `specs/verify_published.py`, which recomputes every published figure from the published data and exits non-zero on disagreement. The second survived an independent audit and was caught the same evening, on 2026-10-05, by that script's first run. Findings 22 and 26.

Anyone evaluating a nondeterministic retrieval system on one pass is measuring a sample and reporting it as the system.

## Pre-registration

docs/FREEZE.md is the pre-registration as committed on 2026-09-25 at commit 373c881 in the private development repository, included byte for byte. docs/FREEZE_AMENDED.md is the same file with its 5 dated amendments and the edits of 2026-10-05, which changed:

- Amendments 1 to 3 (2026-09-25): A1 split into A1a and A1b; A3 redefined to reduce the final filter list; a name resolution rule added for A2.
- Amendment 4 (2026-09-28): the metric's primary figure counts venues only, with a secondary figure that adds event records.
- Amendment 5 (2026-10-05): the convergence figures in section 1.4 recomputed on the corrected identifier, with no rule changed; its table was corrected the same day.
- Section 1.7: "centres" became "centers".
- Section 2: the reference to `COST_ACCOUNTING.md` gained "(piece one's study repo, not published here)".
- Section 3: "behaviour" became "behavior".

Its references to internal planning files point at documents not included here.

Frozen in advance: the arm set, 8 arms (amendment 1 split one of them in 2, giving the 9 measured here), the strict arm's context assignment as a resolved table, what counts as a good answer, the stability gate at mean split-half Jaccard 0.70 and median 0.90, runs per arm, the pairing plan, the analysis code, and the cost ceiling.

**Five amendments are appended in docs/FREEZE_AMENDED.md, each dated with its reason. Two record that arms specified in the freeze would not have measured what they claimed, and one records that a figure inside the freeze was computed on the defective identifier and had to be recomputed after it had already been published as this study's headline.** That is the strongest evidence here that the pre-registration was real rather than ceremonial: a freeze that is never amended proves nothing about whether anyone was checking it. One arm leaked 15.8% of venues through a code path introduced one commit after the filter it was restoring. Another was a no-op as specified. Both were caught by verifying each arm's output before running it, and neither would have been caught by a passing test.

**The gate held against the result the study most wanted.** One arm failed it on a median of 0.867 against a 0.90 bar and was excluded from comparison rather than reported with a caveat, so the coverage figure that pairing was built to measure is not in this study, and the determinism finding it produced instead is.

## Reading order

| | |
|---|---|
| **The piece** | `docs/PIECE_TWO_DRAFT.md` |
| **The pre-registration** | `docs/FREEZE.md`, and `docs/FREEZE_AMENDED.md` with its amendments |
| **All 28 findings** | `docs/FINDINGS.md` |
| **Halts, with what each one cost** | `docs/M4_HALT.md`, `docs/M8_COST_HALT.md`, `docs/M8_PROVISIONAL.md` |
| **Analysis code, the assertion suite, and the frozen context table** | `specs/`, which holds working code rather than module specifications |
| **The data the figures recompute from** | `derived/`, with `specs/verify_published.py` to check them and `specs/make_figures.py` to draw them |
| **The 30-item human check, as it was graded** | `docs/spotcheck.html` |

## Notice on what this repo contains, and why

**The derived answer sets are published, and the headline figures recompute from them.** A result like 16.7% [8.0, 26.6], on a good-answer classification checked against 30 human-graded items, is assertion unless a reader can recompute it, so `derived/` holds the 186-pair good-answer denominator, each arm's reachability over those 186 pairs, and the per-pair appearance counts across the ten baseline runs. About 240KB in 3 CSVs, with venue ids and names inline, and a README describing each file.

```
python3 specs/verify_published.py
```

That script reads only those CSVs. No engine, no database, no network. It recomputes the denominator, all 8 reported arm percentages, the appearance distribution, the union series and single-run capture, and **exits non-zero if any of them disagrees with what is published here.** On its first run it failed 3 assertions, 2 of them real defects in this study: the order-dependent union series, and a denominator that covers 28 of the 40 benchmark queries without saying so.

**Two published tables do not recompute from this repository, and they are named rather than glossed.** The split-half stability figures need the per-run answer sets for every arm, a 1.6MB membership matrix that is closer to a run artifact than to a derived set, and the judge quality column needs per-run scores. Those stay out, with the raw outputs. The engine is not published either, so nothing here can be re-run, only re-checked.

**Real venue names are included deliberately.** They are publicly listed businesses appearing in a public catalog, they are not identifying content about individuals, and at least one finding depends on a specific one: `San Francisco Museum of Modern Art` truncating to `San Francisco Museum of Modern Ar` **is** the truncation finding, and it cannot be shown without the name.

**Real individuals are not included.** Performer names appearing in event titles were replaced with role-and-type placeholders such as `<comedian name>: <show title>`, which leaves every finding identical. That replacement was made across the full commit history before this repository had a remote, not only at the tip, because the freeze commits are the evidence and are therefore published too.

**Credentials appear nowhere, in any commit.** Raw run outputs, roughly 2MB across 99 files, are excluded by location rather than by pattern, since negation entries under an ignored parent silently fail.

**The engine itself is not published.** This repository holds the study: its design, its halts, its analysis and its results. One patch to the engine's judge is included because the defect claim is unverifiable without it, and a judge's error handling is not a moat.

## Honest limits, stated here rather than only in the body

- **Cost was measured only after it was spent.** The study's own ceiling was set from the single instrumented model call, which turned out to be 15% of per-query spend. This is the same shape as the two findings above and it is about the study's process rather than the engine's.
- The judge shares a model snapshot with the stages it grades, including the labeling pass the strict arm filters on. A human check narrows this and does not eliminate it, and that check was graded by the system's author, so not blind to intent.
- Six of nine arms are not gated and everything attributed to them is directional.
- **The arm table does not add.** Each row is one layer removed with the others intact. By the author's account of the system's development, which no committed record documents, this system has interaction effects, so there is no arithmetic from these rows to the cost of removing two layers.
- One of the original filter's five branches was unreachable and never executed.

## License

The code (the Python scripts in specs/) is under the MIT License, in LICENSE. The data, derived tables, figures and documents (derived/, docs/, the JSON and Markdown files in specs/) are under CC BY 4.0, in LICENSE-DATA.
