#!/usr/bin/env python3
"""Phase B evaluation: existing M4 RF on the FROZEN real test set (new pipeline).
Read-only: no training, no tuning, no dataset writes.
Reports crop counts AND object counts (condition 7). Object-level = majority vote."""
import os, sys, json, csv, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser("~/pylibs"))
sys.path.insert(0, HERE)
import numpy as np
import joblib

OUT = os.path.join(HERE, "out", "phase_b")
bench = json.load(open(os.path.join(OUT, "benchmark.json")))
objs = json.load(open(os.path.join(OUT, "objects.json")))
rows = list(csv.DictReader(open(os.path.join(OUT, "crops.csv"))))
X = np.load(os.path.join(OUT, "features_all.npy"))
idx = {r["crop_id"]: int(r["row"])
       for r in csv.DictReader(open(os.path.join(OUT, "features_index.csv")))}

art = joblib.load(os.path.normpath(os.path.join(HERE, "..", "m4", "out", "rf_baseline.joblib")))
model, classes = art["model"], art["classes"]

test_objs = {o["record_id"]: o for o in objs if o.get("split") == "test"}
test_rows = [r for r in rows if r["record_id"] in test_objs]
print(f"frozen test: {len(test_objs)} objects, {len(test_rows)} crops "
      f"(pool crops untouched: {sum(1 for r in rows if r['split']=='pool')})")

per_obj = {rid: [] for rid in test_objs}
p1s = []
for r in test_rows:
    x = X[idx[r["crop_id"]]].reshape(1, -1)
    pr = model.predict_proba(x)[0]
    top = np.argsort(pr)[::-1][:3]
    per_obj[r["record_id"]].append((int(top[0]), float(pr[top[0]]), pr))
    p1s.append(float(pr[top[0]]))

# crop level
exp_of = {rid: set(o["expected_styles"]) for rid, o in test_objs.items()}
def plausible(top3, exp):
    return any(classes[t] in exp for t in top3)

crop_plaus = 0
for rid, lst in per_obj.items():
    for t1, _, pr in lst:
        top3 = np.argsort(pr)[::-1][:3]
        crop_plaus += plausible(top3, exp_of[rid])
crop_plaus_rate = crop_plaus / len(test_rows)

# object level: majority top-1 + aggregated top-3 (highest mean proba)
obj_results = []
for rid, lst in sorted(per_obj.items()):
    c1 = collections.Counter(t[0] for t in lst)
    maj1 = c1.most_common(1)[0][0]
    mean_pr = np.mean([t[2] for t in lst], axis=0)
    agg3 = np.argsort(mean_pr)[::-1][:3]
    obj_results.append({
        "record_id": rid, "region": test_objs[rid]["region"],
        "n_crops": len(lst),
        "majority_top1": classes[maj1],
        "expected": sorted(exp_of[rid]),
        "majority_top1_plausible": classes[maj1] in exp_of[rid],
        "agg_top3_plausible": plausible(agg3, exp_of[rid]),
        "agg_top3": [classes[c] for c in agg3],
        "crop_top1_votes": {classes[k]: v for k, v in c1.most_common()},
    })

maj_plaus = sum(o["majority_top1_plausible"] for o in obj_results)
agg3_plaus = sum(o["agg_top3_plausible"] for o in obj_results)

res = {
    "note": "existing M4 RF (unchanged) on Phase B frozen test via NEW pipeline — "
            "BEFORE results; no training or tuning performed",
    "frozen_test": {"objects": len(test_objs), "crops": len(test_rows)},
    "crop_level": {
        "crops": len(test_rows),
        "mean_top1_confidence": round(float(np.mean(p1s)), 3),
        "plausibility_at3": round(crop_plaus_rate, 3),
        "plausible_crops": crop_plaus,
    },
    "object_level": {
        "objects": len(obj_results),
        "majority_top1_plausible": f"{maj_plaus}/{len(obj_results)}",
        "aggregated_top3_plausible": f"{agg3_plaus}/{len(obj_results)}",
        "detail": obj_results,
    },
}
json.dump(res, open(os.path.join(HERE, "out", "phase_b_eval.json"), "w"), indent=1)
d = json.loads(json.dumps(res)); d["object_level"]["detail"] = "…"
print(json.dumps(d, indent=1))
for o in obj_results:
    print(f"  {o['record_id']:22s} {o['region']:16s} crops={o['n_crops']:3d} "
          f"top1={o['majority_top1']:10s} expected={','.join(o['expected'])} "
          f"top3ok={o['agg_top3_plausible']}")
