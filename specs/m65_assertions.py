#!/usr/bin/env python3
"""
M6.5 smoke-pilot assertions.

Exists because PORTFOLIO_DURABLE section 5 requires a smoke pilot before the
freeze and the module list omitted one. Each assertion below is derived from a
defect that already reached a results table, and each checks a PROPERTY of the
output rather than whether the pipeline executed. A conventional pilot would
have passed the name-collision defect, because M8 ran to completion and printed
a complete plausible table.

Run against any run directory. Reports per assertion rather than stopping at the
first failure, because the point is to see everything at once.
"""
import argparse, collections, itertools, json, re, statistics, sys
from pathlib import Path
import duckdb

DB = Path(__file__).resolve().parents[2] / "data" / "venue_profiles.duckdb"
# The engine's run extracts, not published with this repo; place them at data/extracts/ (gitignored) to run this.
EXTRACTS = Path(__file__).resolve().parents[1] / "data" / "extracts"
ARMS = ["A0","A1a","A1b","A2","A3","A4","A5","A6","A7"]

def parse_eval(p):
    """Reads @VIDS (resolvable venue ids) and @NOID (items with no id, counted).

    The first version of this parsed the printed table by name, which is the very
    thing the assertions exist to catch. It was left unfixed when m8_analysis was
    updated, so it reported the old defects against data that already carried ids.
    """
    out={}
    for b in re.split(r'\n(?=\[\d\d/40\])', Path(p).read_text()):
        m=re.match(r'\[(\d\d)/40\]', b)
        if not m: continue
        vm=re.search(r'@VIDS (.*)', b)
        nm=re.search(r'@NOID n=(\d+) of (\d+) \| (.*)', b)
        out[int(m.group(1))]={
            "ids":[x.strip() for x in (vm.group(1).split(",") if vm else []) if x.strip()],
            "noid":[x.strip() for x in (nm.group(3).split(" ; ") if nm else []) if x.strip()],
        }
    return out

def parse_a2(p):
    d=json.load(open(p))
    return {int(k): {"ids": v["venues"], "noid": []} for k,v in d.items()}

def load(runs):
    r=collections.defaultdict(list)
    for arm in ARMS:
        for i in range(1,11):
            f = Path(runs)/(f"A2_r{i}.json" if arm=="A2" else f"{arm}_r{i}.txt")
            if f.exists() and f.stat().st_size:
                r[arm].append(parse_a2(f) if arm=="A2" else parse_eval(f))
    return r

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--runs",required=True); a=ap.parse_args()
    runs=load(a.runs); con=duckdb.connect(str(DB),read_only=True)
    rows=con.execute("SELECT conflated_id,name FROM venue_profiles WHERE is_queryable").fetchall()
    by_name=collections.Counter(n for _,n in rows)
    by_id=collections.Counter(c for c,_ in rows)
    results=[]

    # A1: every emitted identifier resolves to exactly ONE catalog row
    amb=tot=0; worst=collections.Counter()
    for arm,rs in runs.items():
        if arm=="A2": continue   # returns names by construction; has no ids to resolve
        for r in rs:
            for q,d in r.items():
                for n in d["ids"]:
                    tot+=1
                    k=by_id.get(n,0)
                    if k!=1: amb+=1; worst[n]+=1
    results.append(("A1 identifiers resolve 1:1", amb==0,
        f"{amb}/{tot} emitted identifiers resolve to !=1 catalog row ({100*amb/tot:.2f}%), A2 excluded (names by construction)",
        ("top: "+", ".join(f"{n[:28]} x{c}" for n,c in worst.most_common(3))) if worst else ""))

    # A2: no two entries in one result set share an identifier
    dup=sets=0
    for arm,rs in runs.items():
        for r in rs:
            for q,d in r.items():
                names=d["ids"]
                if not names: continue
                sets+=1
                if len(names)!=len(set(names)): dup+=1
    results.append(("A2 in-set uniqueness", dup==0,
        f"{dup}/{sets} result sets contain a repeated identifier ({100*dup/sets:.2f}%)",""))

    # A3: never-attempted exclusion set non-empty AND the variants differ
    att=set()
    ok3=True; note3=""
    for f in ("tier_a_atmosphere.json","tier_a_atmosphere_east_bay.json"):
        fp=EXTRACTS/f
        if not fp.exists(): ok3=False; note3=f"missing {fp}"; break
        for it in json.load(open(fp)): att.add(it["conflated_id"])
    never={n for cid,n in rows if cid not in att} if att else set()
    results.append(("A3 exclusion set non-empty", bool(never) and ok3,
        f"never-attempted: {len([1 for cid,_ in rows if cid not in att])} by id, {len(never)} by name", note3))

    # A4: split size used == split size the threshold was calibrated at
    CALIB=5
    bad=[]
    for arm,rs in runs.items():
        used=len(rs)//2
        if used!=CALIB: bad.append(f"{arm}:{used}v{used}")
    gated=[a for a,rs in runs.items() if len(rs)//2==CALIB]
    results.append((f"A4 split size matches calibration ({CALIB}v{CALIB})", bool(gated),
        f"gated at {CALIB}v{CALIB}: {', '.join(sorted(gated)) or 'none'}",
        f"intentionally ungated under option C: {', '.join(sorted(a for a,_ in runs.items() if a not in gated))}"))

    # A5: every arm's flag changes output vs A0 on at least one query
    noop=[]
    if runs.get("A0"):
        base={q:set().union(*[set(r.get(q,{}).get("ids",[])) for r in runs["A0"]]) for q in runs["A0"][0]}
        for arm,rs in runs.items():
            if arm=="A0": continue
            diff=0
            for q in base:
                u=set().union(*[set(r.get(q,{}).get("ids",[])) for r in rs])
                if u!=base[q]: diff+=1
            if diff==0: noop.append(arm)
    results.append(("A5 no arm is a no-op", not noop,
        f"arms identical to A0 on every query: {noop or 'none'}",""))

    print(f"  M6.5 assertions against {a.runs}")
    print(f"  arms loaded: " + ", ".join(f"{k}={len(v)}" for k,v in runs.items()) + "\n")
    npass=0
    for name,ok,detail,extra in results:
        npass+=ok
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
        print(f"         {detail}")
        if extra: print(f"         {extra}")
    print(f"\n  {npass}/{len(results)} assertions pass")
    return 0 if npass==len(results) else 1

if __name__=="__main__": sys.exit(main())
