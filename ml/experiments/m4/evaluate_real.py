#!/usr/bin/env python3
"""M4 real-world evaluation — EXPLORATORY ONLY (no accuracy claims).
Pipeline per the approved plan:
  photo --ffmpeg--> 64x64 RGB --MiniBatchKMeans(8)--> color-index grid
        --features.py--> RF baseline predict_proba --> top-3 audit
  + open-set confidence profile (synthetic val vs real)
  + plausibility@3 for the 19 high-confidence records (declared table)
  + sensitivity run (exclude 5 fragment + 23 low-res flagged)
Datasets read-only; v1 untouched; sklearn/numpy only."""
import os, sys, csv, json, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser("~/pylibs"))
sys.path.insert(0, HERE)
import numpy as np
from features import features
from sklearn.cluster import MiniBatchKMeans
import joblib

OUT = os.path.join(HERE, "out")
V2 = os.path.normpath(os.path.join(HERE, "..", "..", "dataset-real-v2"))
SYN = os.path.normpath(os.path.join(HERE, "..", "..", "dataset-synthetic"))

# Declared region -> expected style-family table (from the approved plan).
# Used ONLY for plausibility@3 on the 19 high-confidence records.
EXPECT = {
    "turkmen": ["gul"], "turkmen-yomut": ["gul"], "turkmen-tekke": ["gul"],
    "turkmen-salor": ["gul"], "herat": ["herati"],
    "persia": ["herati", "boteh", "lachak"],
    "baluch": ["geometric", "boteh"],
    "caucasus": ["geometric"], "caucasus-kazak": ["geometric"],
}


def load_rgb64(path):
    """JPEG/whatever -> 64x64 RGB raw via ffmpeg (installed tool, no new deps)."""
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", path,
           "-vf", "scale=64:64", "-frames:v", "1",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    r = subprocess.run(cmd, capture_output=True, timeout=120)
    if r.returncode != 0 or len(r.stdout) != 64 * 64 * 3:
        raise RuntimeError(f"ffmpeg decode failed for {path}: {r.stderr[:80]}")
    return np.frombuffer(r.stdout, dtype=np.uint8).reshape(64, 64, 3)


def quantize(rgb, k=8, seed=0):
    px = rgb.reshape(-1, 3).astype(np.float32) / 255.0
    km = MiniBatchKMeans(n_clusters=k, random_state=seed, n_init=3, batch_size=2048)
    labels = km.fit_predict(px)
    return labels.reshape(64, 64).astype(np.int16)


def main():
    art = joblib.load(os.path.join(OUT, "rf_baseline.joblib"))
    model, classes = art["model"], art["classes"]

    man = json.load(open(os.path.join(V2, "manifest-v2.json")))
    recs = man["records"]

    # ---- synthetic val-tile max-prob distribution (seed 0 split, same loader as training)
    from train_baseline import load_dataset, grouped_split, CLASSES
    Xs, ys, gs = load_dataset()
    _, va, _ = grouped_split(gs, ys, 0)
    val_prob = model.predict_proba(Xs[va])
    val_max = val_prob.max(axis=1)

    rows, real_max = [], []
    for r in recs:
        f = r["extra"]["file"]
        path = os.path.join(V2, "images", f)
        rgb = load_rgb64(path)
        grid = quantize(rgb)
        x = features(grid).reshape(1, -1)
        prob = model.predict_proba(x)[0]
        top = np.argsort(prob)[::-1][:3]
        real_max.append(float(prob[top[0]]))
        rows.append({
            "record_id": r["record_id"], "title": r["title"][:60],
            "region_claim": r["region_claim"],
            "confidence": r["provenance_confidence"],
            "top1": classes[top[0]], "p1": round(float(prob[top[0]]), 3),
            "top2": classes[top[1]], "p2": round(float(prob[top[1]]), 3),
            "top3": classes[top[2]], "p3": round(float(prob[top[2]]), 3),
        })

    with open(os.path.join(OUT, "real_top3.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    # ---- open-set confidence profile
    real_max = np.array(real_max)
    qs = lambda a: {f"p{p}": round(float(np.percentile(a, p)), 3) for p in (10, 25, 50, 75, 90)}
    profile = {
        "synthetic_val_maxprob": qs(val_max),
        "real_all66_maxprob": qs(real_max),
        "mean_syn": round(float(val_max.mean()), 3),
        "mean_real": round(float(real_max.mean()), 3),
    }
    # coverage/rejection trade-off: fraction of real images kept at threshold t
    profile["coverage_at_threshold"] = {
        str(t): round(float((real_max >= t).mean()), 3) for t in (0.3, 0.4, 0.5, 0.6, 0.7)
    }
    # fraction of synthetic val tiles that would survive the same thresholds
    profile["synthetic_val_surviving"] = {
        str(t): round(float((val_max >= t).mean()), 3) for t in (0.3, 0.4, 0.5, 0.6, 0.7)
    }
    json.dump(profile, open(os.path.join(OUT, "confidence_profile.json"), "w"), indent=1)

    # ---- plausibility@3 for the 19 high-confidence records
    hi = [r for r in rows if r["confidence"] == "high"]
    hits, detail = 0, []
    for r in hi:
        exp = EXPECT.get(r["region_claim"], [])
        got = {r["top1"], r["top2"], r["top3"]}
        ok = bool(exp and (set(exp) & got))
        hits += int(ok)
        detail.append({"record_id": r["record_id"], "region": r["region_claim"],
                       "expected_family": exp, "top3": [r["top1"], r["top2"], r["top3"]],
                       "plausible": ok})
    plaus = {"n": len(hi), "plausible": hits,
             "plausibility_at_3": round(hits / max(len(hi), 1), 3), "detail": detail}
    json.dump(plaus, open(os.path.join(OUT, "plausibility.json"), "w"), indent=1)

    # ---- sensitivity: exclude 5 fragment + 23 low-res flagged
    frag_ids = {r["record_id"] for r in recs if r.get("extra", {}).get("qc_note")}
    low_ids = {r["record_id"] for r in recs if r["extra"].get("qc", {}).get("w", 9999) < 500}
    keep_rows = [r for r in hi if r["record_id"] not in frag_ids and r["record_id"] not in low_ids]
    hits2 = 0
    for r in keep_rows:
        exp = EXPECT.get(r["region_claim"], [])
        got = {r["top1"], r["top2"], r["top3"]}
        hits2 += int(bool(exp and (set(exp) & got)))
    sens = {"n_after_exclusions": len(keep_rows),
            "plausible": hits2,
            "plausibility_at_3": round(hits2 / max(len(keep_rows), 1), 3)}
    json.dump(sens, open(os.path.join(OUT, "plausibility_sensitivity.json"), "w"), indent=1)

    # ---- PCA 2D scatter: synthetic val tiles vs all real records (numpy only)
    Xr = []
    for r in recs:
        rgb = load_rgb64(os.path.join(V2, "images", r["extra"]["file"]))
        Xr.append(features(quantize(rgb)))
    Xr = np.array(Xr)
    Xall = np.vstack([Xs[va], Xr])
    mu, sd = Xall.mean(0), Xall.std(0) + 1e-9
    Z = (Xall - mu) / sd
    C = (Z.T @ Z) / len(Z)
    evals, evecs = np.linalg.eigh(C)
    P = evecs[:, ::-1][:, :2]
    proj = Z @ P
    with open(os.path.join(OUT, "pca_scatter.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["pc1", "pc2", "kind", "label"])
        for i in range(len(va)):
            w.writerow([round(float(proj[i, 0]), 4), round(float(proj[i, 1]), 4),
                        "synthetic", CLASSES[int(ys[va[i]])]])
        for j, r in enumerate(recs):
            w.writerow([round(float(proj[len(va) + j, 0]), 4),
                        round(float(proj[len(va) + j, 1]), 4),
                        "real", r["region_claim"]])

    print(json.dumps(profile, indent=1))
    print(f"\nplausibility@3 (19 high-conf): {hits}/{len(hi)} = {plaus['plausibility_at_3']}")
    print(f"sensitivity (excluding flagged): {hits2}/{sens['n_after_exclusions']} = {sens['plausibility_at_3']}")
    print("\ntop-3 audit saved -> real_top3.csv | pca_scatter.csv")


if __name__ == "__main__":
    main()
