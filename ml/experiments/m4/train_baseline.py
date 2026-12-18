#!/usr/bin/env python3
"""M4 baseline training — grouped splits by source carpet, 3 models, 5 seeds.
Datasets are opened READ-ONLY. Outputs land in ml/experiments/m4/out/.
Real images are never touched here (synthetic-only training/evaluation)."""
import os, sys, csv, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser("~/pylibs"))   # local numpy/sklearn
sys.path.insert(0, HERE)
import numpy as np
from features import load_tile, features, feature_names, FEATURE_SPEC

from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (f1_score, accuracy_score, precision_recall_fscore_support,
                             confusion_matrix)
import joblib

SYN = os.path.normpath(os.path.join(HERE, "..", "..", "dataset-synthetic"))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
CLASSES = ["bam", "boteh", "filpai", "geometric", "gul",
           "herati", "kilim", "lachak", "modern"]
SEEDS = [0, 1, 2, 3, 4]


def load_dataset():
    rows = [r for r in csv.DictReader(open(os.path.join(SYN, "labels_qc.csv")))
            if r["qc"] == "keep" and r["style"] in CLASSES]
    X, y, groups = [], [], []
    for r in rows:
        g = load_tile(os.path.join(SYN, "tiles", r["tile_id"] + ".bin"))
        X.append(features(g))
        y.append(CLASSES.index(r["style"]))
        groups.append(r["source_carpet"])
    return np.array(X), np.array(y), np.array(groups)


def grouped_split(groups, y, seed):
    """Per class: shuffle its carpets, assign ~10%/10% to val/test (>=1 each)."""
    rng = np.random.RandomState(seed)
    train_idx, val_idx, test_idx = [], [], []
    for ci in range(len(CLASSES)):
        carpets = sorted({groups[i] for i in np.where(y == ci)[0]})
        idx_by_carpet = {c: [i for i in np.where(y == ci)[0] if groups[i] == c]
                         for c in carpets}
        order = rng.permutation(len(carpets))
        n = len(carpets)
        n_test = max(1, int(round(0.1 * n)))
        n_val = max(1, int(round(0.1 * n)))
        test_c = [carpets[i] for i in order[:n_test]]
        val_c = [carpets[i] for i in order[n_test:n_test + n_val]]
        train_c = [carpets[i] for i in order[n_test + n_val:]]
        for c in train_c:
            train_idx += idx_by_carpet[c]
        for c in val_c:
            val_idx += idx_by_carpet[c]
        for c in test_c:
            test_idx += idx_by_carpet[c]
    return np.array(train_idx), np.array(val_idx), np.array(test_idx)


def make_models(seed):
    return {
        "dummy": DummyClassifier(strategy="most_frequent"),
        "logreg": LogisticRegression(max_iter=2000, C=1.0,
                                     class_weight="balanced", random_state=seed),
        "rf": RandomForestClassifier(n_estimators=400, class_weight="balanced",
                                     random_state=seed, n_jobs=2),
    }


def main():
    t0 = time.time()
    # idempotent: clear append-mode per-class file from any previous run
    pcp = os.path.join(OUT, "rf_per_class.csv")
    if os.path.exists(pcp):
        os.remove(pcp)
    X, y, groups = load_dataset()
    names = feature_names()
    print(f"dataset: X={X.shape}, classes={len(CLASSES)}, carpets={len(set(groups))}")

    # leakage verification (once, seed 0)
    tr, va, te = grouped_split(groups, y, 0)
    assert not (set(groups[tr]) & set(groups[va])), "leakage train/val!"
    assert not (set(groups[tr]) & set(groups[te])), "leakage train/test!"
    assert not (set(groups[va]) & set(groups[te])), "leakage val/test!"
    print("leakage check (seed 0): no shared source carpets across splits ✓")
    dist = {s: {CLASSES[c]: int((y[i] == c).sum()) for c in range(len(CLASSES))}
            for s, i in (("train", tr), ("val", va), ("test", te))}
    json.dump(dist, open(os.path.join(OUT, "split_sizes_seed0.json"), "w"), indent=1)
    print("split tile counts (seed 0):", {s: len(v) for s, v in dist.items()})

    rows_out = []
    best_overall = None
    for seed in SEEDS:
        tr, va, te = grouped_split(groups, y, seed)
        for mname, model in make_models(seed).items():
            model.fit(X[tr], y[tr])
            val_pred = model.predict(X[va])
            test_pred = model.predict(X[te])
            val_f1 = f1_score(y[va], val_pred, average="macro", zero_division=0)
            test_f1 = f1_score(y[te], test_pred, average="macro", zero_division=0)
            test_acc = accuracy_score(y[te], test_pred)
            rows_out.append({"seed": seed, "model": mname, "val_macroF1": round(val_f1, 4),
                             "test_macroF1": round(test_f1, 4), "test_acc": round(test_acc, 4)})
            print(f"seed {seed} {mname:<7} val={val_f1:.3f} test={test_f1:.3f} acc={test_acc:.3f}")
            if mname == "rf" and seed == 0:
                cm = confusion_matrix(y[te], test_pred, labels=range(len(CLASSES)))
                np.save(os.path.join(OUT, "cm_rf_seed0.npy"), cm)
                imp = model.feature_importances_
                order = np.argsort(imp)[::-1][:15]
                with open(os.path.join(OUT, "rf_top_features.csv"), "w", newline="") as f:
                    w = csv.writer(f)
                    w.writerow(["rank", "feature", "importance"])
                    for k, i in enumerate(order, 1):
                        w.writerow([k, names[i], round(float(imp[i]), 4)])
            # per-class metrics for rf on each seed's test (saved for the report)
            if mname == "rf":
                p, r, f1s, sup = precision_recall_fscore_support(
                    y[te], test_pred, labels=range(len(CLASSES)), zero_division=0)
                for c in range(len(CLASSES)):
                    rows_out[-1]  # keep structure
                    with open(os.path.join(OUT, "rf_per_class.csv"), "a", newline="") as f:
                        w = csv.writer(f)
                        if seed == 0 and c == 0:
                            w.writerow(["seed", "class", "precision", "recall", "f1", "support"])
                        w.writerow([seed, CLASSES[c], round(float(p[c]), 3), round(float(r[c]), 3),
                                    round(float(f1s[c]), 3), int(sup[c])])
        # model selection by validation macro-F1 (this seed)
        cand = [r for r in rows_out if r["seed"] == seed]
        best = max(cand, key=lambda r: r["val_macroF1"])
        rows_out.append({"seed": seed, "model": f"SELECTED->{best['model']}",
                         "val_macroF1": best["val_macroF1"],
                         "test_macroF1": best["test_macroF1"], "test_acc": best["test_acc"]})
        print(f"seed {seed} selected: {best['model']} (test {best['test_macroF1']:.3f})")

    with open(os.path.join(OUT, "runs.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["seed", "model", "val_macroF1", "test_macroF1", "test_acc"])
        w.writeheader()
        w.writerows(rows_out)

    # mean±std per model over seeds
    summary = {}
    for m in ("dummy", "logreg", "rf"):
        t = [r["test_macroF1"] for r in rows_out if r["model"] == m]
        v = [r["val_macroF1"] for r in rows_out if r["model"] == m]
        summary[m] = {"val_mean": round(float(np.mean(v)), 4), "val_std": round(float(np.std(v)), 4),
                      "test_mean": round(float(np.mean(t)), 4), "test_std": round(float(np.std(t)), 4)}
    print("\nsummary (test macro-F1 mean±std over 5 seeds):")
    for m, s in summary.items():
        print(f"  {m:<7} {s['test_mean']:.3f} ± {s['test_std']:.3f}   (val {s['val_mean']:.3f})")
    json.dump(summary, open(os.path.join(OUT, "summary.json"), "w"), indent=1)

    # refit final RF on train+val of seed 0 and save artifact + spec
    tr, va, te = grouped_split(groups, y, 0)
    final = RandomForestClassifier(n_estimators=400, class_weight="balanced",
                                   random_state=0, n_jobs=2)
    final.fit(np.vstack([X[tr], X[va]]), np.hstack([y[tr], y[va]]))
    joblib.dump({"model": final, "classes": CLASSES},
                os.path.join(OUT, "rf_baseline.joblib"))
    json.dump(FEATURE_SPEC, open(os.path.join(OUT, "feature_spec.json"), "w"), indent=1)
    print(f"\nartifact saved (refit on train+val, seed 0). total time {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
