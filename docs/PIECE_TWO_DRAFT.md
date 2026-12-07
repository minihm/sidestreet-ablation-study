# What each retrieval layer buys, and what strictness costs a discovery engine

*Draft, 2026-10-11. Study repo, with specs, assertions and analysis code. Measured against a private system at a stated commit.*

---

## The question

A local discovery engine had a filter that required venues to carry an occasion label before they could be returned. The filter was removed in July 2026 over several commits. The original framing of this study asked what that filter had excluded, which is a coverage statistic about one dead design.

The better question is a product one. **A discovery engine should probably be loose, because a looser match leaves room for the user to find something they were not looking for.** Strict matching may be wrong by design for this product. That is a claim worth testing, because it could come out the other way: the excluded set might be mediocre, in which case the filter was right on coverage grounds and the argument that removed it was wrong.

So the study measures what each retrieval layer contributes, with strictness as one arm among several.

## What was measured

The system is a layered retrieval engine: query interpretation as its own stage, routing to name matching or contextual matching under a loose hard filter, re-sorting, then scoring and match-logic labeling. 9 arms, each removing 1 stage or restoring the old filter, run against 40 held-out benchmark queries.

![The layer stack, and where each arm cuts](figures/fig-1-layers.svg)

**The metric.** Of the venues the engine's own judge grades as good answers under the full architecture, what share are unreachable under the arm, which is recall of good answers lost.

**Answer sets are majority-rule over repeated runs.** Single runs proved too variable to stand for the engine, as the next section shows.

**A stability gate was fixed before the arms ran.** An arm has to reproduce its own answer set across independent halves of its runs, at a threshold calibrated on the baseline's own measured curve, before it is eligible for comparison. Arms that fail are reported and not compared.

Full protocol, including everything frozen and the 5 dated amendments to it, is in the study repo.

## 2 findings about the instrument

Both of these were found while trying to reach the starting line, and both bear on how the results table should be read. The first is that the scores in it were produced by an instrument that could not report its own failure. The second is that any single measurement of this engine is a sample.

### The judge could not report its own failure

The engine grades its own results with a model call. That call's failure path returned a quality score of 3, and the pass criterion was a score of 3 or better. **Every failed judge call therefore read as a pass, and nothing downstream could distinguish one.**

It was reachable in ordinary operation. The judge emits 1 JSON entry per venue under a fixed token cap, so its output truncated as result sets grew, on roughly half of large ones.

The defect was 3 layers deep, and any single layer preserved the behavior: a default of 3 in the exception handler, an `or 3` at the collection point that rewrote a surfaced failure back into a passing score, and a pass rule that treated an absent score as a pass. None of the 3 would stand out in code review.

Fixing it moved the quality distribution down. The fallback signature fell from 5.4% of query-runs to zero, scores of 2 rose by 4.9 points, and the mean fell from 3.95 to 3.83. **Every quality figure the system produced before the fix, including 59 stored benchmark runs, counted undetected judge failures as passes, so none of them measures answer quality alone.**

### A single run's answer set is not the engine's answer set

The engine sets no temperature and no seed at any of its model call sites, so it runs at the API default and is nondeterministic at 2 stages.

Across 10 identical runs, same commit, same catalog, same queries, nothing changed: **the set of venues a query can return grows from 8.47 venues to 15.28 and is still growing at the tenth run. A single run captures 55.5% of what 10 reach**, averaged over every subset of the 10 baseline runs, across 611 venue-query pairs on 40 queries.

The distribution behind that average is bimodal rather than spread. Of the 611 venue-query pairs the baseline arm returned at all, **21.4% appeared in exactly 1 run of 10 and 28.3% appeared in all 10**, which leaves a stable core, a large one-off tail and a thin middle.

**The single-run figure was published wrong twice before it reached 55.5%**, first as 47.0% from runs keyed on venue names and then as 56.0% from a series that depended on run order. How each error was caught, and by what, is set out in "What caught what" at the end.

Roughly 30 recorded engine versions of this system were each benchmarked on single runs, so version-to-version movement inside this spread was never signal. Scores were compared between versions, regressions were identified, and fixes were credited, on numbers drawn once from a distribution that needs 10 draws to stabilize. The individual decisions may still have been right, and the evidence that they were cannot be recovered.

![Venues a query can return, by number of identical runs](figures/fig-2-convergence.svg)

Per-arm reproducibility, measured as split-half Jaccard of the majority-rule answer set, against a gate fixed before the runs at mean 0.70 and median 0.90:

| Arm | Runs | 5v5 mean | 5v5 median | 2v2 mean | 2v2 median | Verdict |
|---|---|---|---|---|---|---|
| A0 baseline | 10 | 0.795 | 1.000 | 0.708 | 0.800 | passed |
| A1a strict | 10 | 0.787 | 1.000 | 0.695 | 0.800 | passed |
| A1b strict, faithful | 10 | 0.745 | **0.867** | 0.663 | 0.800 | **failed on median** |
| A5 query interpretation removed | 5 | | | **0.919** | **1.000** | ungated, and see below |
| A6 L3 scoring and re-sort | 5 | | | 0.791 | 0.908 | ungated |
| A7 cluster layer | 5 | | | 0.721 | 0.854 | ungated |
| A3 SQL hard filter | 5 | | | 0.676 | 0.800 | ungated |
| A4 semantic matching | 5 | | | 0.623 | 0.800 | ungated |
| A2 single pass over the index | 5 | | | 0.458 | 0.500 | ungated |

**The gate is 0.70 mean and 0.90 median at a 5-vs-5 split.** 3 arms were funded for 10 runs and can be measured that way. The other 6 ran 5 times, so the widest split available for them is 2-vs-2, and a 2-vs-2 estimate is lower by construction: smaller halves overlap less. The pre-registration recorded that effect before the arms ran, from 0.603 mean at 2 runs per side to 0.768 at 5, and the analysis code refuses to judge a 2-vs-2 figure against the 5-vs-5 bar.

**Measured the way the 6 ungated arms were measured, the baseline does not clear its own gate.** A0 at 2-vs-2 is 0.708 mean and 0.800 median, against a 0.90 median bar. So the 6 ungated arms were measured with an instrument weak enough to fail the system it was calibrated on, and their missing gate verdict says nothing about their stability.

**1 ungated arm is more reproducible than the baseline on the only comparison that is like for like.** A6, with the L3 scoring layer removed, reads 0.791 mean and 0.908 median at 2-vs-2 against the baseline's 0.708 and 0.800, and nominally clears the gate at a split where the baseline misses it. It stays labeled ungated, because the gate was frozen at 5-vs-5 and an arm is not promoted by the comparison that happens to flatter it. What the data support is narrower: nothing in this study shows A6 to be less reproducible than the baseline.

**A5 has the highest reproducibility in the table and the worst quality of any arm**, which the section on stability gates below takes up.

Anyone evaluating a nondeterministic retrieval system on 1 pass is measuring a sample and reporting it as the system. Benchmark tables for retrieval are routinely single-pass point estimates with no stated variance. This is checkable by anyone with a nondeterministic retriever and the patience to run it 10 times.

## The result

**The pre-reversal filter puts roughly 16.7% of the engine's good answers out of reach, with a 95% interval of 8.0% to 26.6%.** 186 venue-query pairs are judged good under the full architecture; 155 survive the strict filter and 31 do not. The 186 pairs come from 28 queries and pairs within a query are not independent, so the interval resamples queries: 10,000 resamples of the 28, under a fixed seed, by a script published with the data. Which answers count as good is a model's classification, checked against a 30-item human sample described below.

**Those 186 pairs come from 28 of the 40 benchmark queries, which bounds what the figure is about.** For the other 12, no venue appeared in a list scored 4 or 5 in a majority of the 10 baseline runs, so they contribute nothing to the denominator and nothing to any percentage in the table below. 5 scored 2 or below in every run, 1 of them scoring 1 in all 10 runs. **A recall-of-good-answers metric is blind to every query that has no good answers**, and those 12 are where a change to the architecture would matter most. So 16.7% [8.0, 26.6], on that model-judged and 30-item-checked classification, is a statement about the queries this engine already answers well.

"Good" is a classification made by a model, so the figure is only worth what that classification is worth. A 30-item human check, stratified toward the threshold the classification turns on, **agrees with the model on 87% of items, and its disagreements do not lean one way**. That is evidence against a large bias and not a demonstration that there is none. The residual uncertainty is a 95% interval of 5% to 30% on the disagreement rate, and a criterion that is genuinely ambiguous at exactly its own boundary. Details are in the limits section.

That number is from the one strict arm that cleared the stability gate. It is reconstructed by running the original July prompt over the benchmark to recover the filter's own routing decisions, then applying the filter's SQL predicates verbatim, so the exclusion is the one the original design would have made rather than a present-day guess at it.

**Roughly one sixth of good answers is a real cost, and it is smaller than the argument for removing the filter implied.** The filter was removed partly on a popularity-bias argument. The exclusion does correlate with coverage: venues the labeling pass declined to label have a median 20 reviews against 109 for labeled ones. But a figure of that size, with an interval running from 8.0% to 26.6% and a good-answer classification checked on only 30 items, does not settle a product question on its own, and the study does not claim it does.

### What the other layers appear to buy

These arms could not be gated, because gating requires 10 runs per arm and the budget funded 10 only for the arms carrying the central claim. **They are directional and should not be read as measured effect sizes.**

**These numbers do not add.** Each row is the cost of removing that one layer with every other layer intact. There is no arithmetic from this table to what removing 2 layers costs, and the table cannot be read as a decomposition of where the quality lives.

I saw this during the system's development, and it rests on my account, because no committed record documents it. After the first architecture failed, the layers were built and tested together, and that failed too. The work moved to one layer at a time, fixing and testing each in isolation, and that worked. **Then the same layers tested together again produced materially worse results than they had individually.** The rebuild went one layer at a time because the assembly behaved differently from its parts, which is also the reason this table can only report one-at-a-time removal.

So the interaction between layers is unmeasured here, by construction. A one-at-a-time ablation over a system with interaction effects of that kind tells you what each layer contributes in the presence of all the others, and nothing about what any pair contributes together.

![Share of good answers lost when one layer is removed, per arm, with 95% intervals over queries](figures/fig-3-arms.svg)

| Arm | Layer removed | Primary | 95% interval | Excluding the 99 | With events counted | Gate |
|---|---|---|---|---|---|---|
| A7 | cluster layer | **11.3%** | 4.5 to 20.0 | 11.3% | 10.9% | ungated |
| A1a | strict filter restored | **16.7%** | 8.0 to 26.6 | 16.7% | 16.1% | **passed** |
| A3 | SQL hard filter | 39.8% | 27.4 to 53.7 | 39.8% | 38.5% | ungated |
| A4 | semantic matching | 44.1% | 30.4 to 57.4 | 44.1% | 42.7% | ungated |
| A6 | L3 scoring and re-sort | 51.6% | 39.2 to 63.6 | 51.6% | 50.5% | ungated |
| A5 | query interpretation | 69.4% | 52.8 to 84.5 | 69.4% | 67.2% | ungated |
| A2 | single pass over the index | 87.1% | 79.5 to 93.4 | 87.1% | 87.5% | ungated |
| A1b | strict filter, faithful | not compared | | | | **failed, 0.867 median** |

The denominator is A0's good-answer set, 186 venue-query pairs judged 4 or 5 by majority rule over 10 runs. Intervals resample the 28 contributing queries, as above. Every "good" in the table is the model's classification, checked against the 30-item human sample described above.

Those 186 pairs come from 28 of the 40 benchmark queries, for the reason given above, so **every percentage in this table is a statement about the 70% of the benchmark the engine already answers well.**

**The second column is a null result.** Of the 186 good-answer pairs, exactly 1 involves a venue the labeling pass never evaluated, so excluding all 99 of them moves no figure in the table. The pre-registration committed to reporting it, and an earlier version of this column was identical to the primary for a different reason: the exclusion was silently doing nothing at all. Because the column reads the same whether the exclusion works or not, it had to be checked by recomputation.

**The count is 99 venues, and the published analysis code prints 96.** It builds that set keyed on venue name, and 3 of the 99 share a name with another. This is the same name-collision defect the assertion pass described below found in the benchmark output, surviving inside the study's own analysis code, and it was found during an audit after the analysis had run.

The event column moves the figures by at most 2.2 points, so no conclusion here depends on either variant.

**The table above counts only good answers made unreachable.** An arm could lose reachable good answers and return better lists for it, which is the entire case for a strict filter, so here is what each arm's lists were scored at, on the same runs:

| Arm | Layer removed | Judge quality, mean of 1 to 5 | Queries passing of 40, mean per run |
|---|---|---|---|
| A0 | nothing, baseline | 3.93 | 38.9 |
| A1a | strict filter restored | 3.97 | 38.6 |
| A1b | strict filter, faithful | 3.82 | 38.8 |
| A3 | SQL hard filter | 4.04 | 38.0 |
| A4 | semantic matching | 3.82 | 38.8 |
| A7 | cluster layer | 3.88 | 39.4 |
| A6 | L3 scoring and re-sort | 3.53 | 37.0 |
| A5 | query interpretation | 2.34 | 6.0 |

**Restoring the strict filter moved judged quality from 3.93 to 3.97 while putting 16.7% [8.0, 26.6] of good answers out of reach**, on a good-answer classification checked against 30 human-graded items. Strictness bought 0.04 points of list quality, which is inside the run-to-run spread, and cost a sixth of the engine's reach, so on this benchmark the trade runs one way.

**It also means the layer table cannot be read as a quality ranking.** A3 removes the SQL hard filter, loses 39.8% of good answers, and scores the highest judged quality of any arm at 4.04. Removing a layer can raise the average score of what survives while shrinking what survives, and 6 of these 8 rows are ungated. Only A5 degrades on both measures at once, and it degrades on both by a margin nothing else approaches.

### The cluster layer costs the least of anything measured

**Removing the cluster layer entirely costs 11.3% of good answers [4.5, 20.0], and removing query interpretation costs 69.4% [52.8, 84.5]. Both arms are ungated, so both figures are directional.**

The cluster arm is 1 of the 6 that **was never gated**, because the budget funded 5 runs for it and the split-half gate needs 10. That limits the instrument and says nothing against the arm: as the reproducibility table above shows, the baseline itself fails the gate when measured at the narrower split these 6 were measured at. It is directional, it rests on 5 runs where gating needs 10, and it should not be read as a measured effect size.

With that stated: the cluster layer is the most elaborate machinery in the system. Emergent clustering over the catalog, 32,535 membership rows, 144 clusters, a similarity table of 3.9 million rows, and a boost applied at query time. Ablating both of its mechanisms costs less than ablating any other layer, and roughly a sixth of what removing the query parse costs.

There are 2 qualifications. Ablating it required a code change at 2 sites, because the system's own clustering feature flag disables 1 of the 2 mechanisms and substitutes a legacy scorer for the other rather than removing it. And a layer can be cheap on this metric while doing something the metric does not see, such as result diversity, which this study did not measure.

What it does suggest is a misallocation. The elaborate layer sits near the bottom and the single model call that parses the query sits at the top, and that ordering was not what anyone expected going in.

## Why the architecture is layered at all, measured rather than asserted

A reasonable question about any layered retrieval system is whether one well-prompted model call over the whole corpus would do as well.

**It cannot be run: the corpus this engine retrieves over is 4,682,278 tokens against a 200,000 token context window, which is 23.4 times over, so no available model or budget fits it.**

So the single-pass arm runs on the largest representation that does fit, a 70,003 token structured index of name, type, neighborhood, rating and review count. It loses 87.1% of the good answers. That loss is a floor, because it shows only that 70,003 tokens of structured index is a weak substitute for 4.7 million tokens of reviews, editorial and extracted content. The useful figure is the factor: writing on retrieval architecture tends to assert that layering is necessary, and this measures how far over the line the corpus sits.

Handed the 70,003-token structured index in its context and asked only to return matching venues, the model returned venues that are not in it, at 3.3% of names returned.

## The rest of what the study found while trying to reach the starting line

These came out of building the same measurement and bound what the result can claim in narrower ways.

### A stability gate rewards degeneracy

The arm with query interpretation removed is the most stable arm in the study, at 0.919 mean reproducibility against the baseline's 0.708 at the same 2-vs-2 split, and the worst by every quality measure: 6 of 40 queries pass, judge quality 2.3 against 3.9, and 69.4% of good answers unreachable, a directional figure from an ungated arm.

It is stable because stripping the interpretation layer leaves little to vary.

**A reproducibility criterion applied without a quality criterion beside it will rank a broken system above a working one**, because any variance-based metric improves when variance falls because capability was removed.

### The gate held against the result it was most wanted for

2 arms differed in exactly 1 mechanism, a content-native expansion stage that pulls in venues the structured filter excluded. The pair was built so their difference would quantify what that stage buys in coverage, and the provisional figure, 8.5 points of recovered good answers, was the number this study most wanted.

**The arm without that stage failed the stability gate and is not compared.** It cleared the mean criterion at 0.745 against 0.70 and failed the median at 0.867 against 0.90, a narrow failure against a threshold fixed before the arms ran.

What the pairing produced instead is that **removing that stage degrades the arm's ability to reproduce its own answer set, so the stage was contributing determinism as well as coverage.** Stated directionally, because 3 reproducibility numbers with 1 below a threshold do not support an effect size.

The split was built for the coverage number and produced the determinism finding, through a gate set in advance rather than a comparison chosen after the results were seen.

### Cross-check availability is a constraint on what can be validated, and it is decided when the judge is chosen

The judge's call depends on assistant-message prefill. It seeds the reply with an opening brace so the model returns bare JSON, which is a common and sensible technique for getting parseable output.

**The model tier used to cross-check it rejects prefill outright**, with an explicit error: this model does not support assistant message prefill, the conversation must end with a user message. The first cross-check run failed on all 60 items for that reason, and the cause was only visible after reading the error text rather than the failure count.

The consequence generalizes past this system. **A judge whose call depends on prefill cannot be cross-checked by a model tier that refuses prefill without rewriting the call, and a rewritten call is no longer the thing in production.** So the set of models available to validate a judge is constrained by an implementation detail of how the judge was built.

That is a decision made at the moment a judge is chosen, and it is almost never visible then. An eval harness whose grader is a single model in a single family, using a technique that narrows which other models can imitate its call, has bounded in advance how well it can ever be audited. This study hit that wall while trying to bound its own correlated-error limitation, and worked around it by giving the cross-check a different prompt shape, which weakens the comparison in exchange for making it possible at all.

The point to act on comes when choosing a judge for an eval harness, while the choice is still cheap to change.

### 2 arms were specified in the frozen protocol and would not have measured what they claimed

The strict filter arm leaked. Applied correctly at the SQL layer, matching predicted exclusion within a point, it still returned 15.8% of venues that failed the filter they were supposedly behind. The path was the content-native expansion stage, which was introduced 1 commit after the filter reached peak strictness, in the same change that began removing it.

The SQL filter arm was a no-op. Specified as reducing one named list of filter conditions, and built exactly as specified, it changed nothing, because 23 further conditions are appended after that line. Run as frozen it would have produced "removing the SQL hard filter changes nothing" and reported it as a result.

Both were caught because every arm's output was verified before it was run, a check that a passing test does not perform.

### The step that would have caught 3 of these was in the standing process and left out

The project's own standing frame requires a smoke pilot before the freeze. The module list for this piece did not include one, and the omission survived the freeze commit and 3 dated amendments.

Written afterward as a set of assertions on properties of the output rather than a check that the pipeline runs, and pointed at data that already existed, **it found 5 defects in 1 pass, 2 of which the entire build phase had missed while producing that data, and none of which crashed anything.**

A conventional pilot would have passed the worst of them, because the analysis did not crash on a defective identifier: it ran to completion and printed a complete, plausible 9-arm table.

### The most instructive defect looked like data

The benchmark harness truncated venue names at 33 characters before printing them, and the analysis matched on those names. **144 of 5,751 venues have longer names and were unmatchable.**

The bias has a direction. Long names cluster: libraries, botanic gardens, national historical park visitor centers, restaurants with full descriptive names. Left unnoticed, the study would have reported that strict filtering disproportionately removes civic and cultural venues. That is plausible, interesting, and publishable, and it would have been an artifact of a display truncation in a print statement.

## Limits, in the body

**The judge scores lists, and the metric counts venues.** This is the limit most likely to change how the 16.7% [8.0, 26.6] should be read, including after the 30-item human check, and it is structural rather than incidental. The judge is handed a query and the returned result list, and it returns 1 score for that list. The analysis then treats every venue in a list scored 4 or 5 as a good answer. No venue in this study was ever judged on its own.

So the good-answer set is the set of venues that appeared in a list a grader called good, which differs from a set of venues a grader called good because a list can score 4 while containing a member that would score 2 alone. Every figure in the results table inherits that, including the headline.

**The direction of the resulting error is not determined by the design, and this study does not establish it.** It would inflate the denominator if weak members ride on strong lists, and could cut the other way if a strong venue sits in a list dragged down by its neighbors. Both happen, and which dominates is a measurement that was not made.

**The human check does not bound this, because it graded the same unit.** The 30-item sheet presented a query and a list of 5 venues and asked for 1 score, exactly as the judge was asked. So the human pass establishes that the judge scores lists the way a person scores lists, which is what it was built to establish, and it is silent on whether a list score is a reasonable proxy for its members. The venue-level question has no evidence in this study in either direction.

This limit was found in an audit after the runs. The pre-registration fixed what counts as a good answer in terms of the judge's score and never asked what the judge's score was attached to.

**The judge shares a model snapshot with everything it grades:** the same model identifier, including snapshot date, powers the judge, the query interpretation stage, the labeling pass that produced the occasion labels the strict arm filters on, and 2 other stages. The judge grades retrieval over labels it produced, against an intent it parsed.

A human pass is the only thing that bounds that, because every model in the pipeline is a Claude model and so is any model available to check it. **It has been run: 30 items, blind, stratified toward the boundary.**

**The judge agrees with the human on 87% of items, and the disagreements do not lean one way.** 19 of 30 exact, 28 of 30 within 1 point, 4 of 30 disagreeing on the good or not-good classification the metric actually uses. 30 items cannot establish the absence of bias, only fail to find it. Means of 4.03 for the judge against 4.13 for the human, with the judge scoring higher on 5 items and the human higher on 6.

**A model cross-check run first pointed the opposite way, and it was wrong.** That grader, a different model tier given only the query and the returned venues, disagreed with the judge's good-answer classification on 19 of its 60 items (32%) and rated systematically lower. Within the 30-item human-check sample the 2 models disagreed on 19 items (63%), and **the human sided with the judge 17 times and with the cross-check twice.**

The reason generalizes: the cross-check was deliberately deprived of the judge's context, no parsed intent and no engine scores, in order to break the shared-model correlation, **and that made it a worse grader.** Its disagreement was a useful signal about where to look and was not evidence that the better-informed grader was wrong. Treating an independent grader's dissent as a correction, when that grader was handicapped to make it independent, is an error this study made before the human pass settled it.

What remains unresolved: 30 items gives a 95% interval of 5% to 30% on the disagreement rate, so the agreement is high and imprecisely measured. All 4 residual disagreements are boundary cases and 2 are exactly 3-versus-4 calls, which the human grader described as genuinely vague in either direction, so part of that 13% is irreducible ambiguity in the criterion rather than error by anyone. And the human rater is the system's author, so not blind to what the engine is meant to do. A second independent human on the same sheet is the next thing worth having and has not been run.

**6 of 9 arms are not gated.** The budget funded 10 runs for 3 arms and 5 for the rest. Only the baseline and 1 strict arm cleared the stability gate. Everything else in the layer table is directional.

**The strict arm reproduces the original rules with a different model executing them.** The July prompt is byte-identical, but the model executing it is not the one that executed it in July; the substitute is the same model already present at every other stage.

**The strict arm's exclusion is scoped to venues the labeling pass actually evaluated.** The catalog holds 5,751 queryable venues. 2,245 have all 10 occasion fields null, and of those **2,178 were evaluated and declined below a 0.3 confidence threshold while 67 were never evaluated at all**, because they were added by later seed scripts. Across the whole queryable set, 99 venues have no evaluation record, and those 99 are what the second results column excludes.

**The pre-registration states these as 2,302 and 81, and those figures do not reproduce.** The catalog is the same size the freeze recorded, 5,751, and the attempt records are the same 2 files, so this is not drift in the data. No predicate tried reproduces 2,302 or 81, and rather than reverse-engineer one, the figures above are reported with the predicate stated: all 10 occasion fields null, against the attempt records the analysis code reads. The freeze is published with the discrepancy intact. A pre-registered number that cannot be recomputed is a defect in the pre-registration, and papering over it with the recomputed figure would remove the only evidence that it was ever checked.

**1 of the original filter's 5 branches never ran.** It is reachable from no routing rule in the original prompt and survives only in 2 lookup tables. In a study about that architecture's reversal, part of what the strict design did was never executing.

**A provisional version of the results table was wrong, and not in one direction.** An earlier analysis on the defective identifier put the cluster layer at 26.4% where it is 11.3% (ungated, [4.5, 20.0]), and the semantic layer at 28.3% where it is 44.1%. The prediction at the time, mine, was that the errors would uniformly understate differences. They did not, the ranking did not survive, and **a table built on a defective identifier should not be read as approximately right, because its errors need not share a sign.**

**7 of the 40 benchmark queries are wall-clock dependent**, and the engine injects current time into routing. Arms were run in randomized order under a recorded seed so that arm is not confounded with time of day.

**Cost was measured only after it was spent.** The engine carries no token accounting, so the study's own budget ceiling was set from the single instrumented call, which turned out to be 15% of per-query spend. The ceiling was breached by the ordinary cost of the work, with nothing behaving pathologically.

**The ceiling was raised rather than enforced.** It was frozen at 40 dollars of engine and judge spend with a 6-dollar per-arm cap. When that was breached, the response was to re-measure the per-call cost, record what the original figure had missed, and raise the ceiling to 110 dollars to fund the remaining arms, and measured engine and judge spend finished at no less than 63.26 dollars. That is the right call on the merits and it is still a pre-registered limit that did not hold. A ceiling set from 1 instrumented call out of 7 was a number with no standing to constrain anything, and the halt it triggered was useful because it forced the re-measurement.

**The study modified the system it was measuring, in one place, against its own written recommendation.** The query interpretation system prompt is 6,974 tokens, byte-identical on every query, re-sent uncached on all of them, and 65% of per-query cost. It was cached as a prefix in the study copy so that 10 runs of 3 arms were affordable. The cost analysis that found this recommended against enabling it, on the grounds that it modifies the system under study for a reason that is not strictly required to run it. The ruling went the other way, for the cost reason above.

There are 3 consequences. Every arm including the baseline ran with it, so **no comparison between arms is affected.** It was applied at 1 of the 2 interpretation call sites, the main parse and not the sub-query parse, so the uncached path is still in the measurement. And **the convergence finding is a floor**: caching cannot change outputs, it can only remove the variation a repeated identical request would have introduced at 1 of the 2 nondeterministic stages, so the uncached engine is at least as variable as what was measured. That direction favors the finding, and the caching is still a modification of the system under study.

**Latency was instrumented and then given up.** 2 wall-clock findings existed before the re-run: an L3 ablation 4.2x slower than the baseline, peaking at 82 minutes for 1 run, and content-native expansion at 2.4x. Both come from the M7 run set, 9 arms at 5 runs each, run on 2026-09-25 without caching and reported in `docs/M8_PROVISIONAL.md`. Caching changes latency, so those figures are not comparable with the final runs and are not re-confirmed by them. They stay attributed to the M7 run set, and the final arms report no latency at all, which was the stated price of the caching decision.

**The strict arm's independent variable is a modal vote over a nondeterministic parse.** The original filter routed on a model-assigned occasion, so restoring it means restoring something the model decides per call. The assignment was resolved in advance into a frozen table, by majority vote over repeated parses, and published as `specs/frozen_context_table.json`. That makes the arm reproducible and it does not make the variable crisp: a query whose parse splits 6 to 4 enters the table as though it split 10 to 0. The table records the vote counts, so a reader can see which rows were close.

### What the pre-registration promised and this piece does not deliver

3 commitments in `docs/FREEZE.md` are not met, and the file is published with its 5 dated amendments so the gap is visible rather than argued.

**Section 1.6 promised unscored queries as a reported covariate.** They were measured: 0 of 400 query-runs for the baseline, 1 for A1a, 3 for A1b, and 0 to 4 across the 5-run arms. The counts are small enough that no arm's result turns on them, which is why they were left out, and the commitment was to report them whether or not they were interesting.

**Section 1.7 promised the metric crossed against review count, content-unit count and cluster membership depth**, to test whether loss concentrates in low-coverage venues. None of the 3 was run. The intent was to separate a layer's contribution from the sheer volume of content behind the venues it reaches, and it is the analysis most likely to change how the layer table should be read. Nothing in this piece substitutes for it.

**The metric and the answer-set rule were frozen independently, and together they discard queries.** Section 1.7 fixed the metric as recall of good answers lost. Section 1.4 fixed the answer set as the majority-rule set over runs. Each choice is defensible in isolation, which is why each passed its own review, but composed they drop any query with no majority-good venue, and 12 of 40 queries land there. Nothing in the pre-registration asked what the 2 rules did to each other.

**That is a failure class a freeze structurally cannot catch.** A freeze locks each decision at the moment it is made, and it is strongest exactly there: it is why 2 arms in this study were caught measuring the wrong thing before they ran. An interaction between decisions is not itself a decision anyone makes, so there is no moment at which it gets written down and nothing for the freeze to lock, which leaves pre-registration guarding against a decision changed after the results were seen while offering no protection against a consequence that no decision recorded.

**Section 1.8 promised per-query pairing.** Every figure reported is pooled across the 40 queries. The paired per-query contrasts were the reason the design could claim between-query variance cancels, and without them the arm comparisons rest on a pooled difference instead of the within-query contrast the design was built to support. The runs hold what is needed to compute it.

The first of those 3 is a reporting choice. The other 2 are analysis the freeze committed to and the budget halt ended before reaching.

## How layer isolation was arrived at rather than designed

The engine’s layered architecture was never planned. It accumulated one separation at a time, as each part of what began as a single retrieval call failed in a way that could not be diagnosed from the outside. (Source for the dates, examples and caveats in this section: docs/JOURNEY_EVIDENCE.md at 7ded7ed.)

The original design labeled every venue at ingest from a hardcoded list of 11 occasion labels and 3 sequence roles, and those labels fed clustering directly. A vocabulary that small could not describe the catalog, and the assignments were unreliable even within it: the stored data still shows 2 Tenderloin dive bars ranking in the top 5 for tourist_anchor, while the coffee shops carry no solo_work score at all. Because clusters were built from labels and the relationship edges were built from clusters, a single wrong label could reshape the graph around it, and many labels were wrong. Labels also carried 70 to 78% of the ranking weight, so a venue the list described badly was buried in the ranking as well as mislabeled, and new venues with strong attributes and no collaborative-filtering history were gated out of results entirely.

I spent several rounds trying to repair this inside the existing framework, with better lists, better prompts and better filters. The rounds also grew a bypass tier for categories the list could not describe at all, such as juice and poke shops, an attempt at labeling venues by hand, and labels that kept creeping back into the code after being removed, sometimes reintroduced by the coding assistant. The mistake is easy to name in hindsight: I was treating a design failure as an engineering backlog, and every round of fixes made the framework more expensive to abandon, which made continuing feel more reasonable than it was. The work already sunk into the approach had become the main argument for keeping it.

The repairs did improve the labels without improving retrieval, and the character of the remaining failures is what finally pointed at structure. Even when the model read a query correctly, the single label it produced could still pull the wrong class of venue, so a request for cheap late-night food after midnight came back with museums. In the same era the public library ranked ahead of cafes for espresso and pastry queries, carrying a collaborative-filtering solo-work score of 0.9 that the database still shows at the frozen commit. One pass was performing 4 jobs at once, parsing the query, matching names, filtering on meaning and pulling related results, and when an answer was wrong there was no way to tell which of the 4 had failed.

What ended the repair rounds was noticing that the premise itself was wrong, because an entity does not have an intent: the query has the intent and the venue has attributes, and the original design had welded the 2 together at ingest. The redesign that followed was driven by diagnosis first and quality second. A single block of logic that produces a wrong answer leaves nothing to inspect, so each layer had to emit an intermediate result that could be examined and blamed on its own. Once the layers existed, each could also carry its own evaluation and be rebuilt against its own target, and the harness that now scores intent, retrieval and result quality separately exists because of that requirement. It is the same harness this study runs on.

The repository’s history shows how little of this was decided in advance. The strict filter appears fully formed in the first commit on June 19, with no record of it ever being designed, and it came out in 2 steps, on July 13 and 14. Query interpretation took 7 weeks to separate completely: it became its own LLM stage on June 20, venue type split from occasion on July 1, the model was demoted from choosing labels to emitting a coarse hint on July 13, and the label left the output schema entirely on August 8. By the end the labels had left ranking entirely, the surviving filters had become ranking multipliers over a few structural constraints, and at the study's frozen commit the old vocabulary no longer filters or ranks anything: the retrieval engine still names it in 6 inert lines (a variable name, a confidence column selected for schema compatibility and used in no filter or score, and 3 sequence-role names its itinerary helper ignores), and it survives in 51 of the repo's 187 files in all, mostly build scripts, benchmarks and interface labels. Name matching and semantic matching were never split by any single commit; they drifted apart across 4 commits, each prompted by its own failure, and 1 of those failures is still stored: in the v2.6.0 run, “Bloodhound bar sf” returned Trick Dog and “Flour plus Water restaurant” returned Boulevard, and the commit that fixed them names both queries in its message.

That history has to be read with some care. The engine’s version strings disagree with the commit order in one place, the eval logs show one change running 16 hours before its commit landed, and between neighboring versions where nothing separated at all, 39 to 58 of 200 benchmark queries still changed their entire top 3. The examples above survive these caveats only because their outputs are stored and the commits that fixed them name them. Working from a record this loose is much of the reason the present study pre-registers everything it measures.

By the time the strict filter was removed, the question this study asks had become unavoidable: no one could say which layer was carrying quality, because quality had only ever been measured through all of the layers at once.

## The decision this informed, and what was decided

The filter was already removed before this study ran, so the study did not decide that. What it informs is whether to restore it, which had been raised on the grounds that loose matching returns weak results. The answer is no, for a reason the study can show.

**Restoring the filter costs 16.7% [8.0, 26.6] of the engine's good answers and buys 0.04 points of judged list quality**, from 3.93 to 3.97 on a 5-point scale, which is inside the run-to-run spread. "Good" there is the model's classification, which a 30-item human check found no lean in. The grounds for restoring it were that strictness would improve what comes back. On this benchmark it does not improve it measurably, and the price is a sixth of the engine's reach.

**The more useful finding, though, is that the question this study was built around was the wrong question.** The study was designed for the strictness question: strictness is the reason it exists, it names the arm the whole protocol was reconstructed to support, and the reconstruction of the original filter took the most work of anything here, yet **strictness turned out to be the least interesting thing the study measured.**

The 16.7% [8.0, 26.6] is real, it survived a 30-item human check, and it is unremarkable on its own. What settles the product argument is the pair of numbers rather than either one, and neither half of that pair is surprising. Had the study produced only that number, it would have been a competent answer to a question that did not need one, which is the failure mode this portfolio exists to avoid.

What the study found instead, in rough order of how much it should change someone's behavior:

**The benchmark this system has been steered by for 30 engine versions reports single-pass point estimates of a quantity that needs 10 passes to stabilize.** That invalidates no individual decision, and it means no version-to-version comparison in that history carries the confidence it was read with.

**The judge that produces those scores could not report its own failure.** Every timeout, every truncation and every parse error returned the passing score, silently. That is fixed, and the 30-item human check found no evidence of bias in the scores it did return. Neither the defect nor its scale was visible from inside the system.

**The layer ordering is the opposite of where effort was going.** The most elaborate machinery in the system is at the bottom of the table and a single model call that parses the query is at the top. That is a directional result on ungated arms and it is still the most actionable thing here.

**The strictness question was a good question that the system had already answered by shipping.** The reversal happened in July for reasons that were not measured at the time, and the measurement now supports it on both sides of the trade. That answer needed about a paragraph of evidence, and this study spent several modules on it.

### The published data, and what it does not cover

`derived/` holds the 186-pair denominator, each arm's reachability across those pairs, and the per-pair appearance counts behind the convergence finding. `specs/verify_published.py` recomputes every figure above from those files alone, including the query-resampled intervals, and exits non-zero on disagreement. On its first run it failed 3 assertions, 2 of them real defects in this piece, one of which was the second version of the headline. `specs/make_figures.py` builds both charts from the same files.

The split-half stability table and the judge quality column do not recompute from it. Both need per-run data, which stays out with the raw outputs, and the engine is not published at all. **So the arm table and the convergence finding are checkable here and the stability table is not.**

### What this study hands forward

The arm table measures one layer removed at a time. It cannot say what removing 2 costs, and the reason is not budget: by my account of the system's development, which no committed record documents, layers that each passed in isolation were worse assembled. So the interaction between layers is unmeasured here by construction, and the one-at-a-time numbers are misleading about the architecture as a whole.

**That makes this study's main limitation a specification of the experiment that would fix it**: a factorial design over layer combinations, randomized, with a real effect estimate rather than a directional ordering. That factorial experiment is the natural follow-up, and whether it replaces or precedes the behavioral looseness question is a sequence decision recorded outside this piece.

### What caught what

The study's own record shows which checks caught which errors.

**The headline number was published wrong twice.** The first version came from name-keyed answer sets, the dataset this piece's own findings say cannot be read as approximately right, carried from a frozen document into the draft without being recomputed after the identifier fix. The second grew the union in directory order, so the curve depended on which run happened to be first. The method was the error: a series grown in directory order is one ordering of 10 runs reported as though it were the curve, which repeats the single-run mistake at the level of run order.

The first was caught by reading: an independent audit of the full draft by a different model, which also caught a retracted claim still standing in the text, a false reproducibility claim in the README, and a clipped figure. **Reading catches claims that are wrong, and it caught several.**

**The second was caught the same evening by a 90-line script on its first execution**, committed at 20:44 on 2026-10-05, under an hour after the audit's last pass. `specs/verify_published.py` recomputes every published figure from the published data and exits non-zero on disagreement. Run once, it failed 3 assertions. 2 were real defects, the order-dependent series and the fact that the good-answer denominator covers 28 of the 40 benchmark queries rather than all 40, and the third was a rounding threshold in the check itself. The series had already survived the independent audit, and the 28 was something nobody had thought to ask.

**Reading does not catch a correct-looking number produced by a wrong method**, because there is nothing on the page to disagree with: the series rose, the capture figure was plausible, and the denominator said 186, which was right. Every reviewer including the adversarial one read past both, and what caught them was an assertion that could fail.

That is the same move as every other repair here. The judge defect was a branch that could not report failure. The 2 mis-specified arms were caught by verifying output before running them rather than by inspecting the code. 5 analysis bugs were caught by assertions. And the labels that kept returning for weeks were confirmed gone by scans, repeatedly, until a recorded search at the frozen commit showed what survives and that none of it reaches a filter or a score in the retrieval path.

**The generalization is narrow: for any number you intend to publish, write the check that recomputes it from what you are publishing.** The check runs against the artifact rather than the pipeline, which passed throughout, and from the artifact's own location, which is also how the published analysis code was found to be incapable of running there at all. The 2 errors a script found had survived every form of reading applied to them, and the script was 90 lines.

For the question the study was built to answer, the measured result stands: restoring the strict filter puts 16.7% [8.0, 26.6] of the engine's good answers out of reach, on a good-answer classification checked against 30 human-graded items, for no measurable gain in list quality.
