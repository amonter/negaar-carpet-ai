#!/usr/bin/env python3
"""Validate every v2 record against the collector schema; flag inconsistencies.
Prints a per-record table and hard counts for the final review report."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from base import RECORD_SCHEMA

STATE = os.path.join(HERE, "..", "dataset-real-v2", "manifest-v2.json")
IMG_DIR = os.path.join(HERE, "..", "dataset-real-v2", "images")
d = json.load(open(STATE))
recs = d["records"]

required = [k for k in RECORD_SCHEMA]
bad = 0
for r in recs:
    missing = [k for k in required if r.get(k) in (None, "", [], {})]
    if missing:
        bad += 1
        print(f"  EMPTY {r['record_id']}: {missing}")
    f = (r.get("extra") or {}).get("file")
    if not f or not os.path.exists(os.path.join(IMG_DIR, f)):
        bad += 1
        print(f"  FILE MISSING {r['record_id']}")
    if r["region_claim"] == "unknown" and r["provenance_confidence"] != "none":
        bad += 1
        print(f"  CONFIDENCE MISMATCH (unknown but conf!=none) {r['record_id']}")
    if r["region_claim"] != "unknown" and r["provenance_confidence"] != "high":
        bad += 1
        print(f"  CONFIDENCE MISMATCH (claim but conf!=high) {r['record_id']}")
    if not r["region_basis"]:
        bad += 1
        print(f"  NO REGION BASIS {r['record_id']}")

print(f"\nVALIDATION: {len(recs)} records, problems: {bad}")
print()
# compact table for the report
for i, r in enumerate(recs, 1):
    qcm = r.get("extra", {}).get("qc", {})
    print(f"{i:>2}. {r['record_id']:<22} {r['region_claim']:<16} "
          f"conf={r['provenance_confidence']:<5} {qcm.get('w','?')}x{qcm.get('h','?')} "
          f"| {r['title'][:44]}")
