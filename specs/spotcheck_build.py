#!/usr/bin/env python3
"""
Build the stratified disagreement spot-check sample.

Stratification, as specified:
  - across the judge's score range
  - weighted toward BOUNDARY cases (3 and 4), where a disagreement flips the
    good/not-good classification, since good = 4 or 5
  - weighted toward the arms carrying the most weight in the piece (A0, A1a:
    the two that cleared the stability gate)
"""
import argparse, collections, json, random, re
from pathlib import Path
import duckdb

DB = Path(__file__).resolve().parents[2] / "data" / "venue_profiles.duckdb"
WEIGHT = {"A0": 3.0, "A1a": 3.0, "A1b": 1.5, "A6": 1.0, "A5": 1.0,
          "A3": 1.0, "A4": 1.0, "A7": 1.0}          # A2 has no judge score
STRATUM_SHARE = {"boundary": 0.50, "low": 0.25, "high": 0.25}

def stratum(s):
    if s in (3, 4): return "boundary"
    return "low" if s in (1, 2) else "high"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True); ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--seed", type=int, default=20260928); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    con = duckdb.connect(str(DB), read_only=True)
    names = dict(con.execute("SELECT conflated_id, name FROM venue_profiles").fetchall())

    pool = []
    for f in sorted(Path(a.runs).glob("A*_r*.txt")):
        arm = f.name.split("_r")[0]
        if arm not in WEIGHT: continue
        for b in re.split(r'\n(?=\[\d\d/40\])', f.read_text()):
            m = re.match(r'\[(\d\d)/40\] \[(\w+)\] "([^"]+)"', b)
            if not m: continue
            l4 = re.search(r'L4b=(\d)/5', b)
            if not l4: continue
            vm = re.search(r'@VIDS (.*)', b)
            nm = re.search(r'@NOID n=\d+ of \d+ \| (.*)', b)
            vids = [x.strip() for x in (vm.group(1).split(",") if vm else []) if x.strip()]
            noid = [x.strip() for x in (nm.group(1).split(" ; ") if nm else []) if x.strip()]
            items = [names.get(v, v) for v in vids] + [f"{x} [event]" for x in noid]
            if not items: continue
            pool.append({"arm": arm, "run": f.name, "qid": int(m.group(1)),
                         "query": m.group(3), "judge": int(l4.group(1)),
                         "stratum": stratum(int(l4.group(1))), "items": items[:12]})

    random.seed(a.seed)
    by = collections.defaultdict(list)
    for p in pool: by[p["stratum"]].append(p)
    sample = []
    for st, share in STRATUM_SHARE.items():
        want = round(a.n * share)
        cand = by[st]
        # weight by arm importance without replacement
        picked, seen = [], set()
        while len(picked) < min(want, len(cand)):
            w = [WEIGHT[c["arm"]] for i, c in enumerate(cand) if i not in seen]
            idx = [i for i in range(len(cand)) if i not in seen]
            if not idx: break
            c = random.choices(idx, weights=w, k=1)[0]
            seen.add(c); picked.append(cand[c])
        sample += picked
    random.shuffle(sample)   # order-randomized so a grader sees no pattern
    for i, s in enumerate(sample, 1): s["item_no"] = i

    Path(a.out).write_text(json.dumps(sample, indent=1))
    print(f"  pool: {len(pool)} judged query-runs")
    print(f"  sample: {len(sample)}")
    print(f"  by stratum: {dict(collections.Counter(s['stratum'] for s in sample))}")
    print(f"  by arm:     {dict(collections.Counter(s['arm'] for s in sample))}")
    print(f"  by judge score: {dict(sorted(collections.Counter(s['judge'] for s in sample).items()))}")

if __name__ == "__main__":
    main()
