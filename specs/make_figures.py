#!/usr/bin/env python3
"""Build the piece's figures from the published CSVs alone.

Every plotted number is recomputed here from derived/, the same files
specs/verify_published.py checks. Nothing is typed in by hand. The figures
follow the house spec: SVG, colors and fonts by CSS variable with a fallback
so the file also renders standalone, one value axis, no series palette, and
var(--accent) on at most one mark per figure.

    python3 specs/make_figures.py
    python3 specs/make_figures.py --verify   # re-render and check, writes nothing

Writes docs/figures/fig-2-convergence.svg and docs/figures/fig-3-arms.svg,
and prints every plotted number so the captions can be checked against it.
It also writes a .site.svg (640 wide) and .narrow.svg (320 wide) variant of
each of the three figures, at 13px. --verify requires the three exports to
match their pinned hashes and every variant to match a fresh render, checks
the house rules on each variant, then injects faults to show the checks bite.
"""
import collections
import csv
import math
import pathlib
import random

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "derived"
OUT = ROOT / "docs" / "figures"

# Query bootstrap. The 186 good-answer pairs come from 28 queries, so pairs
# are not independent; resampling queries is what respects that. The seed and
# replicate count are fixed so the interval is the same on every run.
SEED, REPS = 20261011, 10_000

STYLE = """<style>
text{font-size:11.5px}
text{font-family:var(--font-mono,ui-monospace,SFMono-Regular,Menlo,Consolas,monospace)}
.ink{fill:var(--ink,#1f2328)}
.muted{fill:var(--ink-muted,#59636e)}
.acc{fill:var(--accent,#9a3412)}
.s-ink{stroke:var(--ink,#1f2328)}
.s-muted{stroke:var(--ink-muted,#59636e)}
.s-line{stroke:var(--line,#d1d9e0)}
.s-acc{stroke:var(--accent,#9a3412)}
</style>"""


def rows(name):
    with open(D / name, newline="") as f:
        return list(csv.DictReader(f))


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# --- data: share of good answers lost, with a query-bootstrap interval ------
def arm_losses():
    per = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
    for r in rows("arm_reachability.csv"):
        cell = per[r["arm"]][r["qid"]]
        cell[0] += 1
        cell[1] += r["reachable"] == "0"
    qids = sorted(per["A0"], key=int)
    rng = random.Random(SEED)
    samples = [[rng.choice(qids) for _ in qids] for _ in range(REPS)]

    def share(arm, qs):
        d = per[arm]
        return 100.0 * sum(d[q][1] for q in qs) / sum(d[q][0] for q in qs)

    out = {}
    for arm in per:
        boot = sorted(share(arm, s) for s in samples)
        out[arm] = (share(arm, qids), boot[int(0.025 * REPS) - 1], boot[int(0.975 * REPS) - 1])
    return out, len(qids)


# --- data: venues a query can return, by number of identical runs -----------
def union_curve():
    """Expected union size per query after k of the ten A0 runs, averaged over
    every subset of k runs. A pair seen in m of 10 runs is in a random k-subset's
    union with probability 1 - C(10-m, k) / C(10, k), so the average over all
    subsets is exact and does not depend on run order."""
    app = rows("a0_appearance_counts.csv")
    nq = len({r["qid"] for r in app})
    curve = []
    for k in range(1, 11):
        tot = sum(1 - math.comb(10 - int(r["runs_appeared_of_10"]), k) / math.comb(10, k) for r in app)
        curve.append(tot / nq)
    return curve, nq, len(app)


# --- figure 3 ----------------------------------------------------------------
LABELS = {
    "A0": "A0  baseline",
    "A7": "A7  cluster layer",
    "A1a": "A1a strict filter restored",
    "A3": "A3  SQL hard filter",
    "A4": "A4  semantic matching",
    "A6": "A6  L3 scoring and re-sort",
    "A5": "A5  query interpretation",
    "A2": "A2  single pass over index",
    "A1b": "A1b strict filter, faithful",
}
GATE = {"A0": "passed", "A1a": "passed", "A1b": "failed"}


def arm_grid(X, top, rh, n, axis_y):
    """Grid lines for the arm chart. The first row (A0) and the last (A1b) carry text inside the plot area, so the
    lines run only through the rows between them, with a short stub at the axis; no line crosses a label."""
    out = []
    for t in range(0, 101, 20):
        out.append(f'<line x1="{X(t):.1f}" y1="{top + rh}" x2="{X(t):.1f}" y2="{top + rh * (n - 1)}" class="s-line" stroke-width="1"/>')
        out.append(f'<line x1="{X(t):.1f}" y1="{axis_y - 6}" x2="{X(t):.1f}" y2="{axis_y}" class="s-line" stroke-width="1"/>')
    return out


def fig_arms(loss, nq):
    order = ["A0"] + sorted((a for a in loss if a not in ("A0", "A1b")), key=lambda a: loss[a][0]) + ["A1b"]
    W, top, rh = 760, 18, 30
    x0, x1 = 270, 530
    H = top + rh * len(order) + 46
    X = lambda v: x0 + (x1 - x0) * v / 100.0
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'role="img" aria-label="Share of good answers lost when one layer is removed, per arm, with 95% query-bootstrap intervals">',
         STYLE]
    axis_y = top + rh * len(order) + 4
    s += arm_grid(X, top, rh, len(order), axis_y)
    for t in range(0, 101, 20):
        s.append(f'<text x="{X(t):.1f}" y="{axis_y + 16}" class="muted" text-anchor="middle">{t}%</text>')
    s.append(f'<text x="{(x0 + x1) / 2:.1f}" y="{axis_y + 34}" class="muted" text-anchor="middle">'
             f'share of the 186 good answers made unreachable</text>')
    for i, arm in enumerate(order):
        y = top + rh * i + rh / 2
        gate = GATE.get(arm, "ungated")
        s.append(f'<text x="{x0 - 12}" y="{y + 4:.1f}" class="ink" text-anchor="end">{esc(LABELS[arm])}</text>')
        if arm == "A1b":
            s.append(f'<text x="{X(0):.1f}" y="{y + 4:.1f}" class="muted">not compared: failed the stability gate</text>')
            continue
        pt, lo, hi = loss[arm]
        emph = arm == "A5"
        dot, stroke = ("acc", "s-acc") if emph else ("ink", "s-ink")
        if arm == "A0":
            s.append(f'<circle cx="{X(0):.1f}" cy="{y:.1f}" r="4" class="muted"/>')
            s.append(f'<text x="{X(0) + 12:.1f}" y="{y + 4:.1f}" class="muted">0 by definition</text>')
            continue
        s.append(f'<line x1="{X(lo):.1f}" y1="{y:.1f}" x2="{X(hi):.1f}" y2="{y:.1f}" class="{stroke}" stroke-width="1.5"/>')
        for v in (lo, hi):
            s.append(f'<line x1="{X(v):.1f}" y1="{y - 5:.1f}" x2="{X(v):.1f}" y2="{y + 5:.1f}" class="{stroke}" stroke-width="1.5"/>')
        s.append(f'<circle cx="{X(pt):.1f}" cy="{y:.1f}" r="4.5" class="{dot}"/>')
        s.append(f'<text x="{x1 + 12}" y="{y + 4:.1f}" class="{"ink" if gate == "passed" or emph else "muted"}">'
                 f'{pt:.1f}% [{lo:.1f}, {hi:.1f}] {gate}</text>')
    s.append("</svg>")
    return "\n".join(s) + "\n"


# --- figure 2 ----------------------------------------------------------------
def fig_convergence(curve):
    W, H = 720, 330
    x0, x1, y0, y1 = 70, 600, 280, 30
    ymax = 16
    X = lambda k: x0 + (x1 - x0) * (k - 1) / 9.0
    Y = lambda v: y0 - (y0 - y1) * v / ymax
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'role="img" aria-label="Mean venues a query can return, by number of identical runs, 1 to 10">',
         STYLE]
    for v in range(0, ymax + 1, 4):
        s.append(f'<line x1="{x0}" y1="{Y(v):.1f}" x2="{x1}" y2="{Y(v):.1f}" class="s-line" stroke-width="1"/>')
        s.append(f'<text x="{x0 - 10}" y="{Y(v) + 4:.1f}" class="muted" text-anchor="end">{v}</text>')
    for k in range(1, 11):
        s.append(f'<text x="{X(k):.1f}" y="{y0 + 18}" class="muted" text-anchor="middle">{k}</text>')
    s.append(f'<text x="{(x0 + x1) / 2:.1f}" y="{y0 + 38}" class="muted" text-anchor="middle">identical runs</text>')
    s.append(f'<text x="{x0 - 50}" y="{y1 - 12}" class="muted">venues per query, mean of 40</text>')
    pts = " ".join(f"{X(k):.1f},{Y(v):.1f}" for k, v in enumerate(curve, 1))
    s.append(f'<polyline points="{pts}" fill="none" class="s-ink" stroke-width="1.5"/>')
    for k, v in enumerate(curve, 1):
        cls = "acc" if k == 1 else "ink"
        s.append(f'<circle cx="{X(k):.1f}" cy="{Y(v):.1f}" r="{4.5 if k == 1 else 3.5}" class="{cls}"/>')
    cap = 100.0 * curve[0] / curve[-1]
    s.append(f'<text x="{X(1) + 12:.1f}" y="{Y(curve[0]) + 22:.1f}" class="ink">1 run: {curve[0]:.2f}, {cap:.1f}% of ten</text>')
    s.append(f'<text x="{X(10) + 10:.1f}" y="{Y(curve[-1]) + 4:.1f}" class="ink">{curve[-1]:.2f}</text>')
    s.append("</svg>")
    return "\n".join(s) + "\n"



# --- site (640) and narrow (320) variants ------------------------------------
# The exports above stay exactly as committed; fig 1 is hand-drawn and has no
# generator, so all three are pinned by hash and --verify checks the pins.
# Variants are drawn fresh at 13px, the site's mono label size, so the site
# variant shows them at 1:1. Width is budgeted at 7.8px per character (0.6em).
# Narrow variants restructure rather than shrink: labels go above whiskers,
# long lines wrap. A label is never shortened unless it carries its full text
# in data-full; --verify checks that every export label survives in the
# variants, so a silent truncation fails.
EXPORT_SHA256 = {
    "fig-1-layers.svg": "e9bab4d59f04e25130bcc0fa9a50a1f82f62eeb2d3306360ca7abbffa7282193",
    "fig-2-convergence.svg": "230c57f24c6882ab0bbfe6ac2da6632e76943e8cb4ff95a206f107e8de628632",
    "fig-3-arms.svg": "de080e4e03f2a0b6c61403cdd2c003ce19546f4b43545318923b0403215ca889",
}
# The site's light-mode values. The exports predate them and keep their own
# fallbacks, since they are pinned; only the variants are held to these.
TOKENS = {"ink": "#1d1c1a", "ink-muted": "#55524c", "line": "#dfddd7", "accent": "#8e3041"}
FS, CHAR_W = 13, 7.8
VSTYLE = f"""<style>
text{{font-size:{FS}px}}
text{{font-family:var(--font-mono,ui-monospace,SFMono-Regular,Menlo,Consolas,monospace)}}
.ink{{fill:var(--ink,{TOKENS["ink"]})}}
.muted{{fill:var(--ink-muted,{TOKENS["ink-muted"]})}}
.acc{{fill:var(--accent,{TOKENS["accent"]})}}
.s-ink{{stroke:var(--ink,{TOKENS["ink"]})}}
.s-muted{{stroke:var(--ink-muted,{TOKENS["ink-muted"]})}}
.s-line{{stroke:var(--line,{TOKENS["line"]})}}
.s-acc{{stroke:var(--accent,{TOKENS["accent"]})}}
</style>"""
VARIANT_WIDTH = {"site": 640, "narrow": 320}


def wrap(s, chars):
    lines = []
    for w in s.split(" "):
        if lines and len(lines[-1]) + 1 + len(w) <= chars:
            lines[-1] += " " + w
        else:
            lines.append(w)
    return lines


def txt(x, y, s, cls, anchor=None, weight=None, full=None):
    a = f' text-anchor="{anchor}"' if anchor else ""
    a += f' font-weight="{weight}"' if weight else ""
    a += f' data-full="{esc(full).replace(chr(34), "&quot;")}"' if full else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}"{a}>{esc(s)}</text>'


def vsvg(fid, W, H, title, desc, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-labelledby="{fid}-t {fid}-d">\n<title id="{fid}-t">{esc(title)}</title>\n'
            f'<desc id="{fid}-d">{esc(desc)}</desc>\n{VSTYLE}\n' + "\n".join(body) + "\n</svg>\n")


# Fig 1. Transcribed from the hand-drawn export; --verify checks every string
# here against fig-1-layers.svg, in order, so the two cannot drift.
LAYERS = [
    ("Query interpretation", "one model call parses the query into structured fields", "A5"),
    ("Routing", "name matching, or contextual matching", None),
    ("SQL hard filter", "structural and Google-sourced constraints only", "A3"),
    ("Semantic matching", "embedding similarity, plus content-native expansion", "A4"),
    ("Cluster layer", "membership scoring and a 1.15x boost", "A7"),
    ("L3 scoring and re-sort", "18 blend variants, then 10 multipliers", "A6"),
]
FIG1_IN, FIG1_OUT = "query in", "ranked venues out"
FIG1_FOOT = ["Two further arms are not single cuts: A1a and A1b restore a removed filter,",
             "A2 replaces the whole stack with one model call."]
FIG1_TITLE = "The layer stack, and where each arm cuts"
FIG1_DESC = ("Diagram of the engine's six layers in query order: " +
             "; ".join(f"{n}, removed by {a}" if a else f"{n}, not cut by a single arm" for n, _, a in LAYERS) +
             ". " + " ".join(FIG1_FOOT) + " The diagram plots no data.")


def fig1_variant(fid, W, bx, bw, dash, foot):
    chars = int((bw - 28) // CHAR_W)
    y = 18
    s = [f'<defs><marker id="{fid}-arrow" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">'
         f'<path d="M0,0 L7,3.5 L0,7 z" class="muted"/></marker></defs>',
         txt(bx, y, FIG1_IN, "muted")]
    ax = bx + len(FIG1_IN) * CHAR_W + 8
    s.append(f'<path d="M{ax:.1f} {y - 4.5} L{ax + 24:.1f} {y - 4.5}" class="s-muted" stroke-width="1.4" marker-end="url(#{fid}-arrow)"/>')
    y += 14
    for i, (name, sub, arm) in enumerate(LAYERS):
        lines = wrap(sub, chars)
        h = 30 + 17 * len(lines)
        s.append(f'<rect x="{bx}" y="{y}" width="{bw}" height="{h}" rx="5" fill="none" class="s-line"/>')
        s.append(txt(bx + 14, y + 20, name, "ink", weight="600"))
        s += [txt(bx + 14, y + 38 + 17 * j, ln, "muted") for j, ln in enumerate(lines)]
        if arm:
            s.append(f'<path d="M{bx + bw + 4} {y + 24} L{bx + bw + 4 + dash} {y + 24}" class="s-ink" stroke-width="1.6" stroke-dasharray="3 3"/>')
            s.append(txt(bx + bw + 10 + dash, y + 28.5, arm, "ink", weight="600"))
        if i < len(LAYERS) - 1:
            s.append(f'<path d="M{bx + bw / 2:.1f} {y + h} L{bx + bw / 2:.1f} {y + h + 12}" class="s-line" stroke-width="1.4"/>')
        y += h + 12
    s.append(txt(bx, y + 8, FIG1_OUT, "muted"))
    y += 24
    s.append(f'<line x1="{bx}" y1="{y}" x2="{W - bx}" y2="{y}" class="s-line"/>')
    for j, ln in enumerate(foot):
        s.append(txt(bx, y + 20 + 17 * j, ln, "muted"))
    return vsvg(fid, W, y + 20 + 17 * (len(foot) - 1) + 10, FIG1_TITLE, FIG1_DESC, s)


# Fig 2.
FIG2_TITLE = "Venues a query can return, by number of identical runs"


def fig2_desc(curve):
    return (f"Line chart of the mean number of venues a query can return after 1 to 10 identical runs, over 40 queries: "
            + ", ".join(f"{k} {v:.2f}" for k, v in enumerate(curve, 1))
            + f". One run reaches {100.0 * curve[0] / curve[-1]:.1f}% of ten, and the curve is still rising at ten.")


def fig2_variant(fid, curve, W, x0, x1, ytop, ybot, narrow):
    ymax = 16
    X = lambda k: x0 + (x1 - x0) * (k - 1) / 9.0
    Y = lambda v: ybot - (ybot - ytop) * v / ymax
    s = []
    for v in range(0, ymax + 1, 4):
        s.append(f'<line x1="{x0}" y1="{Y(v):.1f}" x2="{x1}" y2="{Y(v):.1f}" class="s-line" stroke-width="1"/>')
        s.append(txt(x0 - 8, Y(v) + 4.5, str(v), "muted", "end"))
    for k in range(1, 11):
        s.append(txt(X(k), ybot + 20, str(k), "muted", "middle"))
    s.append(txt((x0 + x1) / 2, ybot + 40, "identical runs", "muted", "middle"))
    s.append(txt(8, 16, "venues per query, mean of 40", "muted"))
    pts = " ".join(f"{X(k):.1f},{Y(v):.1f}" for k, v in enumerate(curve, 1))
    s.append(f'<polyline points="{pts}" fill="none" class="s-ink" stroke-width="1.5"/>')
    cap = 100.0 * curve[0] / curve[-1]
    for k, v in enumerate(curve, 1):
        tip = f"{k} run{'s' if k > 1 else ''}: {v:.2f} venues per query" + (f", {cap:.1f}% of the {curve[-1]:.2f} that ten runs reach" if k == 1 else "")
        if k == 1:
            s.append(f'<circle cx="{X(k):.1f}" cy="{Y(v):.1f}" r="4.5" class="acc" data-emphasis="single run"><title>{esc(tip)}</title></circle>')
        else:
            s.append(f'<circle cx="{X(k):.1f}" cy="{Y(v):.1f}" r="3.5" class="ink"><title>{esc(tip)}</title></circle>')
    s.append(txt(X(1) + 12, Y(curve[0]) + 24, f"1 run: {curve[0]:.2f}, {cap:.1f}% of ten", "ink"))
    if narrow:   # no room right of the last point: the end value sits above it
        s.append(txt(X(10), Y(curve[-1]) - 12, f"{curve[-1]:.2f}", "ink", "end"))
    else:
        s.append(txt(X(10) + 10, Y(curve[-1]) + 4.5, f"{curve[-1]:.2f}", "ink"))
    return vsvg(fid, W, ybot + 54, FIG2_TITLE, fig2_desc(curve), s)


# Fig 3.
FIG3_TITLE = "Share of good answers lost when one layer is removed, per arm, with 95% intervals over queries"
FIG3_AXIS = "share of the 186 good answers made unreachable"


def arm_order(loss):
    return ["A0"] + sorted((a for a in loss if a not in ("A0", "A1b")), key=lambda a: loss[a][0]) + ["A1b"]


def arm_value(loss, arm):
    pt, lo, hi = loss[arm]
    return f"{pt:.1f}% [{lo:.1f}, {hi:.1f}] {GATE.get(arm, 'ungated')}"


def fig3_desc(loss):
    rows_ = [f"{' '.join(LABELS[a].split())} {arm_value(loss, a)}" for a in arm_order(loss) if a not in ("A0", "A1b")]
    return ("Dot-and-whisker chart, one row per arm, of the share of 186 good answers made unreachable, with 95% query-bootstrap intervals. "
            "A0 baseline, 0 by definition; " + "; ".join(rows_) + "; A1b not compared, it failed the stability gate.")


def arm_mark(loss, arm, X, y):
    """One dot-and-whisker, grouped so its title covers the whole mark and the accent counts once."""
    pt, lo, hi = loss[arm]
    name = " ".join(LABELS[arm].split())
    emph = arm == "A5"
    dot, stroke = ("acc", "s-acc") if emph else ("ink", "s-ink")
    tip = f"{name}: {pt:.1f}% of the 186 good answers unreachable, 95% interval {lo:.1f} to {hi:.1f}, {GATE.get(arm, 'ungated')}"
    g = [f'<g class="mark"{" data-emphasis=" + chr(34) + "A5, query interpretation" + chr(34) if emph else ""}><title>{esc(tip)}</title>',
         f'<line x1="{X(lo):.1f}" y1="{y:.1f}" x2="{X(hi):.1f}" y2="{y:.1f}" class="{stroke}" stroke-width="1.5"/>']
    for v in (lo, hi):
        g.append(f'<line x1="{X(v):.1f}" y1="{y - 5:.1f}" x2="{X(v):.1f}" y2="{y + 5:.1f}" class="{stroke}" stroke-width="1.5"/>')
    g.append(f'<circle cx="{X(pt):.1f}" cy="{y:.1f}" r="4.5" class="{dot}"/></g>')
    return "\n".join(g)


def value_cls(arm):
    return "ink" if GATE.get(arm) == "passed" or arm == "A5" else "muted"


def fig3_site(fid, loss, W=640, x0=228, x1=420):
    order = arm_order(loss)
    top, rh = 18, 30
    X = lambda v: x0 + (x1 - x0) * v / 100.0
    axis_y = top + rh * len(order) + 4
    s = []
    s += arm_grid(X, top, rh, len(order), axis_y)
    for t in range(0, 101, 20):
        s.append(txt(X(t), axis_y + 18, f"{t}%", "muted", "middle"))
    s.append(txt((x0 + x1) / 2, axis_y + 38, FIG3_AXIS, "muted", "middle"))
    for i, arm in enumerate(order):
        y = top + rh * i + rh / 2
        s.append(txt(x0 - 12, y + 4.5, LABELS[arm], "ink", "end"))
        if arm == "A1b":
            s.append(txt(X(0), y + 4.5, "not compared: failed the stability gate", "muted"))
        elif arm == "A0":
            s.append(f'<circle cx="{X(0):.1f}" cy="{y:.1f}" r="4" class="muted"><title>A0 baseline: 0 by definition</title></circle>')
            s.append(txt(X(0) + 12, y + 4.5, "0 by definition", "muted"))
        else:
            s.append(arm_mark(loss, arm, X, y))
            s.append(txt(x1 + 12, y + 4.5, arm_value(loss, arm), value_cls(arm)))
    return vsvg(fid, W, axis_y + 52, FIG3_TITLE, fig3_desc(loss), s)


def fig3_narrow(fid, loss, W=320, x0=16, x1=300):
    """Each row puts its name, then its value, on lines above the whisker; the grid runs only through whisker bands."""
    order = arm_order(loss)
    top, rh = 8, 52
    X = lambda v: x0 + (x1 - x0) * v / 100.0
    axis_y = top + rh * len(order) - 8
    s = []
    for i, arm in enumerate(order):
        yt = top + rh * i + 14
        yw = yt + 30
        s.append(txt(8, yt, LABELS[arm], "ink"))
        if arm == "A1b":
            s.append(txt(8, yt + 17, "not compared: failed the stability gate", "muted"))
            continue
        s += [f'<line x1="{X(t):.1f}" y1="{yw - 9}" x2="{X(t):.1f}" y2="{yw + 9}" class="s-line" stroke-width="1"/>' for t in range(0, 101, 20)]
        if arm == "A0":
            s.append(txt(8, yt + 17, "0 by definition", "muted"))
            s.append(f'<circle cx="{X(0):.1f}" cy="{yw:.1f}" r="4" class="muted"><title>A0 baseline: 0 by definition</title></circle>')
        else:
            s.append(txt(8, yt + 17, arm_value(loss, arm), value_cls(arm)))
            s.append(arm_mark(loss, arm, X, yw))
    s += [f'<line x1="{X(t):.1f}" y1="{axis_y - 6}" x2="{X(t):.1f}" y2="{axis_y}" class="s-line" stroke-width="1"/>' for t in range(0, 101, 20)]
    s += [txt(X(t), axis_y + 18, f"{t}%", "muted", "middle") for t in range(0, 101, 20)]
    lines = wrap(FIG3_AXIS, int((W - 16) // CHAR_W))
    s += [txt(W / 2, axis_y + 40 + 17 * j, ln, "muted", "middle") for j, ln in enumerate(lines)]
    return vsvg(fid, W, axis_y + 40 + 17 * (len(lines) - 1) + 12, FIG3_TITLE, fig3_desc(loss), s)


def variants(loss, curve):
    return {
        "fig-1-layers.site.svg": fig1_variant("fig1-site", 640, 16, 540, 22, FIG1_FOOT),
        "fig-1-layers.narrow.svg": fig1_variant("fig1-narrow", 320, 8, 262, 18, wrap(" ".join(FIG1_FOOT), 38)),
        "fig-2-convergence.site.svg": fig2_variant("fig2-site", curve, 640, 44, 584, 30, 262, False),
        "fig-2-convergence.narrow.svg": fig2_variant("fig2-narrow", curve, 320, 32, 304, 44, 224, True),
        "fig-3-arms.site.svg": fig3_site("fig3-site", loss),
        "fig-3-arms.narrow.svg": fig3_narrow("fig3-narrow", loss),
    }


def renders():
    loss, nq = arm_losses()
    curve, _, _ = union_curve()
    out = {"fig-2-convergence.svg": fig_convergence(curve), "fig-3-arms.svg": fig_arms(loss, nq)}
    out.update(variants(loss, curve))
    return out


# --- checks --------------------------------------------------------------------
SVGNS = "{http://www.w3.org/2000/svg}"


def base_of(fname):
    return fname.split(".")[0] + ".svg"


def caption_for(fname, captions):
    sec = [c for c in captions.split("\n## ") if f"`{base_of(fname)}`" in c.split("\n")[0]]
    return sec[0] if sec else ""


def text_items(root):
    return [("".join(t.itertext()), t) for t in root.iter(SVGNS + "text")]


def check_tokens(text, fallbacks=True):
    """Colors only through the house variables, with fallbacks equal to the tokens; fonts only through the stylesheet."""
    import re
    errs = []
    styles = re.findall(r"<style>(.*?)</style>", text, re.S)
    if len(styles) != 1:
        return [f"{len(styles)} <style> blocks, expected 1"]
    css, rest = styles[0], re.sub(r"<style>.*?</style>", "", text, flags=re.S)
    for name, fallback in re.findall(r"var\(--([a-z-]+),([^)]*)\)", css):
        if name == "font-mono":
            continue
        if name not in TOKENS:
            errs.append(f"stylesheet uses --{name}, not a site token")
        elif fallbacks and fallback.strip().lower() != TOKENS[name]:
            errs.append(f"--{name} fallback {fallback.strip()} does not match the token {TOKENS[name]}")
    for prop, val in re.findall(r"(fill|stroke|color)\s*:\s*([^;}]+)", css):
        if not re.fullmatch(r"var\(--[a-z-]+,#[0-9a-f]{6}\)", val.strip()):
            errs.append(f"stylesheet {prop} is {val.strip()}, not a token variable")
    if re.search(r"#[0-9a-fA-F]{3,8}\b(?!\))", re.sub(r"var\([^)]*\)", "", css)):
        errs.append("hex color in the stylesheet outside a var() fallback")
    if re.search(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?\b", rest) or re.search(r"\b(rgb|hsl)a?\(", rest) or "var(" in rest:
        errs.append("color written outside the stylesheet")
    for attr, val in re.findall(r'\s(fill|stroke|color|stop-color)="([^"]*)"', rest):
        if val != "none":
            errs.append(f'{attr}="{val}" outside the stylesheet')
    if re.search(r'\sstyle="', rest) or "font-family" in rest:
        errs.append("inline style or font-family outside the stylesheet")
    return errs


def check_variant(fname, text, captions, base_text):
    import re
    import xml.etree.ElementTree as ET
    errs = check_tokens(text)
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        return errs + [f"not well-formed XML: {e}"]
    variant = fname.split(".")[1]
    vb = [float(v) for v in root.get("viewBox").split()]
    W = vb[2]
    if vb[:2] != [0, 0] or W != VARIANT_WIDTH[variant]:
        errs.append(f"viewBox {root.get('viewBox')}, expected 0 0 {VARIANT_WIDTH[variant]} h")
    if float(root.get("width", -1)) != vb[2] or float(root.get("height", -1)) != vb[3]:
        errs.append("width and height differ from the viewBox, so it does not render at 1:1")
    for tag in ("title", "desc"):
        el = root.find(SVGNS + tag)
        if el is None or not (el.text or "").strip():
            errs.append(f"missing or empty <{tag}>")
        elif el.get("id") not in (root.get("aria-labelledby") or "").split():
            errs.append(f"<{tag}> not referenced by aria-labelledby")
    css = root.find(SVGNS + "style").text
    sizes = re.findall(r"font-size\s*:\s*([\d.]+)px", css) + re.findall(r'font-size="([^"]*)"', text)
    if sizes != [str(FS)]:
        errs.append(f"font sizes {sizes}, expected one {FS}px rule and no overrides")
    if not re.search(r"text\{font-family:var\(--font-mono,", css):
        errs.append("text is not set in var(--font-mono)")
    defined = set(re.findall(r"\.([a-z-]+)\{", css)) | {"mark"}
    for el in root.iter():
        for c in (el.get("class") or "").split():
            if c not in defined:
                errs.append(f"class {c!r} has no rule in the stylesheet")
    # accent: at most one mark, and only the one the caption names
    parent = {c: p for p in root.iter() for c in p}
    def unit(el):
        e = el
        while e is not None:
            if e.tag == SVGNS + "g" and "mark" in (e.get("class") or "").split():
                return e
            e = parent.get(e)
        return el
    units = {}
    for el in root.iter():
        if {"acc", "s-acc"} & set((el.get("class") or "").split()):
            units[id(unit(el))] = unit(el)
    cap = caption_for(fname, captions)
    named = "emphasized" in cap
    if len(units) > 1:
        errs.append(f"{len(units)} accent marks, at most 1 allowed")
    for u in units.values():
        phrase = u.get("data-emphasis")
        if not named:
            errs.append("accent mark, but the caption names no emphasized mark")
        elif not phrase or phrase not in cap:
            errs.append(f"accent mark's data-emphasis {phrase!r} is not named in the caption")
    if named and not units:
        errs.append("the caption names an emphasized mark, but the figure has none")
    # every data mark carries a hover title, on itself or on its group
    for el in root.iter(SVGNS + "circle"):
        if el.find(SVGNS + "title") is None and unit(el).find(SVGNS + "title") is None:
            errs.append(f"data mark without <title> at cx={el.get('cx')}")
    items = text_items(root)
    # wording: nothing shortened without data-full, nothing dropped
    base = ET.fromstring(base_text)
    corpus = " " + " ".join(s for s, _ in text_items(base)) + " "
    titles = " ".join("".join(t.itertext()) for t in root.iter(SVGNS + "title"))
    fulls = [t.get("data-full") for _, t in items if t.get("data-full")]
    for s, t in items:
        f = t.get("data-full")
        if f is not None:
            if f not in corpus and f not in titles and f not in cap:
                errs.append(f"label {s!r}: data-full {f!r} is in no export label, mark title or caption")
        elif f" {s} " not in corpus and not re.search(r"(^| )" + re.escape(s) + r"( |$)", corpus):
            errs.append(f"label {s!r} is not export wording and carries no data-full")
    stream = " ".join(s for s, _ in items)
    for s, _ in text_items(base):
        if s not in stream and not any(s in f for f in fulls):
            errs.append(f"export label {s!r} is missing from the variant")
    return errs



MARGIN = 2   # px every text box keeps from the viewBox edge
ADVANCE = 0.6   # mono advance in em: 7.8px at 13px, as measured for Spline Sans Mono in the browser


def check_layout(text):
    """Every <text> in the file, at 0.6em per character and its own resolved size: inside the viewBox by MARGIN,
    clear of every other text, and crossed by no line, path, arrow, polyline, box border or mark.

    Sizes must be set where a host that inlines the SVG and scopes its rules to the root can still reach them:
    on text itself (a text{} or class rule, or an attribute), never inherited from an svg{} rule on the root."""
    import re
    import xml.etree.ElementTree as ET
    errs = []
    root = ET.fromstring(text)
    css = root.find(SVGNS + "style").text
    if re.search(r"(^|[}\s])svg\s*\{[^}]*font-size", css):
        errs.append("font size set on the root svg{} rule, which an embedding host that scopes rules to the root cannot reach")
    rule = {sel.strip(): float(v) for sel, v in re.findall(r"([.\w-]+)\s*\{[^}]*font-size\s*:\s*([\d.]+)px", css)}
    vx, vy, vw, vh = (float(v) for v in root.get("viewBox").split())
    defs = {id(e) for d in root.iter(SVGNS + "defs") for e in d.iter()}
    boxes = []
    for t in root.iter(SVGNS + "text"):
        s = "".join(t.itertext())
        # CSS precedence: any matching rule beats a presentation attribute, so a rule must not sit over attributes
        css_fs = next((rule["." + c] for c in (t.get("class") or "").split() if "." + c in rule), None) or rule.get("text")
        if css_fs is not None and t.get("font-size") is not None:
            errs.append(f"text {s!r} has font-size=\"{t.get('font-size')}\" overridden by a stylesheet rule at {css_fs:g}px")
        fs = css_fs if css_fs is not None else t.get("font-size")
        if fs is None:
            errs.append(f"text {s!r} has no font size of its own, so it inherits whatever the host page sets")
            continue
        fs = float(fs)
        w, x, y = len(s) * ADVANCE * fs, float(t.get("x")), float(t.get("y"))
        xl = {"start": x, "middle": x - w / 2, "end": x - w}[t.get("text-anchor", "start")]
        b = (xl, y - 0.8 * fs, xl + w, y + 0.2 * fs, s)
        if b[0] < vx + MARGIN or b[2] > vx + vw - MARGIN or b[1] < vy + MARGIN or b[3] > vy + vh - MARGIN:
            errs.append(f"text {s!r} at {fs:g}px leaves the viewBox (less its {MARGIN}px margin): x {b[0]:.1f} to {b[2]:.1f}, y {b[1]:.1f} to {b[3]:.1f}")
        for o in boxes:
            if b[0] < o[2] and o[0] < b[2] and b[1] < o[3] and o[1] < b[3]:
                errs.append(f"text collides with text: {s!r} and {o[4]!r}")
        boxes.append(b)
    segs, discs = [], []   # (x1, y1, x2, y2, what), (x0, y0, x1, y1, what)
    for e in root.iter():
        if id(e) in defs:
            continue
        tag = e.tag[len(SVGNS):]
        f = lambda k: float(e.get(k, 0))
        if tag == "line":
            segs.append((f("x1"), f("y1"), f("x2"), f("y2"), "line"))
        elif tag == "polyline":
            pts = [tuple(map(float, p.split(","))) for p in e.get("points").split()]
            segs += [(a[0], a[1], c[0], c[1], "polyline") for a, c in zip(pts, pts[1:])]
        elif tag == "rect":
            x0, y0, x1, y1 = f("x"), f("y"), f("x") + f("width"), f("y") + f("height")
            if e.get("clip-path") is None:
                segs += [(x0, y0, x1, y0, "box border"), (x1, y0, x1, y1, "box border"), (x0, y1, x1, y1, "box border"), (x0, y0, x0, y1, "box border")]
        elif tag == "circle":
            discs.append((f("cx") - f("r"), f("cy") - f("r"), f("cx") + f("r"), f("cy") + f("r"), "mark"))
        elif tag == "path":
            what = "arrow" if e.get("marker-end") else "path"
            cur, start = None, None
            for cmd, args in re.findall(r"([MLHVZmlhvz])([^MLHVZmlhvz]*)", e.get("d")):
                n = [float(v) for v in re.findall(r"-?[\d.]+", args)]
                nxt = {"M": lambda: (n[0], n[1]), "L": lambda: (n[0], n[1]), "H": lambda: (n[0], cur[1]),
                       "V": lambda: (cur[0], n[0]), "Z": lambda: start}.get(cmd.upper())
                if nxt is None:
                    break
                pt = nxt()
                if cmd.upper() == "M":
                    start = pt
                elif cur is not None:
                    segs.append((cur[0], cur[1], pt[0], pt[1], what))
                cur = pt
            if what == "arrow" and cur is not None:   # the marker head extends past the end point
                discs.append((cur[0] - 1, cur[1] - 4, cur[0] + 7, cur[1] + 4, "arrowhead"))

    def crosses(b, s):   # Liang-Barsky: does segment s enter box b
        x0, y0, x1, y1 = b[0] - 1, b[1] - 1, b[2] + 1, b[3] + 1
        dx, dy, lo, hi = s[2] - s[0], s[3] - s[1], 0.0, 1.0
        for p, q in ((-dx, s[0] - x0), (dx, x1 - s[0]), (-dy, s[1] - y0), (dy, y1 - s[1])):
            if p == 0:
                if q < 0:
                    return False
            elif p < 0:
                lo = max(lo, q / p)
            else:
                hi = min(hi, q / p)
        return lo <= hi
    for b in boxes:
        hit = {s[4] for s in segs if crosses(b, s)} | {d[4] for d in discs if b[0] < d[2] and d[0] < b[2] and b[1] < d[3] and d[1] < b[3]}
        for what in sorted(hit):
            errs.append(f"{what} drawn through text {b[4]!r}")
    return errs

def check_fig1_transcription(base_text):
    """LAYERS, the in/out labels and the footnote must read exactly as the hand-drawn export, in order."""
    import xml.etree.ElementTree as ET
    got = [s for s, _ in text_items(ET.fromstring(base_text))]
    want = [FIG1_IN]
    for name, sub, arm in LAYERS:
        want += [name, sub] + ([arm] if arm else [])
    want += [FIG1_OUT] + FIG1_FOOT
    return [] if got == want else [f"fig 1 transcription differs from fig-1-layers.svg: {got} vs {want}"]


def check_all(files, captions):
    """files: name -> text for the 3 exports and 6 variants. Returns name -> errors."""
    import hashlib
    out = {}
    for name, text in files.items():
        if name in EXPORT_SHA256:
            errs = [] if hashlib.sha256(text.encode()).hexdigest() == EXPORT_SHA256[name] else ["export differs from its pinned hash"]
            errs += check_tokens(text, fallbacks=False)
            if name == "fig-1-layers.svg":
                errs += check_fig1_transcription(text)
        else:
            errs = check_variant(name, text, captions, files[base_of(name)])
        try:
            errs += check_layout(text)
        except Exception as e:   # a malformed file is reported by the checks above
            errs += [] if errs else [f"layout check could not run: {e}"]
        out[name] = errs
    import re
    seen = {}
    for name, text in files.items():
        if name in EXPORT_SHA256:
            continue
        for i in re.findall(r'\sid="([^"]+)"', text):
            if i in seen:
                out[name].append(f"id {i!r} also used in {seen[i]}; inlined on one page they would clash")
            seen.setdefault(i, name)
    return out


FAULTS = [   # (file, find, replace, error the check must raise); each find must occur in the clean render
    ("fig-2-convergence.site.svg", 'class="ink"><title>2 runs', 'fill="#1d1c1a"><title>2 runs', 'fill="#1d1c1a" outside'),
    ("fig-3-arms.site.svg", "var(--accent,#8e3041)", "var(--brand,#8e3041)", "not a site token"),
    ("fig-3-arms.narrow.svg", "var(--ink,#1d1c1a)}", "var(--ink,#1f2328)}", "does not match the token"),
    ("fig-1-layers.site.svg", ".muted{fill:var(--ink-muted,#55524c)}", ".muted{fill:#55524c}", "not a token variable"),
    ("fig-1-layers.narrow.svg", 'class="ink" font-weight="600">A5', 'class="ink" font-size="12" font-weight="600">A5', "font sizes"),
    ("fig-2-convergence.narrow.svg", "text{font-size:13px}", "text{font-size:11.5px}", "font sizes"),
    # the root cause of the site's clipping: size set on svg{}, which a host scoping rules below the root never applies
    ("fig-3-arms.site.svg", "text{font-size:13px}", "svg{font-size:13px}", "root svg{} rule"),
    ("fig-2-convergence.svg", "text{font-size:11.5px}", "svg{font-size:11.5px}", "root svg{} rule"),
    # a text{} size rule put back over the hand-drawn export's per-element font-size attributes
    ("fig-1-layers.svg", "<style>\n", "<style>\ntext{font-size:11.5px}\n", "overridden by a stylesheet rule"),
    # a footnote line pushed past the edge, in a variant and in the hand-drawn export
    ("fig-1-layers.site.svg", ">A2 replaces the whole stack with one model call.<", ">A2 replaces the whole stack with one model call, and none of these arms is gated or compared.<", "leaves the viewBox"),
    ("fig-1-layers.svg", ">A2 replaces the whole stack with one model call.<", ">A2 replaces the whole stack with one model call, and none of these arms is gated, compared or plotted here at all.<", "leaves the viewBox"),
    # the "query in" arrow drawn back over its own label, in the export and in both variants
    ("fig-1-layers.svg", '<path d="M100 66 L124 66"', '<path d="M70 66 L124 66"', "arrow drawn through text 'query in'"),
    # a grid line restored through the A0 note, and a description run into its arm tag
    ("fig-3-arms.svg", 'class="muted">0 by definition</text>', 'class="muted">0 by definition</text>\n<line x1="300" y1="20" x2="300" y2="45" class="s-line"/>', "line drawn through text '0 by definition'"),
    ("fig-2-convergence.site.svg", 'r="3.5" class="ink"><title>2 runs', 'r="3.5" class="acc"><title>2 runs', "accent marks"),
    ("fig-1-layers.site.svg", 'class="ink" font-weight="600">A5', 'class="acc" font-weight="600">A5', "caption names no emphasized"),
    ("fig-3-arms.narrow.svg", 'data-emphasis="A5, query interpretation"', 'data-emphasis="A6, scoring"', "not named in the caption"),
    ("fig-2-convergence.narrow.svg", 'class="acc" data-emphasis="single run"', 'class="ink"', "names an emphasized mark, but"),
    ("fig-3-arms.narrow.svg", "A1b strict filter, faithful<", "A1b strict filter, faithful, which failed<", "leaves the viewBox"),
    ("fig-3-arms.site.svg", 'width="640" height=', 'width="560" height=', "does not render at 1:1"),
    ("fig-3-arms.narrow.svg", ">A1a strict filter restored<", ">A1a filter restored<", "not export wording"),
    ("fig-3-arms.narrow.svg", ">A1a strict filter restored<", ' data-full="A1a strict filter, restored">A1a filter restored<', "is in no export label"),
    ("fig-3-arms.narrow.svg", ">A1a strict filter restored<", ">A1a strict filter<", "missing from the variant"),
    ("fig-1-layers.narrow.svg", 'class="s-line"/>', 'class="s-grid"/>', "has no rule"),
    ("fig-3-arms.narrow.svg", 'id="fig3-narrow-t"', 'id="fig3-site-t"', "would clash"),
]


def fault_cases(clean):
    """Every fault is built from the clean render, so a renamed string fails loudly instead of testing nothing."""
    import re
    cases = list(FAULTS)
    # a second accent mark in fig 3: recolor A6's dot
    a6 = re.search(r'<g class="mark"><title>A6[^\n]*\n(?:[^\n]*\n){3}<circle[^>]*class="ink"', clean["fig-3-arms.site.svg"]).group(0)
    cases.append(("fig-3-arms.site.svg", a6, a6.replace('class="ink"', 'class="acc"'), "accent marks"))
    # a data mark's hover title removed
    tip = re.search(r"<title>3 runs[^<]*</title>", clean["fig-2-convergence.narrow.svg"]).group(0)
    cases.append(("fig-2-convergence.narrow.svg", tip, "", "data mark without <title>"))
    # the variants' "query in" arrow moved back onto its label
    for fname in ("fig-1-layers.site.svg", "fig-1-layers.narrow.svg"):
        arrow = re.search(r'<path d="M([\d.]+) ([\d.]+) L', clean[fname])
        cases.append((fname, arrow.group(0), arrow.group(0).replace(f"M{arrow.group(1)} ", "M40.0 "), "arrow drawn through text 'query in'"))
    # a layer description lengthened until it runs through its box border and into the A3 tag
    sub = '>structural and Google-sourced constraints only<'
    cases.append(("fig-1-layers.site.svg", sub, sub[:-1] + ", plus every condition appended after it<", "drawn through text"))
    # title and desc removed outright
    for fname, tag in (("fig-2-convergence.site.svg", "title"), ("fig-3-arms.narrow.svg", "desc")):
        el = re.search(rf'<{tag} id="[^"]*">[^<]*</{tag}>\n', clean[fname]).group(0)
        cases.append((fname, el, "", f"missing or empty <{tag}>"))
    cases.append(("fig-1-layers.site.svg", "</svg>", "</sv>", "not well-formed"))
    # a label moved onto another: the first value text onto the second row's baseline
    m = re.findall(r'<text x="([\d.]+)" y="([\d.]+)" class="muted">(\d[^<]*ungated)</text>', clean["fig-3-arms.site.svg"])
    (x, y1, s1), (_, y2, _) = m[0], m[1]
    cases.append(("fig-3-arms.site.svg", f'y="{y1}" class="muted">{s1}', f'y="{float(y2) - 6:.1f}" class="muted">{s1}', "collides with text"))
    # a value label dropped onto its whisker in the narrow layout
    v = re.search(r'<text x="8.0" y="([\d.]+)" class="ink">(69.4[^<]*)</text>', clean["fig-3-arms.narrow.svg"])
    cases.append(("fig-3-arms.narrow.svg", v.group(0), v.group(0).replace(f'y="{v.group(1)}"', f'y="{float(v.group(1)) + 13:.1f}"'), "mark drawn through text"))
    # one byte changed in each pinned export
    for n in EXPORT_SHA256:
        cases.append((n, "</svg>", "</svg> ", "pinned hash"))
    # the fig 1 transcription drifting from the export
    cases.append(("fig-1-layers.svg", ">Routing<", ">Router<", "transcription differs"))
    return cases


def run_faults(clean, captions):
    missed = 0
    for i, (fname, find, repl, expect) in enumerate(fault_cases(clean)):
        if find not in clean[fname]:
            print(f"FAIL fault {i}: pattern not in the clean {fname}: {find!r}")
            missed += 1
            continue
        files = dict(clean)
        files[fname] = clean[fname].replace(find, repl, 1)
        errs = check_all(files, captions)[fname]
        if not any(expect in e for e in errs):
            print(f"FAIL fault {i} in {fname} not caught: expected {expect!r}, got {errs}")
            missed += 1
    return missed, i + 1


def verify():
    """Re-render, compare with disk, check every file, then confirm the checks catch injected faults. Writes nothing."""
    captions = (OUT / "CAPTIONS.md").read_text()
    fresh = renders()
    disk = {n: (OUT / n).read_text() if (OUT / n).exists() else None for n in list(EXPORT_SHA256) + list(fresh)}
    bad = 0
    files = {n: t for n, t in disk.items() if t is not None}
    results = check_all(files, captions)
    for n in disk:
        errs = []
        if disk[n] is None:
            errs.append("missing on disk")
        elif n in fresh and fresh[n] != disk[n]:
            errs.append("file on disk differs from a re-render of derived/")
        errs += results.get(n, [])
        bad += bool(errs)
        print(("FAIL " if errs else "ok   ") + n + "".join(f"\n     {e}" for e in errs))
    if bad:
        return 1
    missed, n = run_faults(files, captions)
    print(f"{'FAIL' if missed else 'ok  '} fault injection: {n - missed} of {n} injected faults caught")
    return 1 if missed else 0


if __name__ == "__main__":
    import sys
    if "--verify" in sys.argv:
        sys.exit(verify())
    else:
        loss, nq = arm_losses()
        curve, nqc, npairs = union_curve()
        (OUT / "fig-3-arms.svg").write_text(fig_arms(loss, nq))
        (OUT / "fig-2-convergence.svg").write_text(fig_convergence(curve))
        for name, text in variants(loss, curve).items():
            (OUT / name).write_text(text)
        print(f"fig 3: share of 186 good answers unreachable, 95% bootstrap over {nq} queries, seed {SEED}, {REPS} reps")
        for arm in sorted(loss, key=lambda a: loss[a][0]):
            pt, lo, hi = loss[arm]
            print(f"  {arm:4} {pt:5.1f}%  [{lo:.1f}, {hi:.1f}]  {GATE.get(arm, 'ungated')}")
        print(f"fig 2: mean union per query over {nqc} queries, {npairs} pairs, all subsets of k runs")
        print("  " + "  ".join(f"{k}:{v:.2f}" for k, v in enumerate(curve, 1)))
        print(f"  single-run capture {100.0 * curve[0] / curve[-1]:.1f}%")
