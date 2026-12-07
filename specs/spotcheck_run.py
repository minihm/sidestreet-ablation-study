#!/usr/bin/env python3
"""
Independent model pass over the spot-check sample.

WHAT THIS IS NOT: it is not the human spot-check the piece calls for. The
correlated-error limitation is that the judge shares a model snapshot with the
stages it grades. Every model in that pipeline is a Claude model, and this grader
is also a Claude model, so it CANNOT bound Claude-correlated error. Reporting an
agreement rate from this as though it bounded that limit would be a number that
looks like a bound and is not one.

WHAT IT DOES ESTABLISH: gross judge failure would show up as low agreement
regardless of correlation, and the concentration question (does disagreement
cluster at the pass boundary or on one arm) is answerable from it.

Differences from the judge, deliberate: a different model tier, a prompt written
from the user's question rather than the engine's intent fields, and no access to
the parsed intent or the engine's scores.
"""
import argparse, json, os, statistics, collections
from pathlib import Path
from dotenv import load_dotenv
# The API key comes from a .env at the repo root (gitignored) or the environment.
load_dotenv(Path(__file__).resolve().parents[1] / ".env")
import anthropic

MODEL = "claude-sonnet-4-6"          # different tier from the judge's haiku-4-5
SYSTEM = (
    "You are assessing a local-search result list for San Francisco. You see only "
    "the user's query and the venues returned, in rank order. You do not see how "
    "the system interpreted the query or how it scored anything.\n"
    "Rate how well the list answers what the user actually asked for, 1 to 5:\n"
    "5 every result is a sensible answer; 4 mostly sensible, minor misses; "
    "3 acceptable but with real mismatches; 2 substantially wrong for the query; "
    "1 wrong category entirely.\n"
    'Return ONLY raw JSON: {"score":<1-5>,"why":"<max 15 words>"}'
)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sample = json.loads(Path(a.sample).read_text())
    c = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    for s in sample:
        lines = "\n".join(f"{i}. {n}" for i, n in enumerate(s["items"], 1))
        try:
            r = c.messages.create(model=MODEL, max_tokens=200, system=SYSTEM,
                # No assistant prefill: this model tier rejects it outright
                # ("does not support assistant message prefill"), which is one more
                # way the cross-check differs from the judge.
                messages=[{"role": "user", "content": f"Query: {s['query']}\nResults:\n{lines}"}],
                timeout=60.0)
            _t = r.content[0].text.strip()
            _t = _t[_t.index("{"):_t.rindex("}") + 1]
            d = json.loads(_t)
            s["xcheck"] = int(d.get("score")); s["why"] = d.get("why")
        except Exception as e:
            s["xcheck"] = None; s["why"] = f"ERR {type(e).__name__}"
    Path(a.out).write_text(json.dumps(sample, indent=1))

    ok = [s for s in sample if s["xcheck"] is not None]
    GOOD = lambda v: v >= 4
    exact = sum(1 for s in ok if s["xcheck"] == s["judge"])
    within1 = sum(1 for s in ok if abs(s["xcheck"] - s["judge"]) <= 1)
    flips = [s for s in ok if GOOD(s["judge"]) != GOOD(s["xcheck"])]
    print(f"  graded {len(ok)}/{len(sample)}\n")
    print(f"  exact score agreement      : {exact}/{len(ok)} ({100*exact/len(ok):.0f}%)")
    print(f"  within 1 point             : {within1}/{len(ok)} ({100*within1/len(ok):.0f}%)")
    print(f"  GOOD/NOT-GOOD disagreement : {len(flips)}/{len(ok)} ({100*len(flips)/len(ok):.0f}%)")
    print(f"  mean judge {statistics.mean(s['judge'] for s in ok):.2f}  mean cross-check {statistics.mean(s['xcheck'] for s in ok):.2f}")
    print(f"\n  does disagreement concentrate at the pass boundary?")
    for st in ("boundary", "low", "high"):
        g = [s for s in ok if s["stratum"] == st]
        if not g: continue
        f = sum(1 for s in g if GOOD(s["judge"]) != GOOD(s["xcheck"]))
        print(f"    {st:9} n={len(g):3}  flips={f:3} ({100*f/len(g):5.1f}%)")
    print(f"\n  does it concentrate on any one arm?")
    for arm in sorted({s["arm"] for s in ok}):
        g = [s for s in ok if s["arm"] == arm]
        f = sum(1 for s in g if GOOD(s["judge"]) != GOOD(s["xcheck"]))
        print(f"    {arm:4} n={len(g):3}  flips={f:3} ({100*f/len(g):5.1f}%)")
    print(f"\n  direction of disagreement (judge higher vs cross-check higher):")
    jh = sum(1 for s in ok if s["judge"] > s["xcheck"]); xh = sum(1 for s in ok if s["xcheck"] > s["judge"])
    print(f"    judge more generous: {jh}   cross-check more generous: {xh}")

if __name__ == "__main__":
    main()
