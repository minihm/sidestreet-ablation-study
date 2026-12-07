# What M7 actually cost, both halves, measured

*2026-09-28. Answering three questions asked before authorizing the re-run. Nothing has been started.*

---

## 1. Engine and judge side

**It cannot be measured directly.** Probe 2 established that the retrieval system carries no token or cost accounting anywhere: `api/server.py` and `scripts/analytics.py` contain no `input_tokens`, `output_tokens` or cost field, and `_trace` returns L1, L2 and L3 diagnostics with no usage data. That has not changed.

**No independent bound is available from API usage either.** Anthropic's usage and cost reporting requires an admin-scoped key, which this environment does not have and which I have not attempted to obtain. There is no proxy or gateway in front of these calls whose logs could substitute. So there is no way to read M7's spend from the outside.

**What is available is better than the judge-side figure, and its limits are stateable.** Every one of the four per-query call sites has now been measured against real engine output, reading `usage` from live responses:

| Call site | Input | Output | $/query | n |
|---|---|---|---|---|
| L1 intent parse | 6,974 | 511 | **$0.00953** | 5 |
| L4b judge | 424 | 398 | $0.00241 | 5 |
| evaluator | 508 | 168 | $0.00135 | 5 |
| venue reasons | 398 | 210 | $0.00145 | 5 |
| **total** | | | **$0.01474** | |

**$0.5895 per 40-query run.** The L1 call is 4.0x the judge and 65% of the total, because it carries a 6,974-token system prompt re-sent on every query with nothing cached.

A2 did not need this treatment. It accounts for its own usage, and all five M7 runs agreed: **$0.7721 per run** (5,023,239 cache-read and 128,801 cache-write tokens each run, so the prefix cache expired between runs and was rewritten every time).

### M7's engine and judge cost

| | Runs | Cost |
|---|---|---|
| 7 full arms (A0, A1a, A1b, A3, A4, A6, A7) at R=5 | 35 | $20.63 |
| A5 at R=5, which skips the L1 call entirely | 5 | $1.04 |
| A2 at R=5, measured directly | 5 | $3.86 |
| **M7 total** | **45** | **$25.54** |

**What this figure is:** measured unit cost times exact run count. Not an estimate of the unit cost, which is measured, but it does assume each run made the expected number of calls.

**What it excludes**, per the standing rule in `COST_ACCOUNTING.md` (piece one's study repo, not published here): retries, cache-write tokens on the server-side calls, and any call I have not enumerated. It is therefore a **lower bound**, and the honest label is that M7's engine and judge spend was **at least $25.54**.

## 2. Inference side

`tools/inference_cost.py` over this session's transcripts.

| Window | Weighted tokens | Messages | Est. |
|---|---|---|---|
| Piece two to date, 2026-09-22 onward | **19.14M** | 331 | **$24.63** |
| 2026-09-25, the day M7 ran | 7.18M | 87 | $9.24 |

Composition: cache read 49.6%, cache write 40.7%. Average cache read per message 286,630 tokens.

**M7's own inference share cannot be isolated.** The tool is day-granular, and 2026-09-25 also carried the M4, M5 and M6 arm builds and the first M8 pass. M7 itself was mostly waiting on the engine, so most of those 87 messages belong to the builds. **$9.24 is an upper bound on M7's inference, not an attribution.**

## 3. Both halves together

| | M7 | Piece two to date |
|---|---|---|
| engine and judge | at least $25.54 | at least **$40.98** |
| inference | at most $9.24 | **$24.63** |
| | | **at least $65.61** |

The piece-two engine figure adds M2's 16 runs at $9.44 measured, plus roughly $6 of probe and verification calls, which is the one approximate term in the table.

**The $40 engine-and-judge ceiling in `FREEZE.md` 2.1 is already reached, before any re-run.** $40.98 against $40. The re-run would not approach the ceiling; it would be spent well past it.

> **Reconciled 2026-10-11.** Final spend for piece two, both halves, from the run logs and transcripts. **Engine and judge: at least $63.26.** That is the $40.98 above plus the re-run as executed, which was option C of `M65_PRERUN.md` exactly, 60 runs in `runs/m7c_R10_ids`: 50 runs carrying the cached L1 call at the measured $0.3523, $17.62; A5's 5 runs, $1.04; and A2's 5 runs at $3.62, summed from the usage line each A2 run prints. Every term is a measured unit cost times an exact run count, except the roughly $6 of probe and verification calls carried in the $40.98, and the figure excludes retries, cache writes on the server calls, the 2 runs in `runs/m65_pilot` (about $1.18 at the uncached rate if they were not inside that $6) and the cross-check grader's 60 calls. **Inference: $72.26**, from 56.15M weighted tokens over 868 messages in this piece's CLI transcripts, 2026-09-23 to the time of this note, by `tools/inference_cost.py` (piece one's study repo). The weighted tokens are measured and the dollar figure uses the derived $1.287 per weighted megatoken; a transcript exists for every UTC day on which this repo has a commit. **Together, about $136.** Neither total contains a projection. The ~$88.72 cumulative engine figure in `M8_COST_HALT.md` projected an uncached 10-per-arm re-run that never ran, and the $63.50 in `M65_PRERUN.md` projected option C, which came in $0.24 lower because A2 cost less than estimated. **$110 is the engine-and-judge ceiling as raised on 2026-09-28, and no spend figure supports it**: the draft's "actual spend reached about 110 dollars" took the raised ceiling for spend, and it is corrected to about 63 dollars of engine and judge spend, with about 72 of inference on top.

> **Rate narrowed 2026-10-12.** The derived $1.287 per weighted megatoken was calibrated from the understudy study's module 0, whose inference pool turns out to include the target app's own calls, which module 0's event stores prove were made and billed; the rate is right only if those calls cost nothing. That study's cost reconciliation (`docs/cost_reconciliation_2026-10-11.md` at `dc7b92a` in understudy-detection-study, section 3.1) narrows the rate to $0.9243 to $1.0618 per weighted megatoken, a range because the app records no usage that would fix its share. At this repo's measured 56.15M weighted tokens, **inference is $51.90 to $59.62**, and **the study total is about $115 to $123** with the $63.26 of engine and judge spend. The weighted tokens and the engine figure are unchanged.

> **Write-up scoped 2026-10-13.** The rate correction is the 2026-10-12 note above: $1.287 was calibrated on module 0 of the understudy study, whose inference pool includes the target app's own billed calls, proven by its event stores (`docs/cost_reconciliation_2026-10-11.md` at `dc7b92a` in understudy-detection-study), so the rate is $0.9243 to $1.0618 per weighted megatoken, inference $51.90 to $59.62, and the total about $115 to $123. From this date the draft states only the measured figure, engine and judge spend of at least $63.26. Inference dollars and totals built on the derived rate are carried here and nowhere in the write-up.

---

## 4. Why the smoke pilot did not catch the name collision

**Because there was no smoke pilot.** The premise of the question is generous to me.

`PORTFOLIO_DURABLE.md` section 5 requires one: "Before the freeze there is a smoke pilot that is explicitly not the study: small n, scratch build, data discarded, and the discard rule enforced even if the pilot produces something that looks like a result."

**My module list has no pilot module.** It runs M0, M1, M2, M3 freeze, M4, M5, M6, M7, M8, M9. Piece one's own module list, in `COST_ACCOUNTING.md`, has module 5 as the smoke pilot. I dropped a required pre-freeze step and neither the freeze nor any of the three amendments noticed.

**And a pilot as usually conceived would not have caught this one.** M8 did not crash on the name-collision defect. It ran to completion and produced a full, plausible results table. A pilot that verifies the analysis path executes would have passed. The defect is only visible if something asserts a property of the output, which is the same "verify output, not execution" rule that caught the judge fallback and the A3 no-op, applied to the analysis rather than to the engine.

So the fix is not only "add the missing module". It is:

**M6.5, smoke pilot, before the re-run.** Small n, scratch, output discarded. It must run the full chain from arm invocation through `m8_analysis.py` to a printed metric, on real engine output rather than fixtures, and it must carry assertions rather than a pass/fail on execution. Minimum assertion set, all derived from defects already found:

1. Every venue identifier emitted by the harness resolves to exactly one catalog row. Catches the name collision.
2. No two entries in a single result set share an identifier. Catches the collapse directly.
3. The never-attempted exclusion set is non-empty, and the with-and-without variants differ. Catches the `extracts/` silent skip.
4. The split size the stability function actually used equals the split size the threshold was calibrated at. Catches the gate specification error.
5. Every arm's flag produces output that differs from A0 on at least one query. Catches an A3-style no-op.

Assertions 3, 4 and 5 would each have caught a defect that reached a results table. **This is the finding, not the remedy: five of the twelve findings in `FINDINGS.md` are defects that produced confident output, and the pilot that would have caught them was specified in the standing frame and left out of the module list.**

---

## 5. Is the full 10-per-arm re-run required

**No. The minimum depends on which arms need to be comparable, and the two halts have different scopes.**

- **The name fix needs identifiers on every run of every arm.** It does not need more runs. 45 runs satisfies it.
- **The stability gate needs 10 runs per arm, but only for arms that will be compared.** `FREEZE.md` 1.5 requires every arm to report split-half against the threshold and has M8 refuse to compare an arm that fails. An arm with 5 runs cannot be evaluated against the bar at all, which 1.5 does not distinguish from failing.

Measured costs, all options emitting `conflated_id`:

| Option | Runs | Cost | Cumulative | What it buys |
|---|---|---|---|---|
| **A.** 10 per arm, all 9 | 90 | **$51.07** | $92.05 | The frozen gate applied unchanged to every arm. |
| **B.** 8 per arm, all 9 | 72 | **$40.86** | $81.83 | 4-vs-4. Needs a split-size amendment, which is the recalibration you ruled out. |
| **C.** 10 for A0, A1a, A1b; 5 for the rest | 60 | **$34.38** | $75.35 | Name fix everywhere. Gate satisfied only for the three arms carrying the headline claims. |
| **D.** 5 per arm, all 9 | 45 | **$25.54** | $66.51 | Name fix only. Gate still untestable. |

**The minimum that resolves both halts as frozen is option A, 90 runs, $51.07.** There is no cheaper way to apply a 5-vs-5 threshold to nine arms.

**The minimum that resolves both halts for the piece's central claim is option C, 60 runs, $34.38.** A0, A1a and A1b at 10 runs gate the strictness result and the 8.5-point CNS-4 gap, which are findings 6 and the designed contribution. The six layer-ablation arms get correct identifiers but no gate, so they would be reported as directional with the gate explicitly not met, and that is a weaker claim than the frozen protocol promises.

**My recommendation is C, and it is a change of position.** I previously recommended 8 per arm; that was before the cost was measured, and option B is also the recalibration you ruled out, so I should not have offered it. Between A and C: A costs $16.69 more and buys gated stability for six arms whose results are secondary to the piece. C keeps the pre-registration intact for everything it claims to have gated, and states plainly that six arms are ungated rather than quietly applying a bar they cannot meet.

Either way the ceiling has to move, because it is already reached. That is a budget decision and finding 12 is the reason it needs making.
