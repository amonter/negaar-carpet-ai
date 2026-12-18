#!/usr/bin/env python3
"""Contact sheet of 12 frozen-test crop grids (3 rows x 4 cols) for visual review."""
import os, sys, json, csv, random, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "tools")))
from png import write_png, scale_grid_to_rgb
sys.path.insert(0, HERE)
from palette import PALETTE_HEX

OUT = os.path.join(HERE, "out", "phase_b")
pal = [tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) for h in PALETTE_HEX]
rows = [r for r in csv.DictReader(open(os.path.join(OUT, "crops.csv")))
        if r["split"] == "test"]
rows.sort(key=lambda r: (r["record_id"], int(r["x"]), int(r["y"])))
picks, counts = [], collections.Counter()
for r in rows:                      # up to 3 crops per test object, in order
    rid = r["record_id"]
    if len(picks) < 12 and counts[rid] < 3:
        picks.append(r)
        counts[rid] += 1
picks = picks[:12]
seen = set(counts)

CELL, PAD, S = 128, 8, 2
W = 4 * (CELL + PAD) + PAD
H = 3 * (CELL + PAD) + PAD
sheet = [[(255, 255, 255)] * W for _ in range(H)]
for i, r in enumerate(picks):
    rid, x, y = r["record_id"], r["x"], r["y"]
    g = open(os.path.join(OUT, "crops", rid, f"crop_{x}_{y}.bin"), "rb").read()
    arr = list(g)
    rgb = scale_grid_to_rgb(arr, 64, 64, pal, S)
    ox = PAD + (i % 4) * (CELL + PAD)
    oy = PAD + (i // 4) * (CELL + PAD)
    for yy in range(CELL):
        row = rgb[yy]
        sheet[oy + yy][ox:ox + CELL] = [(row[xx*3], row[xx*3+1], row[xx*3+2])
                                        for xx in range(CELL)]
png_rows = [b"".join(bytes(c) for c in row) for row in sheet]
p = os.path.join(OUT, "frozen_test_crop_sheet.png")
write_png(p, W, H, png_rows)
print(p, os.path.getsize(p), "bytes;", len(picks), "crops from", len(seen), "objects")
