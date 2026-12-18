#!/usr/bin/env python3
"""Repair pass for v2 curation (position-mapping bug found and fixed).

What happened: curation tags/deletions were keyed to contact-sheet cell
numbers, but the cell->file mapping shifted when a file was deleted, so
met:447491 was deleted in place of the actual problem image.

This script, using ONLY cell-verified and title-based evidence:
1. strips all position-derived extra.qc_note/extra.scope_note tags
2. restores met:447491 (wrongly deleted): re-downloads its image, re-runs QC,
   removes its rejection entry
3. rejects met:206501 (verified: furnished room interior, carpet ~25-30% of
   frame) and met:456978 (verified: in-situ archival photo with people's
   feet/legs and rolled carpets visible) — images deleted, full records kept
   in the rejection log
4. re-applies title-based advisory notes (fragment/embroidered titles) which
   do not depend on sheet coordinates
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from base import fetch, RECORD_SCHEMA
import qc

BASE = os.path.normpath(os.path.join(HERE, "..", "dataset-real-v2"))
STATE = os.path.join(BASE, "manifest-v2.json")
IMG = os.path.join(BASE, "images")

d = json.load(open(STATE))

# ---- 1) strip ALL position-derived tags everywhere
stripped = 0
for r in d["records"]:
    e = r.get("extra") or {}
    for k in ("qc_note", "scope_note"):
        if k in e:
            e.pop(k)
            stripped += 1
print(f"stripped stale tags: {stripped}")

# ---- 2) restore met:447491
restored = None
keep_rej = []
for x in d["rejected"]:
    if x["record_id"] == "met:447491" and "full_record" in x:
        rec = x["full_record"]
        fname = rec["extra"]["file"]
        path = os.path.join(IMG, fname)
        if not os.path.exists(path):
            data = fetch(rec["image_url"], timeout=90, binary=True)
            tmp = path + ".tmp"
            with open(tmp, "wb") as f:
                f.write(data)
            ok, m, why = qc.check(tmp)
            if not ok:
                os.remove(tmp)
                print(f"RESTORE FAILED QC: {why}")
                keep_rej.append(x)
                continue
            os.replace(tmp, path)
            rec["extra"]["qc"] = m
        d["records"].append(rec)
        restored = rec["record_id"]
        print(f"restored: {restored} ({os.path.getsize(path)//1024} KB)")
    else:
        keep_rej.append(x)
d["rejected"] = keep_rej

# ---- 3) cell-verified rejections
REJECTS = {
    "met:206501": "visual review (cell-level): photo shows a furnished period-room "
                  "interior; the carpet is only ~25-30% of the frame — not an object "
                  "photograph (verified by cropped-cell inspection)",
    "met:456978": "visual review (cell-level): archival in-situ photo on a wooden "
                  "floor with people's feet/legs and rolled carpets visible — not an "
                  "object photograph (verified by cropped-cell inspection)",
}
for rid, reason in REJECTS.items():
    rec = next((r for r in d["records"] if r["record_id"] == rid), None)
    if rec is None:
        print(f"skip (not present): {rid}")
        continue
    f = rec.get("extra", {}).get("file")
    if f and os.path.exists(os.path.join(IMG, f)):
        os.remove(os.path.join(IMG, f))
    d["rejected"].append({"record_id": rid, "title": rec["title"], "reason": reason,
                          "full_record": rec})
    d["records"] = [r for r in d["records"] if r["record_id"] != rid]
    print(f"rejected: {rid} — image removed, provenance kept in log")

# ---- 4) title-based advisory notes (coordinate-independent)
FRAG_TITLE = ("title states fragment/embroidered textile — decide: pile-carpet "
              "class or exclude (title-based note, no sheet coordinates used)")
n = 0
for r in d["records"]:
    t = (r["title"] or "").lower()
    if any(w in t for w in ("fragment", "embroidered carpet")):
        r.setdefault("extra", {}).setdefault("qc_note", FRAG_TITLE)
        n += 1
print(f"title-based fragment notes: {n}")

json.dump(d, open(STATE, "w"), indent=1, ensure_ascii=False)
print(f"\nFINAL: records={len(d['records'])} rejected={len(d['rejected'])}")
print("images on disk:", len([f for f in os.listdir(IMG) if f.endswith('.jpg')]))
