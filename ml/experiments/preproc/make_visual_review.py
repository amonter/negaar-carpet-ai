#!/usr/bin/env python3
"""VISUAL REVIEW assembly — presentation only.
Reads: existing dataset JPEGs (read-only), existing Phase B crop data,
existing synthetic labels_qc.csv palettes.
Writes: NEW presentation PNGs under ml/reports/visual_review/ ONLY.
Nothing else is modified: no datasets, no models, no v1, no pipeline."""
import os, sys, json, csv, subprocess
sys.path.insert(0, os.path.expanduser("~/pylibs"))   # MUST precede numpy import
sys.path.insert(0, os.path.join(os.path.expanduser("~/negaar-carpet-ai"),
                                "ml", "experiments", "preproc"))
sys.path.insert(0, os.path.join(os.path.expanduser("~/negaar-carpet-ai"), "ml", "tools"))
import numpy as np
PRE = os.path.join(os.path.expanduser("~/negaar-carpet-ai"), "ml", "experiments", "preproc")
ROOT = os.path.expanduser("~/negaar-carpet-ai")
sys.path.insert(0, os.path.expanduser("~/pylibs"))
sys.path.insert(0, PRE)
sys.path.insert(0, os.path.join(ROOT, "ml", "tools"))
from pipeline import image_to_grid
from png import write_png, scale_grid_to_rgb
from palette import PALETTE_HEX

OUT = os.path.join(ROOT, "ml", "reports", "visual_review")
os.makedirs(OUT, exist_ok=True)
V2 = os.path.join(ROOT, "ml", "dataset-real-v2")
pal = [tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) for h in PALETTE_HEX]

# ---------- 1) side-by-side: original photo | 64x64 grid (6 regions) ----------
PICKS = [
    ("met:445994", "herat"), ("cleveland:1961.385", "baluch"),
    ("met:447504", "turkmen-tekke"), ("met:447503", "turkmen-yomut"),
    ("cleveland:1989.473", "caucasus-kazak"), ("cleveland:1926.533", "persia"),
]
man = json.load(open(os.path.join(V2, "manifest-v2.json")))
byid = {r["record_id"]: r for r in man["records"]}

def decode_fit(path, box=256):
    """Decode scaled so the LARGER side = box (fits in box x box)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    ow, oh = map(int, r.stdout.strip().split(",")[:2])
    f = box / max(ow, oh)
    tw, th = max(1, round(ow * f)), max(1, round(oh * f))
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", path,
                        "-vf", f"scale={tw}:{th}", "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True)
    return np.frombuffer(p.stdout[:tw*th*3], dtype=np.uint8).reshape(th, tw, 3)

def flatten(canvas):
    return [b"".join(bytes(c) for c in row) for row in canvas]

made = []
for rid, region in PICKS:
    r = byid[rid]
    src = os.path.join(V2, "images", r["extra"]["file"])
    orig = decode_fit(src, 256)              # photo fits a 256x256 box
    H1, W1, _ = orig.shape
    g = image_to_grid(src)                   # deterministic Phase A conversion
    grid_rgb = scale_grid_to_rgb(g.astype(int).ravel(), 64, 64, pal, 4)  # 256x256
    H = max(H1, 256) + 26; GAP, W = 16, W1 + 16 + 256
    canvas = [[(250, 250, 250)] * W for _ in range(H)]
    for y in range(H1):
        row = orig[y]
        canvas[y][0:W1] = [(int(row[x, 0]), int(row[x, 1]), int(row[x, 2])) for x in range(W1)]
    ox = W1 + GAP
    for y in range(256):
        row = grid_rgb[y]
        canvas[y][ox:ox + 256] = [(row[x*3], row[x*3+1], row[x*3+2]) for x in range(256)]
    name = f"sbs_{region}_{rid.replace(':', '_').replace('-', '_')}.png"
    write_png(os.path.join(OUT, name), W, H, flatten(canvas))
    made.append(name)
print("side-by-side:", made)

# ---------- 2) palette legend PNG (fixed dye palette + 3 synthetic palettes) ----------
rows_keep = [r for r in csv.DictReader(open(os.path.join(ROOT, "ml/dataset-synthetic/labels_qc.csv")))
             if r["qc"] == "keep"]
syn = {}
for r in rows_keep:
    if r["style"] not in syn and r.get("palette_hex"):
        syn[r["style"]] = r["palette_hex"].split("|")
legend_rows, SW, GAPX = [], 40, 12
n = 8
W = n * SW + (n - 1) * GAPX + 40
def palrow(colors):
    row = [(255, 255, 255)] * W
    for i, hx in enumerate(colors):
        c = tuple(int(hx.lstrip("#")[j:j + 2], 16) for j in (0, 2, 4))
        x0 = 20 + i * (SW + GAPX)
        for x in range(x0, x0 + SW):
            row[x] = c
    return row                     # row of tuples; flatten() converts


legend_rows = []
legend_rows.extend([palrow(PALETTE_HEX)] * SW)
legend_rows.extend([[(255, 255, 255)] * W] * (SW // 2))
for style in ("gul", "herati", "modern"):
    if style in syn:
        legend_rows.extend([palrow(syn[style])] * SW)
        legend_rows.extend([[(255, 255, 255)] * W] * (SW // 2))
p = os.path.join(OUT, "palette_legend.png")
write_png(p, W, len(legend_rows), flatten(legend_rows))
print("legend:", p, "| synthetic palettes found:", sorted(syn))
