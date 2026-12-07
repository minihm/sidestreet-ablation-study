# M4 halt: the strict arm leaks, and the leak post-dates the design it restores

*2026-09-25. Arm A1 built and verified at `place_intel_recon_studycopy` `344f3e7`. Halting to report rather than resolving, per `PIECE_STARTUP.md` section 2. No amendment made to `FREEZE.md` and none will be without a ruling.*

## What was built, and it is correct as far as it goes

The 8 CF predicates from `b0bc49e` restored verbatim, a `context` parameter reintroduced to `search_venues()` and `search_venues_expanded()`, contexts supplied per query from the frozen table, and the whole thing behind `STRICT_ARM=1` so the baseline is untouched.

**Verified at the SQL layer, which is deterministic**, against what the frozen construction predicts. Baseline pool 4,404 after today's chain and East Bay exclusions:

| Context | Pool | Excluded | Predicted |
|---|---|---|---|
| local_discover | 2,693 | **38.9%** | ~39% |
| weather_pivot_indoor | 2,627 | **40.3%** | ~41% |
| family_friendly | 2,130 | **51.6%** | ~58% of the 5,751 pool, same set, different denominator |
| date_escalation | 4,404 | 0% | 0%, ungated |
| solo_work | 4,404 | 0% | 0%, ungated |
| solo_grounding | 4,404 | 0% | 0%, ungated |
| date_early | 4,404 | 0% | 0% unless `upscale_boost` |
| date_early + upscale_boost | 1,916 | 56.5% | gate applies |

**Stop condition 1 is clear.** The `activity_mix` branch cannot fire: the frozen table contains no `activity_mix` entry, because the `b0bc49e` prompt cannot emit one.

## What halts it

**Stop condition 2 has effectively fired.** The SQL gate does what the construction predicts. The arm end to end does not, because a later code path re-admits venues the gate excluded.

Measured across all 19 gated queries in the frozen table, at the engine level where the only nondeterminism is removed:

- **457 venues returned**
- **72 of them, 15.8%, fail the CF gate they were supposedly filtered by**
- **19 of 19 gated queries leak.** Not a tail case.

Isolated to a single path by direct test:

| Call | n | CF-null returned |
|---|---|---|
| `search_venues`, semantic off | 25 | **0** |
| `search_venues`, semantic on | 25 | **3** |
| `search_venues_expanded`, semantic off | 35 | **0** |
| `search_venues_expanded`, semantic on | 38 | **4** |

The path is **CNS-4 content-native pool expansion** at `query_engine.py:909`, gated by `if query_vec and cu_embeddings:`. Its own comment states the intent plainly: it scans content-unit embeddings for venues "that didn't make the SQL pool (low CF, no structured category, skeleton entry)" and injects them "before L3 scoring so they compete on equal terms." It is designed to route around exactly the kind of exclusion A1 applies.

## Why this is a halt and not a bug to fix

**CNS-4 did not exist at `b0bc49e`.** It was introduced in `df14bbef`, the very next commit, which is also the commit that first cut the CF gates from 8 to 5. The mechanism that defeats the strict filter arrived in the same change that began dismantling it.

So arm A1 as built is a hybrid that never shipped: the July 13 filter running on an engine that has a September bypass around it. It measures what the pre-reversal filter would exclude *on today's engine*, which is a different and weaker claim than what the pre-reversal design excluded. The study's headline metric is recall of good answers lost under strictness, and a 15.8% leak in the arm's own exclusion goes directly into that number.

The freeze wrote A1's build principle as "appending rather than replacing, so the CF gating is the ONLY difference from the baseline arm." That principle is what produced the leak. It is not obviously the wrong principle, which is why this is a ruling rather than a correction.

## Options

**Option 1: disable CNS-4 inside A1.** Faithful to `b0bc49e`, where the bypass did not exist. A1 then differs from A0 in two ways, CF gate plus no content-native expansion, so the contrast is no longer a clean single-variable ablation. Buildable: CNS-4 is one contiguous block behind one condition. Note this is not in tension with the pre-freeze finding that content-native expansion is not independently separable; that finding was about offering it as a standalone arm via configuration, not about skipping the block inside another arm.

**Option 2: keep CNS-4, report the leak.** A1 stays a clean single-variable contrast against A0. The piece then reports that the reconstructed strict filter leaks 15.8% of returned venues through a path introduced one commit later, and the metric is explicitly "what this filter would exclude on today's engine." Honest, cheaper, and arguably the more interesting framing, since the leak is itself evidence about how the architecture evolved away from strictness.

**Option 3: run both, A1a leaky and A1b faithful.** The difference between them measures how much content-native expansion rescues from a strict filter, which is squarely the piece's question about what each layer buys. Costs one extra arm and **requires an explicit amendment to `FREEZE.md` section 1.1**, which currently says no arm is added after the freeze commit.

## Recommendation

**Option 3, with the amendment made explicitly and dated.**

The reasoning is that the A1a versus A1b difference is not overhead, it is a measurement the study wants anyway. The piece asks what each retrieval layer buys. This pairing answers it for content-native expansion in the one setting where the answer is sharpest: against a filter built to exclude precisely the venues it rescues. Option 2 alone reports the leak as a caveat; Option 3 converts the same fact into a result.

The cost is one arm, five runs, roughly $0.43 judge-side, well inside the $40 ceiling and the $6 per-arm halt.

If the extra arm is refused, **Option 2 over Option 1**, because a clean single-variable contrast plus an honestly reported leak is worth more than a faithful restoration whose contrast is confounded, and because Option 1's confound would have to be caveated in the piece anyway.

## What is not affected

The other six arms are untouched. A0, A2, A3, A4, A5, A6 and A7 do not depend on this ruling. M5 and M6 can proceed in parallel with it.
