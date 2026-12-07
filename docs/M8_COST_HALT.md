# Halt before the re-run: the cost ceiling was set on the instrumented fraction

*2026-09-27. The combined re-run was authorized with an instruction to confirm cost against the $40 ceiling and the $6 per-arm halt **before starting**. Confirmed, and it does not fit. Nothing has been started.*

## The measurement

Per-query cost is four Haiku calls. Only one of them was ever measured.

| Call site | Cost per query | Basis |
|---|---|---|
| L1 intent parse, `server.py:3071` | **$0.00966** | **measured**, 5 calls, input 6,975 tok (system prompt is 24,295 chars built at runtime), output mean 537 |
| L4b judge, `server.py:601` | $0.00216 | measured, 8 calls |
| evaluator, `server.py:665` | ~$0.00216 | estimated from `max_tokens` and prompt size |
| venue reasons, `server.py:722` | ~$0.00285 | estimated |
| **total** | **~$0.01683** | |

**The L1 call costs 4.5x the judge.** It carries a 6,975-token system prompt on every query, re-sent every time, and nothing caches it.

Per run of 40 queries: **~$0.673**.

## Against the ceiling

| | Runs | Cost |
|---|---|---|
| M7, already spent | 40 server + 5 A2 | **~$29.56** |
| Re-run as authorized | 80 server + 10 A2 | **~$59.16** |
| **Cumulative** | | **~$88.72** |
| Ceiling | | **$40** |
| Per arm, 10 runs | | **$6.73** against a **$6** halt |

**The re-run breaches the total ceiling on its own, and every single arm would trip the per-arm halt.** M7 alone has already consumed roughly three quarters of the ceiling.

**The conclusion is robust to the two estimated terms.** Even if the evaluator and reasons calls cost nothing at all, per-run would be $0.47, the re-run $43, and the cumulative $62. Both limits are breached at any plausible value.

## Where the error came from, and it is mine

`FREEZE.md` section 2.1 set the ceiling with this sentence: "Eight arms at R = 5 is 40 arm-runs at roughly $0.0863 judge-side, about $3.45, plus the three other per-query Haiku calls that are not instrumented."

The parenthetical was correct and the number was still wrong to build a ceiling on. Those three uninstrumented calls are **7.8x the judge**, so the real figure for those 40 arm-runs is about $26.92 rather than $3.45.

This is the same error `COST_ACCOUNTING.md` (piece one's study repo, not published here) exists to prevent, in the same direction, one piece later. Its standing rule reads: "The engine's own reported number is never presented as a total." The judge figure was the only instrumented number available, and it became the total.

It is worth stating plainly that the ceiling was not breached by an arm behaving pathologically, which is what the per-arm halt was designed to catch. It was breached by the ordinary cost of the work, measured properly for the first time after the fact.

## Options, for a budget decision that is not mine

**1. Raise the ceiling.** The honest number for the re-run is about $59, cumulative about $89. `PORTFOLIO_DURABLE.md` section 3 forbids a piece running into hundreds of dollars, and this stays under that, but it is four to five times what section 2.1 projected. Inference spend is separate and currently 14.07M weighted (~$18.11) against a 66M budget.

**2. Cache the L1 system prompt.** It is 6,975 tokens, byte-identical across every query and every run, and re-sent 40 times per run. Caching it cuts the dominant term by roughly 85%: per-query falls to about $0.0085, per-run to $0.34, the re-run to about $32.

**The cost of option 2 is a real one.** Prompt caching does not change outputs, but it changes latency, and this study now has two latency findings measured without it: L3 ablation at 4.2x and CNS-4 at 2.4x. Enabling caching would make the re-run's latency figures non-comparable with M7's, so either those findings stay attributed to M7 and are not re-confirmed, or caching is applied and they are dropped. It also modifies the system under study for a reason that is not "required to run it", which `PORTFOLIO_DURABLE.md` section 9 gates.

**3. Eight runs per arm instead of ten.** Gives a 4-vs-4 split-half, wider than the 2-vs-2 that caused the halt and closer to the 5-vs-5 the bar was calibrated on, without recalibrating anything. 64 server runs plus 8 A2: about $47. Still over $40, but a third less than option 1 and it does not touch the system.

**4. Some combination.** Options 2 and 3 together bring the re-run to roughly $26, inside the ceiling, at the price of the latency findings.

## Recommendation

**Option 3 plus a raised ceiling, and do not enable caching.**

Eight runs per arm resolves both original halts: 4-vs-4 tests the stability gate at a split much closer to its calibration, and the re-run carries `conflated_id` so the name-collision defect is fixed regardless of run count. It costs about $47 for the re-run, roughly $77 cumulative.

Caching is the tempting option and it is the one that quietly costs something. It would buy about $21 and spend two findings that are already measured, on a mechanism the piece has a specific claim about. Latency is not incidental here: "ablating L3 makes the engine 4.2x slower" is one of the study's better results precisely because nobody designed it, and it should not be traded for budget after the fact.

If the ceiling cannot move, option 3 alone is roughly $47 and the shortfall should be closed by dropping an arm rather than by caching or by cutting runs per arm, since `PORTFOLIO_DURABLE.md` section 3 is explicit that n is never the budget lever.
