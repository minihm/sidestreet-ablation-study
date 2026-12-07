# M3: the freeze

*Piece two, Travel Intel layered ablation. Written 2026-09-25. This file and the commit that carries it are the pre-registration; the commit timestamp does that work at no cost, per `PORTFOLIO_DURABLE.md` section 5.*

**System under study:** `place_intel_recon` at `24926fd`, unmodified and untouched throughout.
**Study engine:** `place_intel_recon_studycopy` at `c3f0921`, branch `study/judge-fix`, a clone of `24926fd` carrying only the judge fix and the cluster ablation flag.
**Study repo:** this repo.

After this commit the items in section 1 are fixed. Modules may still change how they are built, what gets logged, how the export works and how results are presented. They cannot change what counts as a hit.

---

## 1. Frozen items

### 1.1 The arm set

Seven arms. No arm is added after this commit, and an arm that cannot be built is dropped and reported rather than replaced.

| # | Arm | Definition |
|---|---|---|
| A0 | Full current architecture | Baseline. `studycopy` at `c3f0921`, no flags. |
| A1 | Strict filter-on-label | The 8 CF predicates restored verbatim from `b0bc49e`, a `context` parameter reintroduced to `search_venues()`, contexts supplied from the frozen table in section 1.2. |
| A2 | Structured-index single pass | One model call over the 70,003-token structured index. Reported as a floor, never as a head-to-head. |
| A3 | Ablate SQL hard filter | `base_filters` at `query_engine.py:562` reduced to `is_queryable = TRUE`. |
| A4 | Ablate semantic | `semantic_query=None`. Subsumes content-native pool expansion, which is nested inside the same gate and is not independently separable. |
| A5 | Ablate L1 | Raw query passthrough. Structured L1 outputs nulled, `semantic_query = req.query` retained, which production already does at `server.py:4696`. |
| A6 | Ablate L3 | L3 scoring block skipped; `r["score"]` left at the SQL quality value already assigned at `query_engine.py:740` and captured at 1178. Ordering becomes the SQL quality order. |
| A7 | Ablate cluster layer | `ABLATE_CLUSTER=1`. Both sites: the 1.15x boost in `_cluster_boost_ids` and the emergent membership scoring in `_get_source_counts`. |

That is eight rows because A0 is the baseline; seven are ablation or comparison arms.

**Dropped before the freeze, and not eligible to return:**

- *Ablate L3 multipliers only.* The score assembly at `query_engine.py:1580` is `raw x ten multipliers`, where `raw` is one of roughly 18 branch-specific blends. Removing only the multipliers leaves the full blend, which is a partially applied version of the same ranking and tests nothing.
- *Ablate content-native expansion.* Nested inside the semantic gate at `query_engine.py:909`. Not independently separable without a code change to the path every arm shares.

### 1.2 The strict arm's context assignment

**The frozen item is the resolved table at `specs/frozen_context_table.json`, not the procedure that produced it.**

Produced by running the `b0bc49e` `_INTENT_SYSTEM` literal (`api/server.py:175`, 28,181 chars) over the 40 queries with that commit's exact call shape, clock fixed at **Friday 2026-09-25 19:00 PT, label `evening`**, modal over **7 passes**.

The procedure is not frozen because it is nondeterministic: 7 of 40 queries received more than one context across the 7 passes, and 4 straddle the gated/ungated boundary ([39] p(gated)=0.43, [21] 0.29, [11] 0.71, [40] 0.86). Freezing the procedure would re-roll the independent variable on every arm run.

Distribution: local_discover 18, date_early 11, date_escalation 7, solo_work 2, family_friendly 1, solo_grounding 1. **30 of 40 land on a CF-gated branch.** The 10 that do not receive the broad gate, `is_queryable = TRUE`, which is what `b0bc49e`'s `else` branch did.

`activity_mix` is not in the table and cannot be: 0 emissions in 280 calls, and the string does not appear in the prompt.

### 1.3 What counts as a good answer

- **Judge:** `claude-haiku-4-5-20251001`, the L4b path, at `studycopy` `c3f0921`.
- **Threshold:** an answer is good at L4b quality **4 or 5**. A 3 is not good. This is set here rather than inherited because the pre-fix instrument could not distinguish a real 3 from a failure.
- **Unscored queries are never counted as good and never dropped from the denominator.** They are reported as a covariate; see 1.6.
- **Instrument change applied to every arm including the baseline:** `score=` is stripped from the judge prompt at `server.py:590`. The score is engine-internal, it does not inform the question the judge is asked, and the arms otherwise put different numeric ranges into the same prompt slot (A0 measured 0.405 to 1.289, median 0.778; A6's SQL score is bounded at 0.80 by construction).

### 1.4 The answer set, and R

- **An arm's answer set for a query is the majority-rule set over R runs:** a venue is in the set if it appears in more than half of that arm's runs.
- **R = 5.**
- The union over runs is explicitly **not** the answer set. It does not converge: mean union size per query ran 4.75, 6.10, 6.83, 7.28, 8.12, 8.62, 9.00, 9.25, 10.03, 10.10 across ten runs, and a single run captures 47.0% of the ten-run reachable set.

**R = 5 is chosen on margin, not on a measured reproducibility gain, and the brief says so.** The observed split-half curve plateaus at R = 3 and is non-monotonic after it:

| R per side | Mean J | Median J |
|---|---|---|
| 2 | 0.603 | 0.667 |
| 3 | 0.746 | 1.000 |
| 4 | 0.727 | 0.800 |
| 5 | 0.768 | 1.000 |

R = 3 is the knee and reaches the same median. R = 5 buys 0.022 of mean Jaccard. What makes R = 5 defensible rather than indulgent is that cost does not constrain the choice, which is the condition `PORTFOLIO_DURABLE.md` section 3 requires before n is treated as anything other than the last thing cut.

### 1.5 The stability threshold, frozen with the measurement that produced it

**Every arm reports split-half Jaccard of its majority-rule answer set. The threshold is mean at or above 0.70 and median at or above 0.90, at R = 5.**

Frozen together with the table in 1.4 so a reader can see the threshold was derived from the observed curve rather than chosen to be clearable. **The post-fix baseline clears it at R = 3, 4 and 5, and measured 0.768 mean at R = 5, so the baseline is not scraping its own bar.**

**M8 refuses to compare any arm that fails the threshold.**

**A failing arm is a result, not a failed measurement.** Recorded explicitly so a later session does not read it as an error to retry. An ablation that degrades answer-set stability below the threshold at which comparison is meaningful has established something about that layer: the layer was contributing determinism. That goes in the piece as a finding about the layer, with its split-half figure, not as a gap in the results table.

### 1.6 Unscored queries are an arm-level covariate

The judge has two independent failure paths. Truncation is fixed by the cap. **The 6.0-second collection timeout at `server.py:5175` is load-dependent, distinct, and unaffected by the fix**, so it will recur.

Unscored counts are reported alongside every arm and are never absorbed into noise, so an arm that times out more than another is visible as a difference between arms rather than as missing data.

### 1.7 The metric

**Of the venues the judge grades 4 or 5 under A0, the share unreachable under the arm.** Recall of good answers lost.

Reported **both with and without** the 81 never-attempted venues, per the ruling on D. Those 81 are 1.4% of the queryable pool and are named by category in the body: 58 gyms and fitness centers, 11 libraries, 5 yoga studios, and a handful of climbing, pilates, live-music and coworking entries.

Crossed against review count, content-unit count and cluster membership depth, to test whether loss concentrates in low-coverage venues.

### 1.8 Pairing

**Paired per query, not a difference of pass counts.** The variance is concentrated: across six pre-fix runs five queries carried all the movement and 35 never moved, so an aggregate difference of two can be produced entirely by the noisy five.

### 1.9 The analysis code

Frozen at this commit. Changes after it are amendments with dated notes, never silent edits.

### 1.10 Stopping rules

- Any module hits its own stop condition in `DESIGN_INPUTS.md`.
- **Engine and judge spend:** total ceiling **$40**; **per-arm halt at $6**.
- **Inference spend:** per-module budgets in section 2; **a module exceeding its budget by 1.5x halts and reports**.
- **M8:** arm differences inside the noise band are a publishable null and a halt to writing, not a reason to add runs or arms.

---

## 2. Budgets, both halves

Per the standing rule in `COST_ACCOUNTING.md` (piece one's study repo, not published here): every cost figure states both halves or says which half it is.

### 2.1 Engine and judge

**Ceiling $40 total. Per-arm halt at $6.**

Not binding on expected spend, which is the point. Eight arms at R = 5 is 40 arm-runs at roughly $0.0863 judge-side, about $3.45, plus the three other per-query Haiku calls that are not instrumented. The ceiling exists to catch an arm behaving pathologically, which is what the per-arm halt is for.

### 2.2 Inference, in weighted tokens

Budgeted in weighted tokens rather than dollars so the numbers do not silently change meaning when the calibration is re-derived. Calibration is $1.287 per weighted megatoken, derived from piece one's module 0 and labeled derived, not a published rate.

**Measured, this piece to date:** probes plus M0, M1, M2 and all design work came to **11.24M weighted tokens over 250 messages, about $14.46**. Composition: cache read 49.7%, cache write 39.5%, output 10.8%. Average cache read per message 223,246 tokens, against piece one's 340,203.

Budgets below are set from that observed rate rather than from piece one's analogues, and are deliberately not padded.

| module | engine | inference | basis |
|---|---|---|---|
| M3 freeze | 0 | 4M | assembly, little debugging, most of it already written |
| M4 strict arm | ~$1 | 12M | build and debug; reintroduces a removed parameter |
| M5 structured-index arm | ~$4 | 8M | new call path and prompt, one shot per query |
| M6 remaining ablation arms | ~$1 | 15M | four arms, each a change inside a large function |
| M7 run all arms | ~$5 | 5M | mostly waiting on the engine |
| M8 analysis | 0 | 10M | analysis code and iteration |
| M9 write-up | 0 | 12M | prose and chart iteration |
| **remaining total** | **~$11** | **66M** | about $85 calibrated |

**Stated plainly so the $40 is not mistaken for the study's cost:** inference is the larger half, as `COST_ACCOUNTING.md` predicts, and projected total for the remaining work is about **$96 across both halves**, against **$14.46 already spent**. That is inside the standing constraint that a portfolio piece must not run into hundreds of dollars, and it is not comfortably inside it. If M4 or M6 overruns, the lever is fewer arms at R = 5, never a smaller R.

### 2.3 The procedural rule that protects the cost figures

**Arm runs get the API to themselves, and wall clock is not a valid cost input when anything else is running.** This session produced the counterexample: three of ten M2 runs overlapped its own reconstruction calls and recorded 2656s, 1386s and 667s against a 416s median, and the one run that lost a query to judge timeouts was among them.

---

## 3. Limits stated in advance

Carried into the piece rather than discovered in review.

**Correlated error.** The judge is `claude-haiku-4-5-20251001`. So is the L1 parse, the evaluator, the venue-reasons pass, and `extract_atmosphere.py`, which produced the CF labels A1 filters on. Not the same family. The same model ID including snapshot date. The judge grades retrieval over labels it produced, against an intent it parsed. A stratified human spot-check on disagreements bounds it, and the limit goes in the body.

**A1 reproduces rules, not the original model's behavior.** The `b0bc49e` prompt is byte-identical. The model executing it is not the model that executed it in July 2026. The substitute is the same model already present at every other stage, which is the strongest thing that can be said and is not the same as saying nothing changed.

**A2 is a floor, and the infeasibility is the result.** The corpus the layered engine retrieves on is 4,682,278 tokens against a 200,000-token window, 23.4x over. A single pass on the representation the engine actually uses cannot be run at any price on any current model. A2 runs on the largest representation that fits.

**A5 is bounded at roughly 90 candidates**, 60 by generic SQL quality plus up to 30 injected by content-native expansion, capped at `query_engine.py:919`. It is not dense retrieval over the 5,751-venue corpus and must not be described as such.

**A1's exclusion set is scoped to venues the extractor evaluated.** 2,221 of 2,302 CF-null venues were attempted and declined under the documented rule in `build_venue_profiles.py`'s `vc()`, which writes NULL below 0.3 confidence. 81 were never attempted.

**One of A1's five gate branches never ran.** `_activity_mix` is unreachable from the search path at `b0bc49e`: not in the L1 enum, produced by no routing rule or guard, surviving only in two lookup tables. In a piece about that architecture's reversal, part of what the strict design did was never running.

**Every pre-fix L4b figure carries the judge defect**, including the 59 stored runs under `scripts/eval/runs/` and this study's own six-run pre-fix baseline. They are a floor on the judge's failure rate, not a measurement of answer quality.

---

## 4. Amendment rule

An input to this pre-registration changes only by an amendment appended to this file with a date and a reason. Never a silent edit. Sections 1.1 through 1.10 are the frozen set.

---

## Amendments

### 2026-09-25, amendment 1: A1 splits into A1a and A1b

**Changes section 1.1, which said no arm is added after the freeze commit.** Made explicitly and dated, per section 4.

**Reason.** M4 built A1 to the frozen definition and found the arm leaks. Across all 19 gated queries, 72 of 457 returned venues (15.8%) fail the CF gate they were filtered by, and 19 of 19 gated queries leak. Isolated to CNS-4 content-native pool expansion at `query_engine.py:972`, which injects venues that "didn't make the SQL pool (low CF, no structured category, skeleton entry)" so they "compete on equal terms". It is built to route around exactly this exclusion.

CNS-4 did not exist at `b0bc49e`. It arrived in `df14bbef`, the next commit, which is also the commit that first cut the CF gates from 8 to 5. The frozen A1 is therefore a hybrid that never shipped. Full working in `M4_HALT.md`.

**The change.**

| Arm | Definition | Flags |
|---|---|---|
| A1a | Strict filter as frozen. CF gate applied, CNS-4 left on. A clean single-variable contrast against A0. | `STRICT_ARM=1` |
| A1b | Faithful restoration. CF gate applied, CNS-4 skipped, since it post-dates the design being restored. | `STRICT_ARM=1 STRICT_ARM_NO_CNS=1` |

Verified at the engine level, deterministic, same 19 gated queries:

| Arm | Returned | Bypassing the gate |
|---|---|---|
| A1a | 457 | **72 (15.8%)** |
| A1b | 472 | **0 (0.0%)** |

A1b returns more venues, not fewer, because without CNS-4 injections the SQL pool fills those slots with venues that pass the gate.

**Why an extra arm rather than a caveat.** The A1a versus A1b difference measures what content-native expansion buys against a filter built to exclude precisely the venues it rescues. The piece asks what each retrieval layer buys, so this pairing is a result rather than overhead. Reported as such in M9, not as a footnote on A1.

**What this does not change.** Nothing else in section 1. The metric, the threshold, R, the pairing plan, the judge definition and the frozen context table are untouched. Arm count goes from 8 to 9, adding 5 runs at roughly $0.43 judge-side, inside the $40 ceiling and the $6 per-arm halt.

### 2026-09-25, amendment 2: A3's definition was too narrow to be an ablation

**Changes section 1.1's definition of A3.** Dated and recorded rather than silently reinterpreted.

**Reason.** A3 was frozen as "`base_filters` at `query_engine.py:562` reduced to `is_queryable = TRUE`". Built exactly as written, it changed nothing: 0 of 4 test queries moved, Jaccard 1.00 against A0.

The line-562 initialiser holds only `is_queryable` and a chain-name exclusion. **Twenty-three further constraints are appended after it**: entity_type, neighborhood, the East Bay exclusion, map bbox, michelin stars, late-night, budget, requires_bar, category exclusions and the rest. Reducing only the initialiser removes the chain-name list and nothing else.

Running A3 as frozen would have produced "ablating the SQL hard filter changes nothing", which is false, and it would have been reported as a result.

**The change.** A3 reduces the **final** filter list at `query_engine.py:861`, where `filters = list(base_filters)` is built, so the 23 later appends are discarded too. That is what "ablate the SQL hard filter" means.

Verified, deterministic engine layer, on queries that actually carry SQL constraints:

| Query | A0 | A3 | Jaccard |
|---|---|---|---|
| ramen places mission | 19 | 12 | 0.35 |
| cocktail bars in soma | 10 | 10 | **0.00** |
| museums in sf | 20 | 20 | 0.90 |
| michelin dinner | 23 | 22 | 0.88 |

The effect scales with how constrained the query is, which is the expected shape.

**Note for M9.** The first version of this arm is itself worth a sentence in the piece. A plausible-looking ablation that removes one named line can be a no-op, and the only reason it was caught is that every arm was verified by output before being run rather than after.

### 2026-09-25, amendment 3: A2 name resolution rule

**Adds to section 1.7.** The freeze did not say how A2's free-text venue names map to catalog venues, which is a gap rather than a contradiction. Recorded here so the rule is fixed before the arm is scored.

**Measured on the first full 40-query A2 run**, 182 names returned:

| | n | share |
|---|---|---|
| exact catalog match | 156 | 85.7% |
| full index line echoed back | 20 | 11.0% |
| not in the catalog at all | 6 | 3.3% |

**The rule.** Exact match is kept. A name that is a full index line (`NAME \| TYPE \| NEIGHBORHOOD \| RATING (N)`) is split at the first delimiter and re-checked, which recovers the 11.0%. Anything still unmatched is **dropped and counted**, reported as a per-arm covariate, never silently absorbed. That is the same treatment section 1.6 gives unscored queries, for the same reason.

**The 3.3% is a finding about the arm, not noise to clean up.** The invented names were `Cafe Trieste`, `The Saloon`, `The Slanted Door`, `Vespertine`, `Golden Gate Park` and `Tartine Bakery & Cafe`. The last is a name-variant of a real catalog entry (`Tartine Bakery`), so genuine invention is at or below 3.3%. A single pass handed the entire catalog still returns venues that are not in it, at a low but nonzero rate, and that goes in the piece as a property of the floor arm.

**Cost, measured rather than projected:** one full 40-query A2 run is **$0.5285** (5.15M cache-read tokens, zero cache writes on a warm prefix). Five runs is about $2.64, inside the $6 per-arm halt.

### 2026-09-28, amendment 4: events, and the primary/secondary split

**Changes section 1.7.** It defined the metric over venues and did not say what happens to the event records the harness returns.

**The primary figure is venues only**, matching 1.7 as written: items carrying a `conflated_id` that resolves in `venue_profiles`.

**The secondary figure additionally counts event records, with the count stated** per arm and per query.

**If the two diverge materially that is a result, not a reporting choice.** Seven of the 40 queries are event or timing queries, and the engine returns a class of result the frozen metric does not measure. That gets named in the piece rather than absorbed.

### What the event records actually are

Established while building the fix, and worse than first described:

- The `events` array in the response is **always empty** on this path. The engine does not use it.
- Event records arrive **inside `results`**, with `conflated_id = None` and no `google_primary_type`.
- **On event queries they are the majority.** Measured on the pilot: `live music tonight` 15 of 20 results, `what to do in sf this weekend` 14 of 19, `comedy shows sf this weekend` 4 of 16, `free events sf` 4 of 9, `cocktail bars in soma` 0 of 5.

So the provisional M8 table was diluted by up to 75% on the affected queries, not marginally.

### Two consequences to state

**The secondary figure is weaker than the primary.** Event records have no stable identifier, only a name, so the secondary figure carries the name-collision risk that ids remove from the primary. Their names are at least untruncated, since the id line emits full names.

**Event records duplicate within a result set**, for example `<comedian name A> ; <comedian name A>` and `<comedian name B> ; <comedian name B>` in one pilot query. The in-set duplication defect is not confined to venues.

### Instrumentation added

`scripts/eval_v27.py` now emits two machine-readable lines per query:

- `@VIDS` the resolvable venue ids, unambiguous and untruncated
- `@NOID n=<k> of <total> | <names>` the entries with no id, **counted and named, never dropped**

The first version of that line filtered empty ids out, which would have made every event record vanish with no count. That is the same silent-skip defect this study is about, written into the fix for it, and caught only because the pilot printed an `@EIDS` line that was empty when it should not have been.

### 2026-10-05, amendment 5: section 1.4's convergence figures were computed on the defective identifier

**Changes nothing in sections 1.1 through 1.10. Section 1.4 is left exactly as written.** This amendment records that two figures inside it are wrong and what they are, per section 4, which forbids silent edits.

**Reason.** Section 1.4 reports the union-size series as 4.75, 6.10, 6.83, 7.28, 8.12, 8.62, 9.00, 9.25, 10.03, 10.10 and single-run capture as 47.0%. Those were measured in M2, before the identifier fix, on answer sets keyed on venue name. The name-collision and truncation findings establish that name-keyed sets collapse distinct venues and must not be read as approximately right. The series is subject to exactly that defect.

**Recomputed on the final id-keyed runs**, same 40 queries, same arm, same majority rule:

| | series | single-run capture |
|---|---|---|
| section 1.4, name-keyed | 4.75 to 10.10 | 47.0% |
| recomputed, id-keyed, runs in directory order | 8.55 to 15.28 | 56.0% |
| recomputed, id-keyed, averaged over all subsets | **8.47 to 15.28** | **55.5%** |

The direction holds and the magnitude moves 9 points. Both versions support what 1.4 uses the series for, which is that the union does not converge and is therefore not the answer set, so no frozen decision rests on the wrong figure. **The threshold in 1.5 is unaffected**: it was calibrated on split-half Jaccard of the majority-rule set, not on the union series, and the majority rule is what 1.4 fixed as the answer set.

**The middle row of that table was itself wrong, and is kept for the same reason this amendment exists.** Growing the union one run at a time in directory order makes the first point whichever run happened to be first. The bottom row averages over every subset of a given size and does not depend on order. See finding 26.

**The amendment exists because the figure was published in the piece before it was checked.** It was carried from 1.4 into the draft as the headline, where it stood as the study's most-quoted number for the length of one draft, in a piece whose own central finding is that a measurement on a defective identifier should not be trusted to be close.
