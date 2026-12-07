# Before the re-run: L1 caching, and M6.5 run against the existing data

*2026-09-28. Two items completed before spending on new runs. Ceiling raised to $110 engine and judge, treated as the last raise.*

---

## 1. L1 prompt caching

**Applied to the study copy only.** The product repo remains at `24926fd`, untouched.

`api/server.py`, the L1 call: `system=_INTENT_SYSTEM` becomes a single cached text block. Nothing else changed.

### Does it change L1 output

**Exact equality cannot be checked, and saying otherwise would be wrong.** The L1 call runs at the API default temperature of 1.0, so two identical calls disagree regardless of caching. Verification is therefore in two parts.

**The prompt is byte-identical.** 23,151 characters in both forms, asserted equal.

**Field distributions match.** 8 calls per condition on 3 queries, comparing `ranking_primary`, `entity_classes`, `neighborhood` and type-list length:

| Query | Field | Uncached | Cached |
|---|---|---|---|
| cocktail bars in soma | ranking_primary | type_match 8/8 | type_match 8/8 |
| | entity_classes | hospitality 8/8 | hospitality 8/8 |
| | neighborhood | SOMA 8/8 | SOMA 8/8 |
| quiet cafe to work from in the mission | ranking_primary | attribute 8/8 | attribute 8/8 |
| | neighborhood | Mission 8/8 | Mission 8/8 |
| hiking trails near sf | entity_classes | activity 8/8 | activity 8/8 |

**11 of 12 query-field cells share the same modal value.** The single disagreement is type-list length on the cafe query, 2 modal uncached against 3 modal cached, on splits of 5-3 and 3-5. That field is bimodal in both conditions and the difference is one call out of eight. It is sampling noise at this n, not evidence of a behaviour change, and a larger n would be needed to say anything stronger than that.

### The consequence, stated rather than buried

**Caching changes latency, so the re-run's wall clock is not comparable with M7's.** Measured L1 latency under caching is 4,333ms mean. The two latency findings, L3 ablation at 4.2x and CNS-4 at 2.4x, stay attributed to M7 at its commit and **cannot be re-confirmed on the re-run**. They remain findings measured at a stated configuration, which is what `PORTFOLIO_DURABLE.md` section 9 asks for, but they do not get a second measurement. This was the cost I flagged against caching, and it is being paid.

### Revised cost

Measured over 40 sequential L1 calls matching a real run's pattern: **1 cache write, 39 cache reads**.

| | Uncached | Cached |
|---|---|---|
| L1 per query | $0.00953 | **$0.00360** |
| L1 per run of 40 | $0.381 | **$0.1439** |
| **full per-query, all four calls** | $0.01474 | **$0.00881** |
| **per run of 40** | $0.5895 | **$0.3523** |

**40.2% reduction per run.**

### Option C revised

| | Runs | Cost |
|---|---|---|
| A0, A1a, A1b at 10 runs | 30 | $10.57 |
| A3, A4, A6, A7 at 5 runs | 20 | $7.05 |
| A5 at 5 runs, no L1 call | 5 | $1.04 |
| A2 at 5 runs | 5 | $3.86 |
| **Option C total** | **60** | **$22.52** (was $34.38) |
| Cumulative engine and judge | | **$63.50** against the $110 ceiling |

The caching saved $11.86 on this re-run and leaves $46.50 of headroom under the raised ceiling.

---

## 2. M6.5 assertions, run against the existing M7 data

`scripts/study/m65_assertions.py`. Run before spending on new runs, as instructed. **2 of 5 pass.**

| | Assertion | Result |
|---|---|---|
| A1 | every emitted identifier resolves to exactly one catalog row | **FAIL** 1,086 / 8,509 (12.8%) resolve to other than one row |
| A2 | no two entries in one result set share an identifier | **FAIL** 117 / 1,777 result sets (6.58%) |
| A3 | never-attempted exclusion set is non-empty | PASS 99 by id, 96 by name |
| A4 | split size used equals the split size the threshold was calibrated at | **FAIL** all 9 arms measurable only at 2-vs-2 against a 5-vs-5 calibration |
| A5 | no arm is a no-op against A0 | PASS none identical |

**The three failures are three of the defects already found**, which is the point: A1 is the name collision, A4 is the stability-gate specification error, and A2 is the in-set collapse. A3 is the `extracts/` silent skip, now passing because it was fixed. A5 is the A3-no-op class, now passing because A3 was corrected.

### What else they surfaced

A1 was written to catch collisions. Splitting its failures by cause found **two defects the study had not found**, both in the analysis path, both invisible to every check run before now.

**Venue names are truncated at 33 characters.** `scripts/eval_v27.py:508` is `name = (v.get("name") or "?")[:33]`. **144 of 5,751 queryable venues (2.5%) have longer names** and are therefore systematically unmatchable. `San Francisco Museum of Modern Art` arrives as `San Francisco Museum of Modern Ar`. The bias has a direction: it removes libraries, botanic gardens, national historical sites and full-name restaurants.

**Events were being counted as venues.** The most frequent unresolvable identifier was `<comedian name>: <show title>` at 110 occurrences, which is an `event_name` in the `events` table. Of 7,717 emitted identifiers, **555 (7.2%) are not in `venue_profiles` at all** and the bulk are event titles: `Stern Grove Festival`, `Lindy in the Park`, `House Of Sundays`, `San Francisco Giants vs. Los Angeles`. The frozen metric is about venues, so events were inflating answer-set sizes and diluting every overlap figure in the provisional table.

Full breakdown of the identifier problem, which is three defects rather than one:

| Cause | Share of 7,717 emitted identifiers |
|---|---|
| ambiguous, name maps to more than one venue | 404 (5.2%) |
| unresolvable, mostly event titles | 555 (7.2%) |
| truncated at 33 characters | within the unresolvable count; 2.5% of the catalog exposed |

### What this changes for the re-run

Emitting `conflated_id` fixes the collision and the truncation, because an id is neither ambiguous nor truncated. **Events need a decision that the freeze does not contain**: their identifiers will resolve, but they are not venues, and `FREEZE.md` 1.7 defines the metric over venues.

Three options, and this one is genuinely open:

1. **Exclude events from the metric.** Cleanest reading of 1.7. Loses whatever the event-bearing queries were measuring, and 7 of the 40 queries are event or timing queries.
2. **Count events as reachable items alongside venues.** Keeps all 40 queries in scope, but the metric stops being "recall of good venues" and becomes "recall of good results", which is a different claim from the one the freeze makes.
3. **Report the metric both ways**, as was done for the 81 never-attempted venues, where the same reasoning applied and the difference turned out to be under a point.

Option 3 is consistent with a ruling already made on an almost identical question, and it costs nothing extra because both figures come from one run. **It needs an amendment either way, since 1.7 currently says venues and does not say what happens to the events the harness returns.**

I have not started the re-run. It is waiting on that decision, because the answer determines what `m8_analysis.py` counts and there is no point spending $22.52 to produce a table that has to be recomputed.
