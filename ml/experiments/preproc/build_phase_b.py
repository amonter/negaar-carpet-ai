#!/usr/bin/env python3
"""Phase B: build the FROZEN real-crop benchmark from the 66 existing photos.
Conditions implemented:
  - 19 high-confidence objects -> labeled crops; 47 unknown -> EXPLORATORY ONLY
  - overlapping 64x64 crops via the NEW deterministic pipeline (Phase A)
  - split by OBJECT (all crops of one carpet in exactly one split)
  - test split chosen deterministically (sorted by region+id, every 4th object),
    frozen from now on; pool split is future training material (UNUSED now)
  - counts reported as crops AND objects; no dataset writes; no training."""
import os, sys, json, csv, hashlib, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser("~/pylibs"))
sys.path.insert(0, HERE)
import numpy as np
from pipeline import extract_crops, grid_sha
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "m4")))
from features import features

V2 = os.path.normpath(os.path.join(HERE, "..", "..", "dataset-real-v2"))
OUT = os.path.join(HERE, "out", "phase_b")
os.makedirs(os.path.join(OUT, "crops"), exist_ok=True)

# Same pre-registered region -> expected style-family table as M4 (unchanged).
EXPECT = {
    "turkmen": ["gul"], "turkmen-yomut": ["gul"], "turkmen-tekke": ["gul"],
    "turkmen-salor": ["gul"], "herat": ["herati"],
    "persia": ["herati", "boteh", "lachak"],
    "baluch": ["geometric", "boteh"],
    "caucasus": ["geometric"], "caucasus-kazak": ["geometric"],
}

man = json.load(open(os.path.join(V2, "manifest-v2.json")))
recs = man["records"]
assert len(recs) == 66, f"expected 66 records, got {len(recs)}"

# pipeline fingerprint for the frozen benchmark record
fp = hashlib.sha256()
for f in ("pipeline.py", "palette.py"):
    fp.update(open(os.path.join(HERE, f), "rb").read())

objects = []
crop_rows = []
X_all, ids_all = [], []
for r in recs:
    rid = r["record_id"]
    path = os.path.join(V2, "images", r["extra"]["file"])
    crops, (H, W) = extract_crops(path, min_side=256, stride=32)
    region = r["region_claim"]
    conf = r["provenance_confidence"]
    labeled = conf == "high" and region in EXPECT
    od = os.path.join(OUT, "crops", rid)
    os.makedirs(od, exist_ok=True)
    for x, y, g in crops:
        cid = f"{rid}:{x}:{y}"
        open(os.path.join(od, f"crop_{x}_{y}.bin"), "wb").write(g.tobytes())
        X_all.append(features(g))
        ids_all.append(cid)
        crop_rows.append({"crop_id": cid, "record_id": rid, "x": x, "y": y,
                          "sha256": grid_sha(g),
                          "role": "labeled" if labeled else "exploratory",
                          "region": region})
    objects.append({"record_id": rid, "region": region,
                    "provenance_confidence": conf,
                    "expected_styles": EXPECT.get(region, []),
                    "n_crops": len(crops), "frame": [H, W],
                    "role": "labeled" if labeled else "exploratory"})

labeled_objs = [o for o in objects if o["role"] == "labeled"]
expl_objs = [o for o in objects if o["role"] == "exploratory"]

# deterministic FROZEN TEST: sort labeled objects by (region, record_id),
# every 4th object -> test (5 objects), rest -> pool (future training only)
labeled_objs.sort(key=lambda o: (o["region"], o["record_id"]))
test_idx = set(range(0, len(labeled_objs), 4))
for i, o in enumerate(labeled_objs):
    o["split"] = "test" if i in test_idx else "pool"
for o in expl_objs:
    o["split"] = "none"

byid = {o["record_id"]: o for o in objects}
for row in crop_rows:
    row["split"] = byid[row["record_id"]]["split"]

with open(os.path.join(OUT, "crops.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(crop_rows[0].keys()))
    w.writeheader()
    w.writerows(crop_rows)

X_all = np.array(X_all, dtype=np.float64)
np.save(os.path.join(OUT, "features_all.npy"), X_all)
with open(os.path.join(OUT, "features_index.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["row", "crop_id"])
    for i, cid in enumerate(ids_all):
        w.writerow([i, cid])

n_test_crops = sum(o["n_crops"] for o in labeled_objs if o["split"] == "test")
bench = {
    "frozen": True,
    "created_from": "dataset-real-v2 manifest-v2.json (66 objects, read-only)",
    "pipeline_sha256": fp.hexdigest(),
    "crop_spec": {"tile": 64, "min_side": 256, "stride": 32},
    "objects_total": 66,
    "labeled_objects": len(labeled_objs),
    "exploratory_objects": len(expl_objs),
    "crops_total": len(crop_rows),
    "labeled_crops": sum(o["n_crops"] for o in labeled_objs),
    "exploratory_crops": sum(o["n_crops"] for o in expl_objs),
    "frozen_test_objects": [o["record_id"] for o in labeled_objs if o["split"] == "test"],
    "frozen_test_crops": n_test_crops,
    "pool_objects": [o["record_id"] for o in labeled_objs if o["split"] == "pool"],
    "expect_table": EXPECT,
    "rule": "crops of one object never cross splits; test is frozen for all "
            "future phases; pool is unused until a separately approved "
            "training phase",
}
json.dump(bench, open(os.path.join(OUT, "benchmark.json"), "w"), indent=1)
json.dump(objects, open(os.path.join(OUT, "objects.json"), "w"), indent=1)

print(json.dumps({k: v for k, v in bench.items() if k != "expect_table"}, indent=1))
print("region x split (objects):")
print(collections.Counter((o["region"], o["split"]) for o in labeled_objs))
