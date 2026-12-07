#!/usr/bin/env python3
"""Recompute this study's published figures from the published CSVs alone.

No engine, no database, no run artifacts, no network. The interval checks
import the resampling from make_figures.py, which reads the same CSVs. If this script prints
OK on every line, every number it checks is recomputable by a reader holding
nothing but this repository. That is the whole claim the `derived/` directory
is there to support, so it is enforced by a script rather than asserted in a
README.

    python3 specs/verify_published.py
"""
import collections
import csv
import pathlib
import sys

D = pathlib.Path(__file__).resolve().parent.parent / "derived"
fails = []


def check(label, got, want, tol=0.05):
    ok = abs(got - want) <= tol if isinstance(want, float) else got == want
    print(f"  {'OK  ' if ok else 'FAIL'} {label:52} {got} (published {want})")
    if not ok:
        fails.append(label)


def rows(name):
    with open(D / name, newline="") as f:
        return list(csv.DictReader(f))


# --- the denominator -------------------------------------------------------
good = rows("good_answer_set.csv")
check("good-answer pairs", len(good), 186)
check("queries contributing a good answer", len({r["qid"] for r in good}), 28)

# --- the arm table ---------------------------------------------------------
# PUBLISHED is the table in docs/PIECE_TWO_DRAFT.md. A1b is not compared in
# the piece because it failed the stability gate, so it is listed here with
# the figure the data gives rather than one the piece quotes.
PUBLISHED = {"A0": 0.0, "A1a": 16.7, "A7": 11.3, "A3": 39.8,
             "A4": 44.1, "A6": 51.6, "A5": 69.4, "A2": 87.1}
reach = rows("arm_reachability.csv")
per_arm = collections.defaultdict(lambda: [0, 0])
for r in reach:
    per_arm[r["arm"]][int(r["reachable"] == "1")] += 1
for arm, want in PUBLISHED.items():
    unreach, ok = per_arm[arm]
    total = unreach + ok
    if total != len(good):
        fails.append(f"{arm} row count")
        print(f"  FAIL {arm} covers {total} pairs, expected {len(good)}")
        continue
    check(f"{arm} good answers unreachable", round(100.0 * unreach / total, 1), want)

# --- the arm-table intervals ---------------------------------------------
# 95% intervals from resampling the 28 contributing queries, as published in
# the arm table and beside every appearance of the headline. The resampling is
# the one specs/make_figures.py plots, so the figure and the text cannot drift.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from make_figures import arm_losses
INTERVALS = {"A7": (4.5, 20.0), "A1a": (8.0, 26.6), "A3": (27.4, 53.7), "A4": (30.4, 57.4),
             "A6": (39.2, 63.6), "A5": (52.8, 84.5), "A2": (79.5, 93.4)}
boot, _ = arm_losses()
for arm, (lo, hi) in INTERVALS.items():
    check(f"{arm} 95% interval, lower", round(boot[arm][1], 1), lo)
    check(f"{arm} 95% interval, upper", round(boot[arm][2], 1), hi)

# --- the convergence finding ----------------------------------------------
app = rows("a0_appearance_counts.csv")
n = len(app)
counts = collections.Counter(int(r["runs_appeared_of_10"]) for r in app)
check("venue-query pairs returned at least once", n, 611)
check("share appearing in exactly 1 of 10 runs", round(100.0 * counts[1] / n, 1), 21.4)
check("share appearing in all 10 runs", round(100.0 * counts[10] / n, 1), 28.3)

# Single-run capture: mean pairs per query in one run, over the ten-run union.
# Expected size of one run = sum over pairs of P(pair in a given run), and the
# appearance count is that probability times ten.
per_q_union = collections.Counter(r["qid"] for r in app)
exp_one_run = sum(int(r["runs_appeared_of_10"]) for r in app) / 10.0
union_mean = n / len(per_q_union)
one_mean = exp_one_run / len(per_q_union)
check("mean union size per query at 10 runs", round(union_mean, 2), 15.28)
check("mean set size per query at 1 run", round(one_mean, 2), 8.47)
check("single-run capture of the ten-run set", round(100.0 * one_mean / union_mean, 1), 55.5)

# --- what this repository cannot check ------------------------------------
print("\n  NOT checkable from this repository, and the piece says so:")
print("    the split-half stability table, which needs the per-run answer sets")
print("    the judge quality column, which needs the per-run judge scores")
print("    anything requiring the engine, which is not published")

print("\n" + ("  all checks passed" if not fails else f"  {len(fails)} FAILED: {fails}"))
sys.exit(1 if fails else 0)
