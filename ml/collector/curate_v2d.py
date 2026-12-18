#!/usr/bin/env python3
"""Final curation action for v2 (cell-verified on the CURRENT sheet):
reject met:456976 — archival in-situ photo (two rugs on wooden plank floor,
shoe/foot visible at frame edge), same verified category as met:456978.
Both were Met archival documentation photos of rugs in a room, not object
photographs. Idempotent."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, "..", "dataset-real-v2"))
STATE = os.path.join(BASE, "manifest-v2.json")
IMG = os.path.join(BASE, "images")

d = json.load(open(STATE))
rec = next((r for r in d["records"] if r["record_id"] == "met:456976"), None)
if rec is None:
    print("already applied — nothing to do")
else:
    f = rec.get("extra", {}).get("file")
    if f and os.path.exists(os.path.join(IMG, f)):
        os.remove(os.path.join(IMG, f))
    d["rejected"].append({"record_id": rec["record_id"], "title": rec["title"],
                          "reason": "visual review (cell-level): archival in-situ photo — "
                                    "two rugs on a wooden plank floor with a shoe/foot "
                                    "visible; not an object photograph (same verified "
                                    "category as met:456978)",
                          "full_record": rec})
    d["records"] = [r for r in d["records"] if r["record_id"] != rec["record_id"]]
    json.dump(d, open(STATE, "w"), indent=1, ensure_ascii=False)
    print("rejected met:456976")
print(f"FINAL: records={len(d['records'])} rejected={len(d['rejected'])}")
