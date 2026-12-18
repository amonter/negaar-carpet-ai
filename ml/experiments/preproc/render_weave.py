#!/usr/bin/env python3
"""Render the headless v1-engine weaving-map samples (from weave_sample.js JSON)
into PNG maps + CSV files under ml/reports/visual_review/. Presentation only."""
import os, sys, json
sys.path.insert(0, os.path.expanduser("~/pylibs"))
sys.path.insert(0, os.path.expanduser("~/negaar-carpet-ai/ml/tools"))
import numpy as np
from png import write_png

ROOT = os.path.expanduser("~/negaar-carpet-ai")
OUT = os.path.join(ROOT, "ml", "reports", "visual_review")
results = json.load(open("/tmp/weave_out.json"))
print("designs:", [r["name"] for r in results])

CELL = 8            # px per knot in the PNG map
SW = 46             # legend swatch width
GAP = 14

def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

for r in results:
    W, H, pal, grid = r["view"]["W"], r["view"]["H"], r["palette"], r["grid"]
    colors = [hexrgb(c) for c in pal]
    w = W * CELL + GAP + SW + 12
    h = max(H * CELL, len(colors) * 44 + 8)
    canvas = np.full((h, w, 3), 250, dtype=np.uint8)
    for y in range(H):
        for x in range(W):
            canvas[y*CELL:(y+1)*CELL, x*CELL:(x+1)*CELL] = colors[grid[y*W+x]]
    # legend: numbered swatches
    ly = 8
    for i, c in enumerate(colors):
        canvas[ly:ly+32, W*CELL+GAP:W*CELL+GAP+SW] = c
        # number tab: 4px white notch row so swatches are visually countable
        for k in range(i + 1):                     # k-th tick mark = order
            canvas[ly+34:ly+38, W*CELL+GAP+4+k*4:W*CELL+GAP+8+k*4] = c
        ly += 44
    rows = [canvas[y].tobytes() for y in range(h)]
    p = os.path.join(OUT, f"weave_map_{r['name']}.png")
    write_png(p, w, h, rows)
    # CSVs straight from v1's own exportCsv output (en + fa)
    for lang in ("en", "fa"):
        q = os.path.join(OUT, f"weave_map_{r['name']}_{lang}.csv")
        open(q, "w", encoding="utf-8").write(r[f"csv_{lang}"])
    print("wrote", p, os.path.getsize(p), "bytes; csv en/fa;",
          "master grid", r["master"], "view", r["view"], "style", r["style"])
