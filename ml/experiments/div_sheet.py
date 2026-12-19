#!/usr/bin/env python3
"""Diversity sheet: 4 styles x 3 seeds rendered from /tmp/div_grids.json."""
import json, os, sys
sys.path.insert(0, os.path.expanduser('~/pylibs'))
sys.path.insert(0, os.path.expanduser('~/negaar-carpet-ai/ml/tools'))
from png import write_png

ds = json.load(open('/tmp/div_grids.json'))
assert len(ds) == 12, f'expected 12 designs, got {len(ds)}'

def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

CELL, COLS, ROWS, PAD, LBL = 3, 4, 3, 10, 14
tiles = []
for d in ds:
    W, H = d['W'], d['H']
    pal = [hexrgb(c) for c in d['palette']]
    assert len(pal) == 8, f"palette len {len(pal)} in {d['style']}"
    assert all(0 <= v <= 7 for v in d['grid']), 'grid value out of range'
    rows = []
    for y in range(H):
        row = bytearray()
        for x in range(W):
            row += bytes(pal[d['grid'][y * W + x]]) * CELL
        rows.append(bytes(row))
    tiles.append((W * CELL, rows))

tw = tiles[0][0]
th = len(tiles[0][1])
W = COLS * (tw + PAD) + PAD
H = ROWS * (th + PAD + LBL) + PAD
sheet = [[(250, 250, 250)] * W for _ in range(H)]
for i, (w, rows) in enumerate(tiles):
    ox = PAD + (i % COLS) * (tw + PAD)
    oy = PAD + (i // COLS) * (th + PAD + LBL)
    for y, r in enumerate(rows):
        sheet[oy + y][ox:ox + w] = [(r[x * 3], r[x * 3 + 1], r[x * 3 + 2]) for x in range(w)]
p = os.path.expanduser('~/negaar-carpet-ai/ml/experiments/diversity_after.png')
write_png(p, W, H, [b"".join(bytes(c) for c in row) for row in sheet])
print(p, os.path.getsize(p), 'bytes')