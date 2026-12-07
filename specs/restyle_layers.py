#!/usr/bin/env python3
"""One-time restyle of the layer diagram, now docs/figures/fig-1-layers.svg, to the house spec.

The layer diagram is hand-drawn and plots no numbers, so it has no generator.
Run once, on the file as committed at 9eda125, when it was named fig-layers.svg. This maps its hard-coded colors
and font to the house CSS variables, drops the white background so it follows
the page theme, removes the in-figure title and subtitle, which now live in
docs/figures/CAPTIONS.md, crops the space they left, and wraps the footnote,
which overflows in a monospace face. The arm marks
were all in the emphasis color; with no single mark emphasized they become ink.
"""
import pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from make_figures import STYLE

p = pathlib.Path(__file__).resolve().parent.parent / "docs" / "figures" / "fig-1-layers.svg"
t = p.read_text()
t = re.sub(r' font-family="[^"]*"', "", t, count=1)
t = t.replace('<rect width="720" height="430" fill="#ffffff"/>', STYLE)
t = re.sub(r'<text x="38" y="30"[^>]*>The layer stack[^<]*</text>\n', "", t)
t = re.sub(r'<text x="38" y="48"[^>]*>Each dashed line[^<]*</text>\n', "", t)
for attr, color, cls in [("fill", "#1f2328", "ink"), ("fill", "#59636e", "muted"),
                         ("fill", "#9a3412", "ink"), ("stroke", "#59636e", "s-muted"),
                         ("stroke", "#9a3412", "s-ink"), ("stroke", "#d1d9e0", "s-line")]:
    t = t.replace(f'{attr}="{color}"', f'class="{cls}"')
t = t.replace('fill="#f6f8fa"', 'fill="none"')
# an element can now carry two class attributes (fill and stroke); merge them
t = re.sub(r'class="([^"]+)" class="([^"]+)"', r'class="\1 \2"', t)
t = re.sub(r'class="([^"]+)"((?: [a-z-]+="[^"]*")*) class="([^"]+)"', r'class="\1 \3"\2', t)
foot = "Two further arms are not single cuts: A1a and A1b restore a removed filter, A2 replaces the whole stack with one model call."
assert t.count(foot) == 1, "footnote text changed"
t = re.sub(r'<text x="38" y="488"([^>]*)>' + re.escape(foot) + '</text>',
           r'<text x="38" y="488"\1>Two further arms are not single cuts: A1a and A1b restore a removed filter,</text>\n'
           r'<text x="38" y="504"\1>A2 replaces the whole stack with one model call.</text>', t)
t = t.replace('width="720" height="500" viewBox="0 0 720 500"', 'width="720" height="462" viewBox="0 52 720 462"')
assert "#" not in re.sub(r'url\(#a\)|id="a"|<style>.*?</style>', "", t, flags=re.S), "a hard-coded color survived"
p.write_text(t)
