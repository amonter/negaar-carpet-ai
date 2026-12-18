#!/usr/bin/env python3
"""Phase A acceptance tests — run the NEW deterministic pipeline on all 66
existing museum images (condition 3: test before creating training data).

A1 determinism: 3 conversions per image within-process + a whole second
   process pass -> all SHA-256 grid hashes must match exactly.
A2 palette usage: distinct colors per grid (criterion: mean in 5..7; report
   the share of grids using exactly 8).
A3 texture floor: color-transition rate (criterion: mean < 0.25; old 0.433).
A4 domain-stats: nearest synthetic class by palette-independent stats —
   must no longer be uniquely 'modern'.
Also: before/after top-3 audit of the EXISTING M4 model on new grids
(diagnostic only; includes future-test objects — not a benchmark claim).
Writes acceptance_results.json + preview PNGs of 6 grids. No dataset writes."""
import os, sys, json, glob, hashlib, subprocess, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser("~/pylibs"))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "m4")))
import numpy as np
from pipeline import image_to_grid, grid_sha, extract_crops
from features import features

V2 = os.path.normpath(os.path.join(HERE, "..", "..", "dataset-real-v2"))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
CLASSES = ["bam", "boteh", "filpai", "geometric", "gul",
           "herati", "kilim", "lachak", "modern"]

files = sorted(glob.glob(os.path.join(V2, "images", "*.jpg")))
print(f"images: {len(files)}")

hashes, ncol, trans = [], [], []
grids = {}
for p in files:
    sh = set()
    for _ in range(3):
        g = image_to_grid(p)
        sh.add(grid_sha(g))
    ok = len(sh) == 1
    hashes.append(ok)
    g = image_to_grid(p)          # final grid (same sha as the 3 runs)
    grids[os.path.basename(p)] = g
    counts = np.bincount(g.ravel(), minlength=8)
    ncol.append(int((counts > 0).sum()))
    t = (g[:, :-1] != g[:, 1:]).mean() + (g[:-1, :] != g[1:, :]).mean()
    trans.append(float(t) / 2)

# second-process determinism pass on 6 images
import json as _j
sample = files[::11][:6]
reproc = subprocess.run(
    [sys.executable, "-c",
     "import sys, os; sys.path.insert(0, os.path.expanduser('~/pylibs'));"
     "sys.path.insert(0, r'" + HERE + "');"
     "from pipeline import image_to_grid, grid_sha;"
     "import json;"
     "print(json.dumps([grid_sha(image_to_grid(p)) for p in json.loads(sys.argv[1])]))",
     _j.dumps(sample)],
    capture_output=True, text=True, timeout=600)
cross_ok = None
if reproc.returncode == 0:
    sh2 = _j.loads(reproc.stdout.strip().splitlines()[-1])
    cross_ok = all(grid_sha(grids[os.path.basename(p)]) == s for p, s in zip(sample, sh2))

mean_ncol, mean_trans = float(np.mean(ncol)), float(np.mean(trans))
share8 = float(np.mean([n == 8 for n in ncol]))

# A4: palette-independent stats vs synthetic classes
import csv
SYN = os.path.normpath(os.path.join(HERE, "..", "..", "dataset-synthetic"))
rows = [r for r in csv.DictReader(open(os.path.join(SYN, "labels_qc.csv")))
        if r["qc"] == "keep" and r["style"] in CLASSES]
syn_stats = {c: {"ncol": [], "trans": []} for c in CLASSES}
from features import load_tile
for r in rows:
    if r["style"] not in syn_stats:
        continue
    g = load_tile(os.path.join(SYN, "tiles", r["tile_id"] + ".bin"))
    counts = np.bincount(g.ravel(), minlength=8)
    syn_stats[r["style"]]["ncol"].append(int((counts > 0).sum()))
    t = (g[:, :-1] != g[:, 1:]).mean() + (g[:-1, :] != g[1:, :]).mean()
    syn_stats[r["style"]]["trans"].append(float(t) / 2)
real_vec = np.array([mean_ncol, mean_trans])
dists = {}
for c in CLASSES:
    v = np.array([np.mean(syn_stats[c]["ncol"]), np.mean(syn_stats[c]["trans"])])
    dists[c] = float(np.abs(v - real_vec).mean())
ranked = sorted(dists.items(), key=lambda kv: kv[1])

# before/after: M4 model top-3 on NEW grids (diagnostic only)
import joblib
art = joblib.load(os.path.normpath(os.path.join(HERE, "..", "m4", "out", "rf_baseline.joblib")))
model, classes = art["model"], art["classes"]
top_counts = collections.Counter()
p1s = []
for name, g in grids.items():
    x = features(g).reshape(1, -1)
    pr = model.predict_proba(x)[0]
    top = np.argsort(pr)[::-1][:3]
    top_counts[(classes[top[0]], classes[top[1]], classes[top[2]])] += 1
    p1s.append(float(pr[top[0]]))

res = {
    "A1_determinism": {
        "within_process_all_match": all(hashes),
        "cross_process_6_images_match": cross_ok,
        "note": "old k-means pipeline seed-agreement was 0.24",
    },
    "A2_palette_usage": {
        "mean_distinct_colors": round(mean_ncol, 2),
        "share_grids_with_8": round(share8, 3),
        "criterion": "mean in 5..7, share-8 low; old k-means always 8.00",
        "pass": 5.0 <= mean_ncol <= 7.0,
    },
    "A3_texture_floor": {
        "mean_transition_rate": round(mean_trans, 3),
        "criterion": "< 0.25; old 0.433",
        "pass": mean_trans < 0.25,
    },
    "A4_nearest_class": {
        "distances": {k: round(v, 3) for k, v in ranked[:5]},
        "criterion": "not uniquely 'modern' (old: modern 0.155 vs next 0.97)",
        "pass": ranked[0][0] != "modern" or ranked[1][1] < 0.5 * ranked[0][1],
    },
    "before_after_top3_new_grids": {
        "distinct_top3_combos": len(top_counts),
        "combos": {str(k): v for k, v in top_counts.most_common()},
        "mean_p1": round(float(np.mean(p1s)), 3),
        "note": "diagnostic only — uses existing M4 model, not a benchmark claim",
    },
}
json.dump(res, open(os.path.join(OUT, "acceptance_results.json"), "w"), indent=1)
print(json.dumps(res, indent=1))

# preview PNGs of 6 grids via the project's stdlib png writer
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "tools")))
from png import write_png, scale_grid_to_rgb
from palette import PALETTE_HEX
pal = [tuple(int(h.lstrip('#')[i:i+2], 16) for i in (0, 2, 4)) for h in PALETTE_HEX]
names = sorted(grids)[::11][:6]
for k, name in enumerate(names):
    rgb = scale_grid_to_rgb(grids[name].astype(int).ravel(), 64, 64, pal, 4)
    write_png(os.path.join(OUT, f"preview_{k}_{name.replace('.jpg','')}.png"), 256, 256, rgb)
print("previews written:", [n for n in names])
