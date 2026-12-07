# M8: provisional results, and two halts

*2026-09-25. M7 completed all 45 runs clean, exit 0, 9 arms at R=5, order-randomized under seed 20260925. Results below are **provisional**: two problems block declaring them final, one of them a defect in the freeze and one in my own analysis code. Both are reported rather than resolved.*

---

## Halt 1: the stability gate is not evaluable at R = 5

`FREEZE.md` section 1.5 requires every arm to clear split-half Jaccard of mean at or above 0.70 and median at or above 0.90 **at R = 5**.

**Split-half at 5 runs per side needs 10 runs per arm. M7 ran 5.** With 5 runs the largest available split is 2 against 2, and the gate as written cannot be tested.

The numbers confirm the diagnosis rather than a regression. A0 measures 0.614 mean at 2-vs-2 here, and M2's own curve recorded R = 2 at 0.603 on 10 runs. The baseline is behaving exactly as M2 measured; the threshold is simply being asked of a narrower split than the one it was calibrated on.

Applying the 5-vs-5 bar to a 2-vs-2 figure would have excluded 7 of 9 arms including the baseline, and would have reported "the full current architecture is too unstable to compare against itself", which is false.

| Arm | Runs | Mean J | Median J | Split actually measured |
|---|---|---|---|---|
| A0 | 5 | 0.614 | 0.600 | 2-vs-2 |
| A1a | 5 | 0.626 | 0.800 | 2-vs-2 |
| A1b | 5 | 0.635 | 0.667 | 2-vs-2 |
| A2 | 5 | 0.555 | 0.600 | 2-vs-2 |
| A3 | 5 | 0.588 | 0.600 | 2-vs-2 |
| A4 | 5 | 0.540 | 0.500 | 2-vs-2 |
| A5 | 5 | **0.958** | **1.000** | 2-vs-2 |
| A6 | 5 | 0.722 | 0.900 | 2-vs-2 |
| A7 | 5 | 0.654 | 0.800 | 2-vs-2 |

**A5 is the warning inside this table.** It scores 0.958 mean, the most stable arm by a wide margin, and it is also the worst arm by every quality measure: 6 of 40 overall pass, L4b mean 2.4 against the baseline's 4.0, and 80.2% of the baseline's good answers unreachable. It is stable because it is degenerate. **A stability gate rewards an arm that reliably returns the same poor results, so the gate is a precondition for comparison and never evidence of quality.** That belongs in the piece regardless of how the halt resolves.

### Options

1. **Run 5 more runs per arm.** 45 further runs, about 5.6 hours, enables the 5-vs-5 test the freeze specifies against the bar it was calibrated on. Changes nothing in the freeze.
2. **Amend the threshold to the split the design affords.** M2's measured 2-vs-2 value for the post-fix baseline was 0.603, so the analogue of a 0.70 bar at 5-vs-5 is roughly 0.55 at 2-vs-2. Cheap, but recalibrating a bar after seeing the arms is exactly the move the freeze exists to prevent.
3. **Change the statistic to mean pairwise Jaccard over the 5 runs**, which is computable from what exists. M2 measured the post-fix baseline at 0.647 on that statistic.

Option 1 is the only one that does not weaken the pre-registration. Option 2 is the one the freeze was written to forbid.

## Halt 2: the analysis matches venues by name, and names collide

My own defect, not the freeze's. The harness prints venue names and not ids, so every set operation in M8 is on names.

- **13.4% of queryable venues share a name with another venue** (5,751 venues, 5,210 distinct names, 768 venues in a collision).
- **6.88% of the 1,600 result sets contain a repeated name**, so distinct venues really do collapse inside a single query's answer set. `Andytown Coffee Roasters` and `<comedian name>: <show title>` are examples.

Collapsing two venues into one shrinks answer sets and therefore **inflates Jaccard between arms**, which biases both the stability figures and the overlap metric in the direction of making arms look more alike than they are. The direction is known; the magnitude is not.

It also affects the 81-venue exclusion: one never-attempted name, `El Castillito`, also belongs to an attempted venue, so the "excluding 81" variant drops one venue it should keep. Negligible on its own.

**Fix:** emit `conflated_id` alongside name in the harness output and re-run. That requires the same re-run as Halt 1 option 1, so **one 10-run-per-arm re-run with ids in the output resolves both halts**, at roughly 11 hours and about double M7's engine spend, which is still inside the $40 ceiling.

Also corrected in passing: the first M8 pass reported the never-attempted set as 0 because the study copy has `extracts/` gitignored and empty, so the attempt records never loaded and the with/without variants came out identical. It now reads them from the frozen product repo read-only, with an assertion rather than a silent skip. The set is 99 venues by id, 96 by distinct name.

---

## Provisional results

**Read with both halts in mind.** The stability gate is untested and the name collapse biases overlap upward, so every number here is a provisional estimate whose likely direction of error is *understating* the differences between arms.

**A0's good-answer set: 106 venue-query pairs** judged 4 or 5 by the majority rule over 5 runs.

### The metric: share of A0's good answers unreachable under the arm

| Arm | What it removes | With all venues | Excluding the 81 | Good answers still reachable |
|---|---|---|---|---|
| A1a | strict CF filter, CNS-4 left on | **17.0%** | 17.1% | 88 |
| A1b | strict CF filter, faithful, CNS-4 off | **25.5%** | 25.7% | 79 |
| A7 | cluster layer, both sites | 26.4% | 26.7% | 78 |
| A4 | semantic, subsumes CNS-4 | 28.3% | 28.6% | 76 |
| A3 | SQL hard filter | 37.7% | 38.1% | 66 |
| A6 | L3 scoring and re-sort | 62.3% | 62.9% | 40 |
| A2 | everything, single pass over the index | 73.6% | 74.3% | 28 |
| A5 | L1 query interpretation | **80.2%** | 81.0% | 21 |

**The with-and-without-81 columns differ by at most 0.8 points.** Reporting both cost nothing and removes the objection, which is what the ruling anticipated.

### What the amendment-1 pairing bought

**A1b minus A1a is 8.5 points.** Content-native pool expansion rescues 8.5% of the baseline's good answers from a filter built to exclude precisely the venues it recovers. That is a direct measurement of what one layer buys, obtained only because A1 was split rather than caveated.

### Strictness, the question the piece was designed around

The pre-reversal filter puts **17.0% of good answers out of reach as reconstructed, and 25.5% in its faithful form**. Both are provisional. The faithful figure is the one the original design would have produced, since CNS-4 did not exist at `b0bc49e`.

### Two findings from M7's wall clock, which was not a designed measurement

Median run 414s. Per-arm means diverge far more than expected:

| Arm | Mean wall clock | vs A0 |
|---|---|---|
| A2 | 61s | 0.14x |
| A5 | 258s | 0.59x |
| A1b | 380s | 0.87x |
| A4 | 379s | 0.87x |
| A0 | 437s | 1.00x |
| A3 | 437s | 1.00x |
| A7 | 634s | 1.45x |
| A1a | 910s | 2.08x |
| A6 | **1824s** | **4.17x**, max 4964s |

**Ablating L3 makes the engine 4.2x slower, peaking at 82 minutes for one run.** L3 was not only ranking, it was pruning: with scoring skipped, far more candidates survive into later stages. A layer justified as ranking turns out to carry a throughput role nobody was accounting for.

**A1a is 2.4x slower than A1b**, and the only difference between them is CNS-4. The content-native expansion that rescues 8.5% of good answers costs 2.4x latency on this path.

Neither was a designed measurement and both need confirming on the re-run before they go in the piece.

### Unscored covariate (FREEZE 1.6)

| Arm | Unscored query-runs |
|---|---|
| A6 | 3 / 200 |
| A0 | 1 / 200 |
| all others | 0 / 200 |
| A2 | 20 unresolved venue names |

A6, the slowest arm, is also the only one with more than one judge timeout. Consistent with the collection timeout being load-dependent, and visible as an arm difference rather than absorbed as noise, which is what section 1.6 was written for.
