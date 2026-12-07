#!/usr/bin/env python3
"""
M8 analysis for piece two, to the frozen protocol in FREEZE.md section 1.

Implements exactly:
  1.3  good answer = judge quality 4 or 5; unscored never good, never dropped
  1.4  an arm's answer set for a query is the MAJORITY-RULE set over R runs
  1.5  every arm reports split-half Jaccard; threshold mean >= 0.70, median >= 0.90
  1.6  unscored counts are an arm-level covariate
  1.7  metric = of the venues judged good under A0, the share unreachable
       under the arm. Reported BOTH with and without the 81 never-attempted
       venues. Crossed against review count, content-unit count, cluster depth.
  1.8  paired per query, never a difference of pass counts
"""
import argparse, itertools, json, re, statistics, collections
import os
from pathlib import Path
import duckdb

ARMS = ["A0","A1a","A1b","A2","A3","A4","A5","A6","A7"]
# Catalog database. parents[2] resolved correctly while this file lived in the
# engine tree and silently did not once it was copied here, which is why it is
# an environment variable with an asserted default rather than a path guess.
DB = Path(os.environ.get("ENGINE_DB", "../place_intel_recon/data/venue_profiles.duckdb"))

def parse_eval(path):
    """Per query: pass, L4b quality, venue IDS, and no-id items counted.

    Reads @VIDS / @NOID rather than the printed table. M6.5 found three defects in
    parsing that table: names collide, names truncate at 33 chars, and event
    records were read as venues. Ids fix the first two. The third is handled by
    keeping no-id items separate, since FREEZE 1.7 defines the metric over venues.
    """
    out = {}
    txt = Path(path).read_text()
    for b in re.split(r'\n(?=\[\d\d/40\])', txt):
        m = re.match(r'\[(\d\d)/40\] \[(\w+)\] "([^"]+)"', b)
        if not m: continue
        l4 = re.search(r'L4b=(\d)/5', b)
        vm = re.search(r'@VIDS (.*)', b)
        nm = re.search(r'@NOID n=(\d+) of (\d+) \| (.*)', b)
        vids = [x.strip() for x in (vm.group(1).split(",") if vm else []) if x.strip()]
        noid = [x.strip() for x in (nm.group(3).split(" ; ") if nm else []) if x.strip()]
        out[int(m.group(1))] = {
            "cat": m.group(2), "query": m.group(3),
            "pass": "\u2713 PASS" in b,
            "l4b": int(l4.group(1)) if l4 else None,
            "venues": vids,
            "noid": noid,
        }
    return out

_A2_NAME_TO_ID = None
def _a2_resolver():
    global _A2_NAME_TO_ID
    if _A2_NAME_TO_ID is None:
        c = duckdb.connect(str(DB), read_only=True)
        counts = collections.Counter(
            n for n, in c.execute("SELECT name FROM venue_profiles WHERE is_queryable").fetchall())
        _A2_NAME_TO_ID = {n: i for i, n in c.execute(
            "SELECT conflated_id, name FROM venue_profiles WHERE is_queryable").fetchall()
            if counts[n] == 1}
    return _A2_NAME_TO_ID

def parse_a2(path):
    d = json.load(open(path))
    res = _a2_resolver()
    out = {}
    for k, v in d.items():
        ids = [res[n] for n in v["venues"] if n in res]
        unres = list(v.get("unresolved", [])) + [n for n in v["venues"] if n not in res]
        out[int(k)] = {"cat": "a2", "query": v["query"], "pass": None, "l4b": None,
                       "venues": ids, "noid": [], "unresolved": unres}
    return out

def load(runs_dir):
    runs = collections.defaultdict(list)
    for arm in ARMS:
        for r in range(1, 11):
            if arm == "A2":
                p = Path(runs_dir) / f"A2_r{r}.json"
                if p.exists(): runs[arm].append(parse_a2(p))
            else:
                p = Path(runs_dir) / f"{arm}_r{r}.txt"
                if p.exists() and p.stat().st_size: runs[arm].append(parse_eval(p))
    return runs

def majority(runs, qid, include_events=False):
    """FREEZE 1.4: an item is in the answer set if it appears in > half the runs.

    include_events=False is the PRIMARY figure (FREEZE 1.7 amendment 4, venues
    only). True is the secondary figure. Event records carry no stable identifier,
    only a name, so the secondary figure inherits a collision risk the primary
    does not. Stated rather than hidden.
    """
    c = collections.Counter()
    for r in runs:
        d = r.get(qid, {})
        items = set(d.get("venues", []))
        if include_events: items |= set(d.get("noid", []))
        c.update(items)
    need = len(runs) / 2
    return {v for v, n in c.items() if n > need}

def jac(a, b):
    return len(a & b) / len(a | b) if (a | b) else 1.0

def split_half(runs, ids):
    """Returns (mean, median, r) where r is the PER-SIDE run count actually used.
    With 5 runs per arm this is 2, not 5. The frozen threshold was calibrated at
    5-vs-5, which needs 10 runs per arm, so the caller must not compare a 2-vs-2
    figure against it."""
    n = len(runs)
    if n < 4: return None, None, None
    r = n // 2
    js = []
    for A in list(itertools.combinations(range(n), r))[:40]:
        B = tuple(i for i in range(n) if i not in A)[:r]
        for q in ids:
            js.append(jac(majority([runs[i] for i in A], q),
                          majority([runs[i] for i in B], q)))
    return statistics.mean(js), statistics.median(js), r

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    runs = load(a.runs)
    if "A0" not in runs or not runs["A0"]:
        print("  no A0 runs found"); return
    ids = sorted(runs["A0"][0])
    con = duckdb.connect(str(DB), read_only=True)

    # the 81 never-attempted venues, by name
    # Attempt records live in the frozen product repo; extracts/ is gitignored so
    # the clone does not carry them. Read-only, and the path is asserted rather
    # than skipped, because a silently-empty set made the with/without variants
    # identical on the first pass.
    # Engine extract directory. Absolute in the run that produced the published tables;
    # parameterized here so the file is readable as code rather than as one machine's layout.
    EXTRACTS = Path(os.environ.get("ENGINE_EXTRACTS", "../place_intel_recon/extracts"))
    att = set()
    for f in ("tier_a_atmosphere.json", "tier_a_atmosphere_east_bay.json"):
        fp = EXTRACTS / f
        assert fp.exists(), f"missing attempt record: {fp}"
        for it in json.load(open(fp)): att.add(it["conflated_id"])
    assert att, "attempt records loaded but empty"
    all_rows = con.execute(
        "SELECT conflated_id, name FROM venue_profiles WHERE is_queryable").fetchall()
    never_names = {n for cid, n in all_rows if cid not in att}
    assert never_names, "never-attempted set is empty, which contradicts probe 1"

    print(f"  runs loaded: " + ", ".join(f"{k}={len(v)}" for k, v in runs.items()))
    print(f"  never-attempted venues (excluded in the 'without' variant): {len(never_names)}\n")

    # FREEZE 1.5 stability gate
    print("  STABILITY (FREEZE 1.5: mean J >= 0.70, median >= 0.90)")
    print(f"  {'arm':6} {'runs':>5} {'mean J':>8} {'median J':>9}  split")
    ok = {}
    for arm in ARMS:
        if not runs.get(arm): continue
        m, md, r = split_half(runs[arm], ids)
        if m is None: print(f"  {arm:6} {len(runs[arm]):5}      n/a       n/a  too few runs"); continue
        # FREEZE 1.5 reinstated now that option C makes 5-vs-5 available for the
        # three arms it funded. An arm measurable only at a narrower split cannot
        # be judged against a bar calibrated at 5-vs-5, so it is marked UNGATED
        # rather than passed or failed.
        if r != 5:
            ok[arm] = None
            verdict = f"UNGATED, only {r}v{r} available"
        else:
            ok[arm] = (m >= 0.70 and md >= 0.90)
            verdict = "PASS" if ok[arm] else f"FAIL (mean {m:.3f} vs 0.70, median {md:.3f} vs 0.90)"
        print(f"  {arm:6} {len(runs[arm]):5} {m:8.3f} {md:9.3f}  {verdict}")

    # FREEZE 1.6 covariate
    print("\n  UNSCORED COVARIATE (FREEZE 1.6)")
    for arm in ARMS:
        if not runs.get(arm) or arm == "A2": continue
        u = sum(1 for r in runs[arm] for q in ids if r.get(q, {}).get("l4b") is None)
        print(f"  {arm:6} unscored query-runs: {u}/{len(runs[arm])*len(ids)}")
    if runs.get("A2"):
        ur = sum(len(r[q].get("unresolved", [])) for r in runs["A2"] for q in ids if q in r)
        print(f"  A2     unresolved venue names: {ur}")

    # FREEZE 1.7 metric, paired per query (1.8)
    # The good set has to be built BOTH ways. Built from venues only, it can never
    # contain an event, so a secondary figure computed against it is vacuous: it
    # returns the primary exactly. The secondary needs a denominator that includes
    # the event records A0 judged good.
    def _good(include_events):
        g = {}
        for q in ids:
            c = collections.Counter()
            for r in runs["A0"]:
                d = r.get(q, {})
                if d.get("l4b") in (4, 5):
                    items = set(d.get("venues", []))
                    if include_events: items |= set(d.get("noid", []))
                    c.update(items)
            need = len(runs["A0"]) / 2
            g[q] = {v for v, n in c.items() if n > need}
        return g
    good0 = _good(False)
    good0_e = _good(True)
    tot_good = sum(len(v) for v in good0.values())
    tot_good_e = sum(len(v) for v in good0_e.values())
    _ev = sum(len(r.get(q,{}).get("noid",[])) for r in runs["A0"] for q in ids)
    print(f"\n  event records in A0 runs: {_ev} across {len(runs['A0'])*len(ids)} query-runs")
    print(f"\n  A0 good-answer set (judged 4 or 5, majority rule): {tot_good} venue-query pairs")
    print(f"  A0 good set INCLUDING event records: {tot_good_e} pairs "
          f"(+{tot_good_e-tot_good} events, {100*(tot_good_e-tot_good)/tot_good_e:.1f}% of the secondary denominator)")

    print("\n  METRIC (FREEZE 1.7): share of A0 good answers unreachable under the arm")
    print("  PRIMARY = venues only (FREEZE 1.7). SECONDARY = events counted (amendment 4).")
    print(f"  {'arm':6} {'PRIMARY':>10} {'excl. 81':>10} {'SECONDARY':>12}  n_reachable")
    rows = []
    for arm in ARMS:
        if arm == "A0" or not runs.get(arm): continue
        st = ok.get(arm)
        if st is False:
            print(f"  {arm:6} {'--':>10} {'--':>10}  NOT COMPARED, failed 1.5"); continue
        tag = "" if st else "  [ungated]"
        lost = kept = lost_x = kept_x = 0
        lost_e = kept_e = 0
        for q in ids:
            reach_e = majority(runs[arm], q, include_events=True)
            for v in good0_e[q]:
                if v in reach_e: kept_e += 1
                else: lost_e += 1
            reach = majority(runs[arm], q)
            for v in good0[q]:
                if v in reach: kept += 1
                else: lost += 1
                if v in never_names: continue
                if v in reach: kept_x += 1
                else: lost_x += 1
        a_all = lost/(lost+kept) if (lost+kept) else 0
        a_x  = lost_x/(lost_x+kept_x) if (lost_x+kept_x) else 0
        a_e  = lost_e/(lost_e+kept_e) if (lost_e+kept_e) else 0
        rows.append((arm, a_all, a_x, kept))
        print(f"  {arm:6} {100*a_all:9.1f}% {100*a_x:9.1f}% {100*a_e:11.1f}%  {kept}{tag}")
    if a.out:
        Path(a.out).write_text(json.dumps({"stability": ok, "metric": rows}, indent=1))

if __name__ == "__main__":
    main()
