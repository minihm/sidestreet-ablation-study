# Findings for the write-up

*Recorded as they happened, per `PIECE_STARTUP.md` section 4: "Record findings when they happen, in the write-up spec. Several of piece one's best nearly lived only in a chat transcript."*

The designed contribution is the recall-of-good-answers-lost metric across arms. Everything below was found while trying to reach the starting line, which is the same pattern piece one produced.

---

## 1. The judge defect: a default that happens to be a passing value

**Measured at `place_intel_recon` `24926fd`. Fixed at `place_intel_recon_studycopy` `0f58feb`.**

`_run_l4b_eval`'s failure path returned `{"quality": 3}` and the pass criterion was `quality >= 3`, so every failed judge call read as a pass and nothing downstream could tell. Reachable in ordinary operation: the judge emits one JSON entry per venue under `max_tokens=400` and needs 383 to 466 output tokens at 15 venues, so it truncated on roughly half of large result sets.

**Three layers deep, and any one alone preserved the behavior.** `quality = 3` in the except; `int(... or 3)` at the collection point, which rewrote a surfaced `None` back to a passing 3; and `l4b_pass = l4b_quality is None or ...` in the harness. Each is unremarkable in review. Composed, they make an instrument that cannot fail loudly.

**The fix's effect, measured.** The fallback signature (quality exactly 3 with no `adjustment_hint`, which the prompt spec makes a strong tell) went from **13 of 240 query-runs (5.4%) to 0 of 280 (0.0%)**. The mass moved down: L4b of 2 rose 4.9 points, mean fell 3.95 to 3.83. Pre-fix L4b means and pass rates were both inflated.

**Precision that matters.** `overall_pass` never included L4b, so the 39/40 family of figures was not inflated by this defect. And layer 3 was latent rather than active: unscored rows were excluded from the L4b denominator, not counted as passes. The active harm was layers 1 and 2. An earlier draft of this record overstated both points.

**What it costs the record.** Every pre-fix L4b figure carries it, including 59 stored runs under `scripts/eval/runs/` and this study's own six-run baseline. They are a floor on the judge's failure rate, not a measurement of answer quality.

**The second failure path survives the fix.** The 6.0-second collection timeout at `server.py:5175` is load-dependent, distinct from truncation, and unaffected by the cap. It fired in M7 on the slowest arm. It is handled by counting unscored queries as an arm-level covariate rather than by fixing it mid-study.

---

## 2. A single run's answer set is not the engine's answer set

Six identical runs of the full architecture, then ten after the fix, same commit, same catalog, same queries, nothing changed between them.

- Mean reachable set per query grows **4.75, 6.10, 6.83, 7.28, 8.12, 8.62, 9.00, 9.25, 10.03, 10.10** across one to ten runs. It flattens only at the tenth.
- **A single run captures 47.0% of the ten-run reachable set.** The six-run figure was 56.8%: measuring harder made the single-run share smaller, which is what a non-converging union does.

> **Corrected 2026-10-05.** The series and the capture figure above were measured on name-keyed answer sets, before the identifier fix. Recomputed on the final id-keyed runs the series is 8.55 to 15.28 and single-run capture is 56.0%. Left as written because it is the record of what was measured when. See finding 22 and `FREEZE.md` amendment 5.

> **Corrected 2026-10-05, 20:44.** The recomputation in the note above grew the union in directory order, and `specs/verify_published.py` failed on it in its first run, under an hour after that note was written. Averaged over every subset of a given size the series is 8.47 to 15.28 and single-run capture is 55.5%. See finding 26.

- Of 331 venue-query pairs ever returned, **29.9% appear in exactly one of six runs** and 27.2% in all six. The distribution is bimodal, a stable core and a large one-off tail.
- No `temperature` and no seed is set at any of the six model call sites, so L1 and the judge both run at the API default of 1.0.

**Anyone evaluating a nondeterministic retrieval system on one run is measuring a sample and reporting it as the system.** The engine's answer for a query is a distribution, not a set. Benchmark tables for retrieval are routinely single-pass point estimates with no stated variance, and this is checkable by anyone with a nondeterministic retriever and the patience to run it ten times.

**Consequence inside the study:** the union over runs is unusable as an answer set, so the majority rule over R runs is used instead.

---

## 3. A stability gate rewards degeneracy, and most evaluation gets this backwards

**A5, the arm with L1 ablated, is the most stable arm in the study and the worst by every quality measure.**

| | A5 | A0 baseline |
|---|---|---|
| split-half Jaccard, mean | **0.958** | 0.614 |
| split-half Jaccard, median | **1.000** | 0.600 |
| overall pass | 6 / 40 | 38 / 40 |
| L4b mean quality | 2.4 | 4.0 |
| A0's good answers unreachable | **80.2%** | n/a |

A5 is stable because it is degenerate. Strip the query interpretation layer and the engine returns nearly the same poor results every time, because there is almost nothing left to vary.

**A stability gate is a precondition for comparison and never evidence of quality.** Any reproducibility criterion applied without a quality criterion beside it will rank a broken system above a working one. This is not a subtle trap: it is what a variance-based metric does by construction when variance falls because capability was removed.

---

## 4. The stability gate's own specification error

`FREEZE.md` 1.5 required split-half Jaccard at R = 5, calibrated on a ten-run measurement that gave five runs per side. M7 ran five runs per arm, where the largest available split is **two against two**.

Applied as written to a 2-vs-2 figure, the bar **would have excluded 7 of 9 arms including the baseline, and reported that the full current architecture is too unstable to compare against itself.** That statement is false, and the numbers prove the diagnosis rather than the claim: A0 measures 0.614 at 2-vs-2 against the 0.603 that M2's own curve recorded for R = 2 on ten runs. The baseline behaved exactly as measured; the threshold was asked of a narrower split than it was built for.

**A specification error that produces a confidently wrong answer, rather than an obvious failure.** It belongs with the others because the failure mode is identical: a number that looks like a result, produced by a rule that was checked for correctness but not for applicability.

---

## 5. Two arms were specified in the freeze and would not have measured what they claimed

**A1 leaked through a path that post-dates the design it restores.** The strict filter-on-label arm applied the 8 CF predicates from `b0bc49e` correctly at the SQL layer, matching predicted exclusion within a point. End to end, **72 of 457 returned venues (15.8%) failed the gate they were filtered by, across 19 of 19 gated queries.** The path is CNS-4 content-native pool expansion, whose own comment says it injects venues that "didn't make the SQL pool (low CF, no structured category, skeleton entry)" so they "compete on equal terms". CNS-4 arrived in `df14bbef`, the commit immediately after `b0bc49e`, and the same commit that first cut the gates from 8 to 5. **The mechanism that defeats the strict filter arrived in the change that began dismantling it.**

**A3 was a no-op.** Frozen as "`base_filters` at `query_engine.py:562` reduced to `is_queryable = TRUE`", built exactly as written, it changed nothing: 0 of 4 queries moved, Jaccard 1.00. The line-562 initialiser holds only `is_queryable` and a chain-name list; **23 further constraints are appended after it**. Running it as frozen would have produced "ablating the SQL hard filter changes nothing" and reported it as a result.

Both were caught because every arm was verified by output before being run rather than after. Neither would have been caught by a passing test.

---

## 6. The strongest number exists only because a limitation was converted into an arm

**A1b minus A1a is 8.5 points.** Content-native pool expansion rescues 8.5% of the baseline's good answers from a filter built to exclude precisely the venues it recovers.

**That fact was about to be reported as a limitation.** The options on the table were to disable CNS-4 and caveat the confound, or keep it and caveat the leak. Splitting the arm turned the caveat into the measurement, and it is now the piece's strongest single number. The study's own question is what each retrieval layer buys; the pairing answers it for one layer in the setting where the answer is sharpest.

The general form is worth saying: **a limitation you can vary is an arm.** The instinct is to disclose it and move on.

---

## 7. L3 is a pruning stage, not only a ranking stage

*Pending confirmation on the re-run.* Wall clock was not a designed measurement.

| Arm | Mean wall clock | vs A0 |
|---|---|---|
| A6, L3 ablated | **1,824s** | **4.17x**, max 4,964s |
| A1a | 910s | 2.08x |
| A7 | 634s | 1.45x |
| A0 | 437s | 1.00x |
| A2 | 61s | 0.14x |

**Ablating L3 makes the engine 4.2x slower, peaking at 82 minutes for a single run.** With scoring skipped, far more candidates survive into later stages. A layer justified and documented as ranking turns out to carry a throughput role nobody was accounting for, and the only reason it is visible is that removing it made the system slower rather than faster, which is the opposite of what ablating a stage is supposed to do.

A6 is also the only arm with more than one judge timeout, 3 of 200, consistent with the collection timeout being load-dependent.

---

## 8. CNS-4's cost-benefit, on the exact mechanism the A1 split isolated

*Pending confirmation on the re-run.*

**A1a is 2.4x slower than A1b, and CNS-4 is the only difference between them.** 910s against 380s mean.

Set against finding 6: content-native pool expansion **rescues 8.5% of good answers at 2.4x latency**. That is a cost-benefit number on a single mechanism, measured on the arm pair built to isolate it, and it is the kind of number a product decision can actually use.

---

## 9. A single pass over the whole catalog still invents venues

Arm A2 is handed all 5,751 queryable venues as a structured index and asked to return matches. Of 182 names returned across 40 queries:

- 85.7% exact catalog matches
- 11.0% the full index line echoed back instead of the name, recoverable by parsing
- **3.3% not in the catalog at all**: `Cafe Trieste`, `The Saloon`, `The Slanted Door`, `Vespertine`, `Golden Gate Park`, `Tartine Bakery & Cafe`

The last is a variant of a real entry, so genuine invention is at or below 3.3%. **A model given the entire catalog in its context still returns venues that are not in it**, at a low but nonzero rate.

---

## 10. The corpus is 23.4x the context window, which is why layering exists

The representation the layered engine actually retrieves on totals **4,682,278 tokens** against a 200,000-token window.

| Component | Tokens |
|---|---|
| `google_reviews` | 1,776,920 |
| `venue_reviews` | 1,377,958 |
| `content_units` | 541,566 |
| `distinctive_specifics` | 446,967 |
| `extraction_notes` | 419,402 |
| structured fields | 70,003 |
| `google_editorial` | 49,460 |

A single pass at that representation cannot be run at any price on any current model. A2 therefore runs on the largest representation that fits, the 70,003-token structured index, and is reported as a floor rather than a head-to-head. Most writing on retrieval architecture asserts that layering is necessary; this measures the factor.

---

## 11. Four silent-skip defects of the same shape

Recorded together because the shape is the finding, not any one instance.

| Where | The silent default | What it produced |
|---|---|---|
| `_run_l4b_eval` except | `quality = 3` | every judge failure read as a pass |
| judge collection | `int(... or 3)` | a surfaced `None` rewritten to a passing 3 |
| M8 attempt records | `if p.exists()` skip | the 81-venue exclusion silently did nothing, so the with-and-without variants came out identical and a zero appeared where a real number belonged |
| A2 name resolution | unmatched names dropped | would have quietly shrunk the arm's answer set |

The third was mine, in the analysis code, written after finding the first two. The study copy has `extracts/` gitignored so the attempt records were absent, and the guard skipped rather than failed. It now reads from the frozen repo behind an assertion. **A conditional that skips on absence is the same defect as a default that passes on failure**, and writing about the first did not stop me producing the third.

---

## 12. The study's thesis landed on the study: the step that would have caught three findings was omitted

`PORTFOLIO_DURABLE.md` section 5 requires a smoke pilot before the freeze: "small n, scratch build, data discarded, and the discard rule enforced even if the pilot produces something that looks like a result." Piece one's own module list carries it as module 5.

**This piece's module list has no pilot.** It runs M0, M1, M2, M3 freeze, M4, M5, M6, M7, M8, M9. The omission survived the freeze commit and three dated amendments without anyone noticing, mine included.

**Five of the twelve findings in this file are defects that produced confident output rather than failing.** The judge fallback, the A1 leak, the A3 no-op, the `extracts/` silent skip and the stability-gate specification error all ran to completion and produced numbers that looked like results. Three of them reached a results table.

**A conventional pilot would not have caught the one that reached furthest.** M8 did not crash on the name-collision defect. It ran end to end and printed a complete, plausible nine-arm table. A pilot that verifies the analysis path executes would have passed it and reported success.

That is why M6.5 is a set of assertions on properties of the output rather than an execution check. Run against the existing M7 data before spending anything on new runs, it scored **2 of 5**, failing on identifier resolution, in-set uniqueness and split size, which are precisely three of the defects above. It also surfaced two defects the study had not found, both recorded in finding 13.

The general form, and the reason this belongs in the piece rather than in a process note: **the study's subject is an instrument that could not report its own failure, and the study reproduced that property four times in its own apparatus.** Each instance was caught by checking output rather than execution, which is the rule the standing frame already carried and which the module list dropped.

---

## 13. M6.5 found five defects in one pass, two of which the build phase had missed while producing the data

**The number is the argument.** One pass of assertions over data that already existed found **five defects. Two of them the entire build phase had missed while producing that data. None of them crashed anything.** Stated as a count it is an argument for asserting rather than executing; stated as a principle it is a platitude.

| Assertion | Result | Defect |
|---|---|---|
| identifiers resolve 1:1 | FAIL, 1,086 / 8,509 (12.8%) | name collision, name truncation, events as venues (three, decomposed) |
| in-set uniqueness | FAIL, 117 / 1,777 sets (6.58%) | distinct items collapsing inside one answer set |
| exclusion set non-empty | PASS | the `extracts/` silent skip, already fixed |
| split size matches calibration | FAIL, all 9 arms at 2-vs-2 | the stability-gate specification error |
| no arm is a no-op | PASS | the A3-no-op class, already fixed |

### The truncation defect, which is the more interesting one

`scripts/eval_v27.py:508` reads `name = (v.get("name") or "?")[:33]`. **144 of 5,751 queryable venues (2.5%) have longer names** and were therefore unmatchable in a name-based analysis. `San Francisco Museum of Modern Art` arrives as `San Francisco Museum of Modern Ar`.

**Its bias has a direction, which is what makes it dangerous.** It does not drop venues at random. It drops venues with long names, and long names cluster: `SF Public Library ;  Eureka Valley / Harvey Milk Memorial`, `San Francisco Maritime National Historical Park Visitor Center`, `William Joseph McInnes Botanic Garden and Campus Arboretum`, `New Eritrea Restaurant and Bar: Eritrean and Ethiopian Cuisine`. Libraries, botanic gardens, national historical sites and full-name restaurants.

A directional artifact of exactly this kind **looks like data rather than like a bug**. Had it gone unnoticed, the study would have reported that strict filtering disproportionately removes civic and cultural venues, which is a plausible, interesting, publishable claim, and it would have been an artifact of a display truncation in a print statement.

### The events defect, which made the provisional table wrong twice over

Event records arrive inside `results` with `conflated_id = None`, the separate `events` array is always empty, and **on event queries the event records are the majority**: 15 of 20 on `live music tonight`, 14 of 19 on `what to do in sf this weekend`. They were being counted as venues, inflating answer-set sizes and diluting every overlap figure.

**So the provisional M8 table was wrong in two independent ways**: names collapsed distinct venues into one, which inflated Jaccard and made arms look more alike, and event records padded every answer set on 7 of 40 queries. The two errors are unrelated in mechanism and both push the same direction, toward understating differences between arms.

---

## 14. The cost ceiling was set on the instrumented fraction of spend

`FREEZE.md` 2.1 set a $40 ceiling from the only instrumented number available, the judge at $0.0863 per run, while noting that three other per-query calls were not instrumented.

Measured afterwards: **the L1 intent parse costs $0.00966 per query, 4.5x the judge**, carrying a 6,975-token system prompt re-sent on every query with no caching. Full per-query cost is about $0.01683 and per-run about $0.673, so the 40 arm-runs projected at $3.45 actually cost about **$26.92, a 7.8x understatement**.

`COST_ACCOUNTING.md` (piece one's study repo, not published here)'s standing rule is "the engine's own reported number is never presented as a total". The judge figure was the only number in hand, and it became the total. **The ceiling was not breached by an arm behaving pathologically, which is what the per-arm halt was built to catch. It was breached by the ordinary cost of the work, measured properly only after it had been spent.**

---

## 15. What the A1 split produced, which is not what it was built for

**The pairing was built to measure coverage. It measured determinism instead, and only because the gate held.**

A1a and A1b differ in exactly one thing: whether CNS-4 content-native pool expansion runs. The split was created so the difference between them would quantify what that layer buys in coverage. The provisional figure was 8.5 points of recovered good answers, and it was called the piece's strongest single number.

**A1b failed the pre-registered stability gate and is therefore not compared.**

| Arm | Mean J | Median J | Threshold | Verdict |
|---|---|---|---|---|
| A0 | 0.795 | 1.000 | 0.70 / 0.90 | pass |
| A1a | 0.787 | 1.000 | 0.70 / 0.90 | pass |
| A1b | **0.745** | **0.867** | 0.70 / 0.90 | **fail on median** |

**Both of A1b's numbers matter.** It cleared the mean criterion at 0.745 against 0.70 and failed the median at 0.867 against 0.90. A narrow failure, against a threshold fixed before the arms ran and calibrated on the baseline's own curve rather than chosen to be clearable.

**The replacement finding: removing CNS-4 degrades the arm's ability to reproduce its own answer set.** Content-native expansion was contributing determinism, not only coverage. That is a claim about what the layer does, and it was reached through a gate set in advance rather than a comparison picked after seeing the numbers.

**Stated directionally, because that is all the measurement supports.** A0 0.795, A1a 0.787, A1b 0.745 is one arm falling below a threshold. It is not a quantified degradation, and no effect size should be read off those three numbers.

**The methodological point is the gate, not the arm.** The gate existed to stop exactly this: comparing an arm that cannot reproduce its own answer set. A1b being half of the pairing that was most wanted is the reason to hold the line rather than an exception to it. Constructing a different comparison after seeing the failure is the move the freeze was written to forbid.

---

## 16. A prediction of mine that was wrong, in a way that matters

When the provisional M8 table was reported, I predicted its errors would **uniformly understate** the differences between arms, on the reasoning that name collapse shrinks answer sets and inflates overlap.

**They did not.** Against the clean id-based table:

| Arm | Provisional | Final | Movement |
|---|---|---|---|
| A7 cluster | 26.4% | 11.3% | **halved** |
| A4 semantic | 28.3% | 44.1% | **rose sharply** |
| A1a strict | 17.0% | 16.7% | barely moved |
| A6 L3 | 62.3% | 51.6% | fell |
| A3 SQL filter | 37.7% | 39.8% | rose slightly |
| A5 L1 | 80.2% | 69.4% | fell |
| A2 single pass | 73.6% | 87.1% | rose |

**The difference between a directional error and a non-directional one is the whole question of how much weight a provisional table can carry.** A directional error is one a reader can adjust for: knowing everything understates by some amount, the ranking survives and the conclusions bend in a known direction. A non-directional error offers no such correction. The provisional ranking was not preserved, A7 and A4 swapped places by a wide margin, and nothing in the provisional table indicated which entries would move or which way.

So the honest instruction is narrower than "provisional numbers are approximate": **a table built on a defective identifier should not be read as approximately right, because its errors need not share a sign.**

---

## 17. Four defects in the analysis code, none of which crashed

Found while producing the final table, all in code I wrote, each caught because a number refused to reconcile rather than because anything failed.

| Defect | How it surfaced |
|---|---|
| The assertion suite still parsed the printed name table, so it reported the old defects against data that already carried ids | 2 of 5 assertions failing after a fix that should have cleared them |
| Its arm-comparison check indexed the parsed dict instead of the `ids` list inside it, so every arm read as identical to A0 | all 8 arms reported identical to the baseline, which was known to be false |
| `load()` capped at 5 runs per arm, silently ignoring runs 6 to 10 of the three arms option C funded 10 runs for | the stability gate still reporting 2-vs-2 after a re-run bought 5-vs-5 |
| A2 returns venue names while A0's good set is ids, so their overlap was zero by construction | A2 reading as exactly 100% unreachable |

**The dict-versus-list slip appears twice, in two different files, written days apart.** `set(some_dict)` returns the key set, which is a plausible-looking set of the wrong thing. It produced a constant 5.00 union size in the M8 reachable-set calculation, and later made every arm look identical in the assertion suite. Both times the output was well formed and wrong, and both times the tell was a number that was too round or too uniform to be real.

A fifth, in the same family: the secondary with-events figure returned exactly the primary for all eight arms, because a good set built from venue ids can never contain an event. It needed its own denominator.

---

## 18. How much of the duplication was the measurement rather than the engine

Under name matching, 6.58% of result sets contained a repeated entry. Under id matching, **7 of 2,388 result sets (0.29%) contain a genuinely duplicated venue id.**

So roughly 96% of the apparent duplication was the measurement collapsing distinct venues that shared a name, and the remaining 0.29% is the engine actually returning the same venue twice in one result set. The engine defect is real and it is 20x smaller than the name-based figure implied.

Worth stating because it cuts against the study's own instinct: not every defect a better measurement reveals is bigger than it first looked.

---

## 19. The engine returns events in volume and the judge almost never rates them well

**601 event records across 400 A0 query-runs. 6 of them were ever judged good.**

Event records arrive inside the venue results with no identifier, concentrated in the 7 event and timing queries, where they can be the majority of what comes back: 15 of 20 on `live music tonight`, 14 of 19 on `what to do in sf this weekend`. And they contribute 6 of the 192 items in the secondary good set, 3.1%.

**This is a result about the product rather than about the study.** On a class of query the engine answers with events, it is returning a large volume of results that its own judge, the same model family that powers its retrieval, rates as not good. The primary and secondary metrics differ by 0.4 to 2.2 points precisely because so little of that volume survives the quality threshold.

It is also the reason the primary/secondary split cost nothing to report: the divergence is small, and the small divergence is itself the finding.

---

## 20. The human pass resolved it, and reversed what the cross-check implied

**What was run, and what it cannot establish.** The correlated-error limitation is that the judge shares a model snapshot with the stages it grades. Every model in that pipeline is a Claude model, and any model available to check it is also a Claude model, **so no model pass can bound Claude-correlated error.** A cross-check was run anyway, by a different model tier, given only the query and the returned venues with no access to the parsed intent or the engine's scores. It is reported as a cross-check and not as the human spot-check. The human pass is prepared and not run.

**Sample.** 60 items, stratified as specified: 50% at the 3-versus-4 boundary where a disagreement flips the classification, 25% low, 25% high, weighted toward the two arms that cleared the stability gate (A0 18, A1a 13).

**Agreement.**

| | |
|---|---|
| exact score agreement | 28/60 (47%) |
| within one point | 52/60 (87%) |
| **disagreement on the good/not-good classification** | **19/60 (32%)** |
| mean judge / mean cross-check | 3.65 / 3.08 |

**Disagreement concentrates at the boundary, sharply.**

| Stratum | n | Classification flips |
|---|---|---|
| boundary (3, 4) | 30 | **18 (60.0%)** |
| low (1, 2) | 15 | 0 (0.0%) |
| high (5) | 15 | 1 (6.7%) |

The boundary is the definition of a good answer. Away from it the two graders agree almost perfectly; at it they disagree on 3 of every 5 cases.

**The judge is systematically more generous.** Higher than the cross-check on 29 items, lower on 3, roughly ten to one. That is a direction, which means the bias is correctable in principle and the headline would move toward the engine looking worse.

**By arm, disagreement does not concentrate in a way that reverses the layer ordering**, but it is not even either: A5 0%, A7 0%, A3 25%, A0 33%, A6 33%, A1a 31%, A4 50%, A1b 50%. The two highest are a 2-item cell and the arm already excluded for instability.

**What this does to the headline.** The 16.7% figure counts venues that cross a classification line a different grader would draw differently a third of the time, and would draw more strictly. **It should be read as the middle of a range whose width this study has not established.** Stating a point estimate without that is the same error as reporting a single-run benchmark score.

**Incidental, and worth one line for anyone building a grader:** the cross-check model rejects assistant-message prefill outright, which the judge's own call depends on. Two model tiers in the same family differ in a way that silently broke the first cross-check run until the error text was read.


### Finding 20, resolved 2026-10-01 by the human pass

**The judge stands. The cross-check was the outlier.** Thirty items, blind, graded by the author, joined back on the opaque key.

| Comparison | Exact | Within 1 | Classification flips |
|---|---|---|---|
| **judge vs human** | 19/30 (63%) | 28/30 (93%) | **4/30 (13%)** |
| cross-check vs human | 8/30 (27%) | 21/30 (70%) | 19/30 (63%) |
| judge vs cross-check | 10/30 (33%) | 22/30 (73%) | 19/30 (63%) |

**On the 19 cases where the two model graders disagreed, the human sided with the judge 17 times and with the cross-check twice.**

Means: judge 4.03, human 4.13, cross-check 3.10. **Direction is symmetric between judge and human**: judge higher on 5 items, human higher on 6, equal on 19. There is no judge inflation to correct. If anything the human was marginally more generous.

### What this corrects in my own earlier reporting

I wrote that the judge was "systematically more generous" and that the 16.7% figure "should be read as the middle of a range" that would move toward the engine looking worse. **Both halves were wrong**, and the error was in treating the cross-check as a reference rather than as a signal.

The cross-check was deliberately handicapped to break the correlated-error problem: a different model tier, a prompt written from the user's question rather than the engine's intent fields, and no access to the parsed intent or the engine's scores. **That made it a worse grader, not a more objective one.** It rated lower than the human on 21 of 30 items. Stripping a grader of context to make it independent also strips it of the information needed to grade well, and its disagreement is then not evidence that the better-informed grader is wrong.

The cross-check still did its job. It identified that there was a boundary problem and told us where to look. It was not competent to adjudicate it, and I treated it as though it were.

### What the headline figure can now claim

The classification the metric depends on agrees with a human on 87% of a stratified sample weighted toward the boundary, and the disagreements do not lean one way: the judge scored higher on 5 items and the human higher on 6. **So there is no evidence that roughly 16.7% is biased high, which is weaker than showing it is unbiased.** Thirty items cannot establish the absence of bias.

> **Added 2026-10-05.** This check graded lists, the same unit the judge grades, so it says nothing about whether a list score is a reasonable proxy for the venues in the list. The metric counts venues. See the unit-of-judgment limit in the piece.

The residual uncertainty is real and has two sources, both stateable:

**Sample size.** 4 disagreements in 30 is a 95% Wilson interval of 5% to 30%. The agreement rate is high and imprecisely measured.

**The scale is genuinely ambiguous at the boundary.** All 4 residual disagreements are boundary cases, and 2 are exactly 3-versus-4 calls. The author's own note while grading was that the 3-to-4 line was frequently vague and either answer would be defensible. That means part of the 13% is irreducible ambiguity in the criterion rather than error by either grader, and the true judge error rate is below 13%.

So the figure should be stated as approximately 16.7%, unbiased as far as a 30-item human check can establish, with residual uncertainty from a small sample and from a criterion that is genuinely fuzzy at exactly the line it turns on. **It should not be stated as a bare point estimate, and it should no longer be stated as a range whose width is unknown, because the human pass narrowed it.**

### The limitation this does and does not bound

It substantially narrows the correlated-error concern. If the judge were crediting its own upstream labels in a way a human would reject, that would show up as disagreement, and it largely does not.

It does not eliminate it. One rater, 30 items, and a rater who is also the system's author and therefore not blind to what the engine is supposed to do. A second independent human on the same sheet would be the next thing worth having, and it has not been run.

---

## 21. The check that passes reads the current state; the check that finds it reads every state

Recorded because it happened twice inside twenty minutes, at the very end of the study, in the act of preparing the study for publication.

Performer names had to come out of the repository before it had a remote, and because the freeze commits are the pre-registration evidence they are published too, so the names had to come out of history rather than out of the tip.

**First catch.** The list of files to rewrite was built by grepping the current working tree. It found five files. The rewrite ran over those five and the per-commit verification then found the name still present in a sixth, `FINDINGS.md`, in text that had been rewritten later for other reasons. **A check against the tip would have reported success.** The second pass ran over every file in every commit rather than over a list.

**Second catch, same shape, minutes later.** The development handoff was removed from the tip and reported as moved. It remained in five commits, and since history is what gets published, removing it from the tip accomplished nothing. It then had to come out of history as well.

Both are the same error as the ones this study spent weeks documenting. A targeted scan built from the present state confirms the present state, and then the thing it was looking for turns out to be somewhere the scan never looked. **It is the pattern the engine's abandoned intent labels followed for weeks, the pattern the judge's silent fallback followed, and the pattern the pooled base rate followed.** The difference is only that here the verification was already written, so the gap closed in minutes rather than in weeks.

The generalizable form, which is the one worth publishing: **when the artifact being checked has history, a check that reads only the current state is not a weaker version of the right check. It is a different check that cannot answer the question.**

## 22. The study's own headline was computed on the dataset the study says not to trust

The single-run capture figure, 47.0%, and the union series behind it were measured in M2 on name-keyed answer sets and carried unchecked into `FREEZE.md` section 1.4, the README and the draft. Recomputed on the final id-keyed runs the series is 8.47 to 15.28 and capture is 55.5%, though the first recomputation got that wrong too, for a different reason caught the same evening and recorded as finding 26.

Found by an independent audit of the draft, not by the pipeline. Nothing in the analysis code was wrong; the number was simply never recomputed after the identifier fix, because it lived in a document that was frozen and therefore felt settled. **A frozen document is a record of what was decided, not a guarantee that its numbers survived later fixes.** Recorded as amendment 5 rather than corrected in place.

## 23. The name-collision defect survived inside the study's own analysis code

`m8_analysis.py` builds the never-attempted exclusion set keyed on venue name. 99 venue ids collapse to 96 distinct names, so the published code reports 96 where the set holds 99. The figure it feeds moves nothing, because exactly 1 of the 186 good-answer pairs involves a never-attempted venue, so the defect is invisible in every output it touches.

Same class as the defect the study is about, in the code written to measure it, found while auditing the draft. **A fix applied to the system under study does not propagate to the instruments built to study it**, and nothing in the pipeline compares the two.

## 24. The published analysis code could not run from the location it was published in

`m8_analysis.py` resolved the catalog database as `Path(__file__).parents[2] / "data"`, which was correct while the file lived in the engine tree and silently wrong once it was copied into the study repo. It also read one absolute path under the author's home directory. Both were found by running it from the published repo for the first time during the audit.

The file had been exercised on every analysis pass, from inside the engine tree. **Publishing code is a different act from running it, and the published copy had never been executed as published.**

## 25. A pre-registered figure that does not reproduce

`FREEZE.md` section 3 states 2,302 CF-null venues of which 81 were never attempted. The reproducible figures on the frozen catalog are 2,245 CF-null, 2,178 attempted and declined, and 67 never attempted, with 99 never attempted across the whole queryable set.

The catalog is the size the freeze recorded and the attempt records are the same two files, so this is not data drift, and no predicate tried reproduces 2,302 or 81. The freeze is published with the discrepancy intact and the piece reports the reproducible figures with the predicate stated. **A pre-registered number nobody recomputed is indistinguishable from one that was never computed**, and replacing it with the right number would have destroyed the only evidence that anyone looked.

## 26. The headline was wrong a second time, from run order

After finding 22 corrected the headline from name-keyed to id-keyed data, the replacement series was computed by taking the ten runs in the order they sat in the directory and growing the union one run at a time. The first point was therefore whichever run happened to be first, which was 8.55 against a 10-run mean of 8.47. Averaged over every subset of a given size the series is 8.47, 10.44, 11.65, 12.51, 13.18, 13.72, 14.18, 14.59, 14.95, 15.28, and single-run capture is 55.5% rather than 56.0%.

The magnitude moved 0.5 points and the method was the error. **A union series built from one ordering of ten runs is a sample of orderings reported as the curve**, which is the same mistake as a single run reported as the engine, one level up and inside the finding that names it.

It survived an independent audit of the draft. It was caught by `specs/verify_published.py`, written that same evening to recompute every published figure from the published data, on its first run, whose result was committed at 20:44 on 2026-10-05, under an hour after the audit's last pass. The lesson is not that the audit failed. It is that **a number nobody can recompute gets checked by reading, and reading does not catch a method error that produces a plausible number.**

## 27. I drafted a statistical explanation for a self-inflicted loss

Writing up the limits, I drafted this: latency was instrumented and is not reported, because the arms ran against a shared host under randomized order and the between-run spread swamped the between-arm differences, so the numbers measure load rather than architecture.

That is a clean statistical account and it is not what happened. The real cause is that the study enabled prompt caching on the query interpretation system prompt, against the recommendation in its own cost analysis, which says in writing not to enable it because it modifies the system under study for a reason that is not strictly required to run it. Caching changes latency. So the existing wall-clock findings, an L3 ablation at 4.2x and content-native expansion at 2.4x, became non-comparable with the final runs, and the convergence finding became a floor rather than a measurement.

Caught by trying to verify the draft sentence and finding no measurement behind it.

**The two accounts are not the same kind of thing.** One says the measurement was defeated by a property of the world. The other says the study broke its own comparability by overriding a decision it had already reasoned through and written down. The second is accountable and the first is not, and **the failure mode worth naming is that the statistical version is the one that comes to hand first**, because it reads as rigor, requires no admission, and would have survived review.

Recorded alongside the other overstatements rather than in a separate category, because the mechanism is identical: a confident explanation produced where no measurement existed.

## 28. The headline metric cannot see 30% of the benchmark

The 186-pair good-answer denominator is drawn from 28 of the 40 benchmark queries. For the other 12, no venue appeared in a list scored 4 or 5 in a majority of the ten baseline runs, so they contribute nothing to the denominator and nothing to any percentage in the arm table. Five scored 2 or below in every run, one of them scoring 1 ten times out of ten. The remaining 7 scored well in a minority of runs and lost on the majority rule.

So every figure in the results table describes the subset of the benchmark the engine already answers well. **A recall-of-good-answers metric is blind to every query that has no good answers**, which is the 30% where an architecture change would matter most. It does not make the figures wrong. It bounds what they are about.

**The mechanism is composition, not error.** Section 1.7 fixed the metric as recall of good answers lost. Section 1.4 fixed the answer set as the majority-rule set over runs. Each is defensible alone and each passed its own review alone. Composed, they drop any query with no majority-good venue, and 12 of 40 land there.

**This is a failure class a freeze structurally cannot catch**, which matters because this study is partly an argument for pre-registration. A freeze locks each decision at the moment it is made, and that is where it is strongest: it is why two arms here were caught measuring the wrong thing before they ran. An interaction between two decisions is not a decision anyone makes, so there is no moment at which it gets written down and nothing for a freeze to lock. Pre-registration raises the cost of changing your mind. It does nothing about a consequence neither mind had.

Found by a script asserting that the denominator covered all 40 queries, which it does not.
