#!/usr/bin/env python3
"""
Ingest the human scores from spotcheck.html and compute three-way agreement.

Input: the JSON the page produces, either the downloaded spotcheck_human.json or
the copied text, as [{"k":<opaque key>,"score":1-5}, ...]. The key joins back to
runs/spotcheck_human_order.json, which holds the arm, run, query and both machine
scores. The grader never saw any of that.
"""
import argparse, collections, json, statistics
from pathlib import Path

GOOD = lambda v: v is not None and v >= 4

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--human", required=True)
    ap.add_argument("--order", default="runs/spotcheck_human_order.json")
    a = ap.parse_args()
    human = {int(r["k"]): r["score"] for r in json.loads(Path(a.human).read_text())
             if r.get("score") is not None}
    order = {int(m["k"]): m for m in json.loads(Path(a.order).read_text())}
    rows = [{**order[k], "human": v} for k, v in human.items() if k in order]
    if not rows:
        print("  no joinable rows"); return
    print(f"  scored {len(rows)} of {len(order)}\n")

    def agree(f1, f2, label):
        ex = sum(1 for r in rows if r[f1] == r[f2])
        w1 = sum(1 for r in rows if abs(r[f1] - r[f2]) <= 1)
        fl = sum(1 for r in rows if GOOD(r[f1]) != GOOD(r[f2]))
        print(f"  {label:26} exact {ex:2}/{len(rows)} ({100*ex/len(rows):3.0f}%)   "
              f"within 1 {w1:2} ({100*w1/len(rows):3.0f}%)   "
              f"classification flips {fl:2} ({100*fl/len(rows):3.0f}%)")
        return fl
    agree("judge", "human", "judge vs HUMAN")
    agree("xcheck", "human", "cross-check vs HUMAN")
    agree("judge", "xcheck", "judge vs cross-check")

    print(f"\n  means: judge {statistics.mean(r['judge'] for r in rows):.2f}  "
          f"cross-check {statistics.mean(r['xcheck'] for r in rows):.2f}  "
          f"human {statistics.mean(r['human'] for r in rows):.2f}")

    print("\n  WHICH GRADER DOES THE HUMAN SIDE WITH, on the cases where the two disagreed:")
    dis = [r for r in rows if r["is_disagreement"]]
    wj = sum(1 for r in dis if GOOD(r["human"]) == GOOD(r["judge"]))
    wx = sum(1 for r in dis if GOOD(r["human"]) == GOOD(r["xcheck"]))
    print(f"    n={len(dis)}   with the judge {wj}   with the cross-check {wx}")
    if len(dis):
        if wx > wj * 1.5:
            verdict = "judge is biased HIGH -> 16.7% should be read lower"
        elif wj > wx * 1.5:
            verdict = "judge stands -> 16.7% is not biased by the boundary disagreement"
        else:
            verdict = "split -> neither grader is clearly right, range stays unbounded"
        print(f"    => {verdict}")

    print("\n  judge vs human, by arm:")
    for arm in sorted({r["arm"] for r in rows}):
        g = [r for r in rows if r["arm"] == arm]
        fl = sum(1 for r in g if GOOD(r["judge"]) != GOOD(r["human"]))
        print(f"    {arm:4} n={len(g):2}  flips vs human {fl}")

if __name__ == "__main__":
    main()
