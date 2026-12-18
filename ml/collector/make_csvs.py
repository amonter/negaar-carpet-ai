#!/usr/bin/env python3
"""Regenerate sources.csv + rejected.csv from the current manifest state."""
import json, csv, os

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, "..", "dataset-real-v2"))
d = json.load(open(os.path.join(BASE, "manifest-v2.json")))

rows = [["record_id", "source", "object_id", "title", "institution", "license",
         "license_basis", "author", "date_created", "materials", "culture_verbatim",
         "region_claim", "region_basis", "provenance_confidence", "source_url",
         "image_url", "access_date", "width_px", "height_px", "qc_note"]]
for r in d["records"]:
    e = r.get("extra", {})
    q = e.get("qc", {})
    rows.append([r["record_id"], r["source"], r["object_id"], r["title"],
                 r["institution"], r["license"], r["license_basis"], r["author"],
                 r["date_created"], r["materials"], r["culture_verbatim"],
                 r["region_claim"], r["region_basis"], r["provenance_confidence"],
                 r["source_url"], r["image_url"], r["access_date"],
                 q.get("w", ""), q.get("h", ""), e.get("qc_note", "")])
with open(os.path.join(BASE, "sources.csv"), "w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows(rows)

rej = [["record_id", "title", "reason"]] + [
    [x["record_id"], x.get("title", ""), x["reason"]] for x in d["rejected"]]
with open(os.path.join(BASE, "rejected.csv"), "w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows(rej)
print(f"sources.csv: {len(rows)-1} rows | rejected.csv: {len(rej)-1} rows")
