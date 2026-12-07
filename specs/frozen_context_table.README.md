# Frozen context table

`frozen_context_table.json` maps each of the 40 benchmark query ids to the context value
assigned by the `b0bc49e` L1 prompt, taken as the modal value over 7 passes.

**How it was produced.** The `_INTENT_SYSTEM` literal at `place_intel_recon` commit `b0bc49e`,
`api/server.py:175`, run with that commit's exact call shape (`claude-haiku-4-5-20251001`,
`max_tokens=600`, assistant prefill `{`) and the user message
`Current time: evening (Friday, September 25 2026, 19:00 PT)\n\nUser query: {q}`.

**The clock is part of the input** and is fixed at the value above, because `b0bc49e` derived
`time_label` from `datetime.now()` and 7 of the 40 queries are wall-clock dependent.

**The prompt itself is deliberately not committed here.** It is 28,181 characters of production
routing rules, which is the recipe rather than the shape, and this repo is intended to go public.
`PORTFOLIO_DURABLE.md` section 7 governs. It is recoverable from the private system repo with
`git show b0bc49e:api/server.py`.

**Four queries straddle the gated/ungated boundary** and their entry in this table is a modal
value over a split vote, not a stable assignment: [39] p(gated)=0.43, [21] 0.29, [11] 0.71,
[40] 0.86. Three more ([17], [29], [30]) move between two contexts that are both gated.
See `docs/DESIGN_INPUTS.md`, section "C resolved".
