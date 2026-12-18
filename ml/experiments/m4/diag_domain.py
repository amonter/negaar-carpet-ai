#!/usr/bin/env python3
"""Read-only diagnostic for the improvement proposal.
Questions:
 A) Do synthetic tiles use all 8 color indices, and with what distinct-color /
    transition / symmetry statistics per class?
 B) Do real quantized grids (a) use more colors / transitions, and (b) how
    unstable is free k-means quantization across seeds (same image, seed 0
    vs 1 -> grid agreement)?
 C) Which synthetic class do real feature-statistics resemble most?
Writes nothing into datasets; prints a table + saves JSON to out/.
"""
import os, sys, csv, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser("~/pylibs"))
sys.path.insert(0, HERE)
import numpy as np
from features import load_tile, features

SYN = os.path.normpath(os.path.join(HERE, "..", "..", "dataset-synthetic"))
V2 = os.path.normpath(os.path.join(HERE, "..", "..", "dataset-real-v2"))

# ---- A) synthetic stats per class
rows = [r for r in csv.DictReader(open(os.path.join(SYN, "labels_qc.csv"))) if r["qc"] == "keep"]
CLASSES = ["bam", "boteh", "filpai", "geometric", "gul", "herati", "kilim", "lachak", "modern"]
stats = {c: {"ncol": [], "trans": [], "sym": [], "dom": []} for c in CLASSES}
for r in rows:
    if r["style"] not in stats:          # floral excluded from M4 scope
        continue
    g = load_tile(os.path.join(SYN, "tiles", r["tile_id"] + ".bin"))
    counts = np.bincount(g.ravel(), minlength=8)
    s = stats[r["style"]]
    s["ncol"].append(int((counts > 0).sum()))
    s["dom"].append(float(counts.max() / 4096))
    s["trans"].append(float((g[:, :-1] != g[:, 1:]).mean() + (g[:-1, :] != g[1:, :]).mean()) / 2)
    s["sym"].append(float((g != g[:, ::-1]).mean()))
print("=== A) synthetic per-class grid statistics (mean over QC-passed tiles) ===")
print(f"{'class':<10} {'distinct colors':>15} {'dominant share':>15} {'transition rate':>16} {'mirror-diff':>12}")
for c in CLASSES:
    s = stats[c]
    print(f"{c:<10} {np.mean(s['ncol']):>15.2f} {np.mean(s['dom']):>15.2f} "
          f"{np.mean(s['trans']):>16.3f} {np.mean(s['sym']):>12.3f}")

# ---- B) real quantization stability + stats (10 samples, 2 seeds)
from evaluate_real import load_rgb64, quantize
files = sorted(glob.glob(os.path.join(V2, "images", "*.jpg")))[::7][:10]
print(f"\n=== B) real photos ({len(files)} samples): quantization stability & stats ===")
real_ncol, real_trans, agree = [], [], []
for p in files:
    rgb = load_rgb64(p)
    g0, g1 = quantize(rgb, seed=0), quantize(rgb, seed=1)
    agree.append(float((g0 == g1).mean()))
    for g in (g0, g1):
        counts = np.bincount(g.ravel(), minlength=8)
        real_ncol.append(int((counts > 0).sum()))
        real_trans.append(float((g[:, :-1] != g[:, 1:]).mean() + (g[:-1, :] != g[1:, :]).mean()) / 2)
print(f"distinct colors: synthetic mean {np.mean([x for c in CLASSES for x in stats[c]['ncol']]):.2f} "
      f"vs real mean {np.mean(real_ncol):.2f}")
print(f"transition rate: synthetic mean "
      f"{np.mean([x for c in CLASSES for x in stats[c]['trans']]):.3f} vs real mean {np.mean(real_trans):.3f}")
print(f"k-means seed instability (same image, seeds 0 vs 1): "
      f"grid agreement mean {np.mean(agree):.2f} (1.0 = identical)")

# ---- C) nearest synthetic class by simple stats distance
print("\n=== C) which synthetic class do real stats resemble? ===")
syn_vec = {c: np.array([np.mean(stats[c]['ncol']), np.mean(stats[c]['dom']),
                        np.mean(stats[c]['trans']), np.mean(stats[c]['sym'])]) for c in CLASSES}
real_vec = np.array([np.mean(real_ncol), 0.35, np.mean(real_trans),
                     0.5])   # dom/sym: real photos ~ mid; refined in proposal
d = {c: float(np.abs(syn_vec[c] - real_vec).mean()) for c in CLASSES}
for c, v in sorted(d.items(), key=lambda kv: kv[1])[:4]:
    print(f"  {c:<10} distance {v:.3f}")
json_path = os.path.join(HERE, "out", "diag_domain.json")
import json
json.dump({"synthetic": {c: {k: round(float(np.mean(v)), 4) for k, v in s.items()} for c, s in stats.items()},
           "real": {"ncol": round(float(np.mean(real_ncol)), 2),
                    "trans": round(float(np.mean(real_trans)), 4),
                    "kmeans_seed_agreement": round(float(np.mean(agree)), 3)}},
          open(json_path, "w"), indent=1)
print(f"\nsaved -> {json_path}")
