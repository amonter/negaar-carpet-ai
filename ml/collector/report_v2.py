#!/usr/bin/env python3
"""Summary report for the v2 bulk collection (for user review).
Reads dataset-real-v2/manifest-v2.json and prints:
record counts per source, license breakdown, regional labels (incl. unknown),
rejected-record reasons, file verification. Also writes summary-v2.json."""
import json, os, collections

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "..", "dataset-real-v2", "manifest-v2.json")
IMG_DIR = os.path.join(HERE, "..", "dataset-real-v2", "images")

d = json.load(open(STATE))
recs, rej = d["records"], d["rejected"]

print(f"=== v2 BULK COLLECTION SUMMARY ===")
print(f"records: {len(recs)}   rejected (logged): {len(rej)}")

by_src = collections.Counter(r["source"] for r in recs)
print("\n-- records by source --")
for s, n in by_src.most_common():
    print(f"  {s:<10} {n}")

lic = collections.Counter((r["license"] or "?").lower()[:30] for r in recs)
print("\n-- licenses --")
for l, n in lic.most_common():
    print(f"  {l:<32} {n}")

print("\n-- regional labels by source --")
for s in sorted(by_src):
    reg = collections.Counter(r["region_claim"] for r in recs if r["source"] == s)
    print(f"  {s}: " + ", ".join(f"{k}×{v}" for k, v in reg.most_common()))

reg_all = collections.Counter(r["region_claim"] for r in recs)
unk = [r for r in recs if r["region_claim"] == "unknown"]
print(f"\n-- unknown-origin records: {len(unk)} of {len(recs)} "
      f"({100*len(unk)//max(1,len(recs))}%) — all with region_basis recorded --")
conf = collections.Counter(r["provenance_confidence"] for r in recs)
print("-- provenance confidence --")
for c, n in conf.most_common():
    print(f"  {c:<8} {n}")

print("\n-- rejected records by reason --")
for reason, n in collections.Counter(x["reason"][:60] for x in rej).most_common(12):
    print(f"  {n:>4}  {reason}")

# file verification
files = os.listdir(IMG_DIR) if os.path.isdir(IMG_DIR) else []
have = {r["extra"].get("file") for r in recs if r["extra"].get("file")}
missing = have - set(files)
mb = sum(os.path.getsize(os.path.join(IMG_DIR, f)) for f in files) / 1e6
print(f"\n-- files on disk: {len(files)} ({mb:.1f} MB), missing from records: {len(missing)}")
qc_fail = [r for r in recs if r["extra"].get("qc", {}).get("w", 0) < 500]
print(f"-- records with image width <500px (flagged for review): {len(qc_fail)}")

json.dump({"records": len(recs), "by_source": dict(by_src), "licenses": dict(lic),
           "regions_all": dict(reg_all), "rejected": dict(
               collections.Counter(x["reason"][:60] for x in rej)),
           "files": len(files), "mb": round(mb, 1)},
          open(os.path.join(HERE, "..", "dataset-real-v2", "summary-v2.json"), "w"), indent=1)
print("\nsummary-v2.json written")
