#!/usr/bin/env python3
"""M4 report generator — aggregates all experiment outputs into report.md,
renders the confusion matrix PNG (pure-stdlib png.py from ml/tools), and
applies the PRE-REGISTERED decision table from ../M4_PLAN.md section 8."""
import os, sys, csv, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser("~/pylibs"))
sys.path.insert(0, HERE)
import numpy as np
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "tools")))
from png import write_png

OUT = os.path.join(HERE, "out")
CLASSES = ["bam", "boteh", "filpai", "geometric", "gul",
           "herati", "kilim", "lachak", "modern"]


def confusion_png(cm, path):
    n = len(CLASSES)
    CELL, PAD = 44, 2
    W = PAD + n * (CELL + PAD)
    H = W
    rows = []
    mx = float(cm.max()) or 1.0
    grid = np.zeros((H, W, 3), dtype=np.uint8)
    grid[:, :] = (245, 243, 238)                     # warm paper background
    for i in range(n):
        for j in range(n):
            v = cm[i, j] / mx
            # blue = correct (diagonal), red = confusion (off-diagonal)
            if i == j:
                c = (int(40 + 90 * v), int(120 - 60 * v), int(190 - 130 * v))
            else:
                c = (int(200 + 55 * v), int(80 - 60 * v), int(70 - 55 * v))
            y0 = PAD + i * (CELL + PAD)
            x0 = PAD + j * (CELL + PAD)
            grid[y0:y0 + CELL, x0:x0 + CELL] = c
    rgb_rows = [grid[y].tobytes() for y in range(H)]
    write_png(path, W, H, rgb_rows)


def main():
    runs = list(csv.DictReader(open(os.path.join(OUT, "runs.csv"))))
    summary = json.load(open(os.path.join(OUT, "summary.json")))
    split0 = json.load(open(os.path.join(OUT, "split_sizes_seed0.json")))
    profile = json.load(open(os.path.join(OUT, "confidence_profile.json")))
    plaus = json.load(open(os.path.join(OUT, "plausibility.json")))
    sens = json.load(open(os.path.join(OUT, "plausibility_sensitivity.json")))
    cm = np.load(os.path.join(OUT, "cm_rf_seed0.npy"))
    top_feat = list(csv.reader(open(os.path.join(OUT, "rf_top_features.csv"))))[1:]

    # per-class metrics: mean ± std across the 5 seeds (rf only)
    pc = {}
    for r in csv.DictReader(open(os.path.join(OUT, "rf_per_class.csv"))):
        pc.setdefault(r["class"], []).append(
            (float(r["precision"]), float(r["recall"]), float(r["f1"]), int(r["support"])))
    pc_agg = {k: (np.mean([t[0] for t in v]), np.mean([t[1] for t in v]),
                  np.mean([t[2] for t in v]), v[0][3])
              for k, v in pc.items()}

    confusion_png(cm, os.path.join(OUT, "confusion_rf_seed0.png"))

    rf_f1 = summary["rf"]["test_mean"]
    rf_std = summary["rf"]["test_std"]
    real_p3 = plaus["plausibility_at_3"]

    # ---- pre-registered decision table (M4_PLAN.md §8)
    if rf_f1 >= 0.85 and real_p3 >= 0.6:
        decision = ("FEATURES SUFFICE — CNN adds little for now. Recommended next: "
                    "more real training data (collection), revisit CNN only for "
                    "browser-inference needs.")
    elif rf_f1 >= 0.85:
        decision = ("DOMAIN SHIFT DOMINATES — a CNN on the same synthetic data would "
                    "NOT fix the real-world gap. Recommended next: improve "
                    "synthetic realism or collect real training data (owner decision).")
    elif rf_f1 >= 0.70:
        decision = ("FEATURES UNDERFIT — try richer hand-rolled features first; "
                    "a tiny CNN becomes worth exploring as M5.")
    else:
        decision = ("BASELINE INADEQUATE — CNN likely needed; M5 proposal requires "
                    "explicit resource analysis (1.9 GB RAM constraint).")

    L = []
    L.append("# M4 Baseline Results — Random Forest on hand-rolled knot-grid features\n")
    L.append("Scope: synthetic training/evaluation only + exploratory real-world "
             "evaluation (no accuracy claims on real data). Pre-registered plan: "
             "`../M4_PLAN.md`. Datasets were opened read-only; v1 untouched.\n")

    L.append("## 1. Training data & split integrity\n")
    L.append(f"- 816 QC-passed tiles, 9 classes (floral excluded), 224 source carpets")
    L.append(f"- Split: grouped by source carpet, ~80/10/10, stratified per class")
    L.append(f"- Leakage check: no shared carpet across train/val/test (asserted in code)")
    L.append(f"- Tiles per split (seed 0): train {sum(split0['train'].values())}, "
             f"val {sum(split0['val'].values())}, test {sum(split0['test'].values())}\n")

    L.append("## 2. All five seeds — every run\n")
    L.append("| seed | model | val macro-F1 | test macro-F1 | test acc |")
    L.append("|---|---|---|---|---|")
    for r in runs:
        if r["model"].startswith("SELECTED"):
            L.append(f"| {r['seed']} | **{r['model']}** | {r['val_macroF1']} | "
                     f"{r['test_macroF1']} | {r['test_acc']} |")
        else:
            L.append(f"| {r['seed']} | {r['model']} | {r['val_macroF1']} | "
                     f"{r['test_macroF1']} | {r['test_acc']} |")

    L.append("\n## 3. Mean ± std over 5 seeds (test split)\n")
    L.append("| model | val macro-F1 | test macro-F1 |")
    L.append("|---|---|---|")
    for m in ("dummy", "logreg", "rf"):
        s = summary[m]
        L.append(f"| {m} | {s['val_mean']:.3f} ± {s['val_std']:.3f} | "
                 f"**{s['test_mean']:.3f} ± {s['test_std']:.3f}** |")

    L.append("\n## 4. Per-class metrics — Random Forest (mean over 5 seeds, test split)\n")
    L.append("| class | precision | recall | F1 | support/seed |")
    L.append("|---|---|---|---|---|")
    for c in CLASSES:
        p, r, f, s = pc_agg[c]
        L.append(f"| {c} | {p:.3f} | {r:.3f} | {f:.3f} | {s} |")

    L.append("\n## 5. Confusion matrix — Random Forest, seed 0 test split\n")
    L.append("Rows = true class, columns = predicted. Values are tile counts.\n")
    L.append("| true \\ pred | " + " | ".join(CLASSES) + " |")
    L.append("|" + "---|" * (len(CLASSES) + 1))
    for i, c in enumerate(CLASSES):
        L.append(f"| **{c}** | " + " | ".join(str(int(v)) for v in cm[i]) + " |")
    L.append("\nImage version: `out/confusion_rf_seed0.png` "
             "(blue diagonal = correct, red off-diagonal = confusion).\n")

    L.append("\n## 6. Top features (Random Forest importance)\n")
    L.append("| rank | feature | importance |")
    L.append("|---|---|---|")
    for k, name, imp in top_feat[:10]:
        L.append(f"| {k} | {name} | {imp} |")

    L.append("\n---\n")
    L.append("# 7. REAL-WORLD EVALUATION — EXPLORATORY ONLY\n")
    L.append("**No accuracy is claimed on real data.** The 47 unknown-origin records "
             "have no labels by policy; the 19 high-confidence records are evaluated "
             "only as *plausibility@3* against the pre-declared region→family table. "
             "Real photos pass through a domain shift (photo → 64×64 → k-means 8-color "
             "grid) that synthetic tiles never experienced.\n")

    L.append("### 7.1 Open-set confidence profile (max predicted probability)\n")
    L.append("| distribution | p10 | p25 | p50 | p75 | p90 | mean |")
    L.append("|---|---|---|---|---|---|---|")
    sv, rv = profile["synthetic_val_maxprob"], profile["real_all66_maxprob"]
    L.append(f"| synthetic val tiles | {sv['p10']} | {sv['p25']} | {sv['p50']} | "
             f"{sv['p75']} | {sv['p90']} | {profile['mean_syn']} |")
    L.append(f"| all 66 real images | {rv['p10']} | {rv['p25']} | {rv['p50']} | "
             f"{rv['p75']} | {rv['p90']} | {profile['mean_real']} |")
    L.append("\nCoverage trade-off (fraction of real images above threshold vs "
             "synthetic val tiles above the same threshold):\n")
    L.append("| threshold | real coverage | synthetic surviving |")
    L.append("|---|---|---|")
    for t in ("0.3", "0.4", "0.5", "0.6", "0.7"):
        L.append(f"| {t} | {profile['coverage_at_threshold'][t]} | "
                 f"{profile['synthetic_val_surviving'][t]} |")

    L.append(f"\n### 7.2 Plausibility@3 — the 19 high-confidence records\n")
    L.append(f"- Result: **{plaus['plausible']}/{plaus['n']} = "
             f"{plaus['plausibility_at_3']}**\n")
    L.append("| record | region claim | expected family | model top-3 | plausible |")
    L.append("|---|---|---|---|---|")
    for d in plaus["detail"]:
        L.append(f"| {d['record_id']} | {d['region']} | {', '.join(d['expected_family'])} | "
                 f"{', '.join(d['top3'])} | {'✓' if d['plausible'] else '✗'} |")

    L.append(f"\n### 7.3 Sensitivity — excluding the 5 fragment + 23 low-res flagged\n")
    L.append(f"- Result: **{sens['plausible']}/{sens['n_after_exclusions']} = "
             f"{sens['plausibility_at_3']}** (vs {plaus['plausibility_at_3']} with all "
             f"19) — flagged images "
             f"{'do not drive' if abs(sens['plausibility_at_3'] - plaus['plausibility_at_3']) < 0.15 else 'DO influence'} "
             f"the conclusion.\n")

    L.append("### 7.4 Per-record predictions\n")
    L.append("- Full top-3 with probabilities: `out/real_top3.csv` (all 66 records)")
    L.append("- 2D feature-space projection (PCA, synthetic vs real): `out/pca_scatter.csv`\n")

    L.append("## 8. Pre-registered decision (M4_PLAN §8)\n")
    L.append(f"- Synthetic test macro-F1: **{rf_f1:.3f} ± {rf_std:.3f}**")
    L.append(f"- Real plausibility@3: **{real_p3}**")
    L.append(f"\n> **{decision}**\n")

    L.append("## 9. Artifacts\n")
    L.append("out/runs.csv · out/summary.json · out/rf_per_class.csv · "
             "out/confusion_rf_seed0.png · out/rf_baseline.joblib · "
             "out/feature_spec.json · out/real_top3.csv · "
             "out/confidence_profile.json · out/plausibility.json · "
             "out/plausibility_sensitivity.json · out/pca_scatter.csv · "
             "out/split_sizes_seed0.json · out/rf_top_features.csv")

    report = "\n".join(L) + "\n"
    open(os.path.join(HERE, "report.md"), "w").write(report)
    print(report)
    print("\nreport.md written")


if __name__ == "__main__":
    main()
