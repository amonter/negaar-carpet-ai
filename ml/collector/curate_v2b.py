#!/usr/bin/env python3
"""Map contact-sheet cell positions (alphabetical filename order, 1-based,
10 per row) to records; apply cross-reviewer-agreed fixes with reasons.
Reviewers A and B independently flagged:
  - cell 46: room interior (bed, chandelier) -> reject, delete image
  - cell 8: fragment + faded (flagged by both reviewers, different reasons) -> tag
  - cell 65: very dark, pattern nearly unreadable -> qc_note tag
  - cells 67, 68: in-situ/floor installation shots -> qc_note tag
  - cells 9, 10, 19, 35: textile fragments/tapestry, not pile carpets -> tag
  - Navajo/Southwestern cluster (cells 2-5, 12-17): out-of-scope tradition
    -> scope_note tag (exclusion decision left to user review)
"""
import json, os, re, sys

BASE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     "..", "dataset-real-v2"))
STATE = os.path.join(BASE, "manifest-v2.json")
IMG = os.path.join(BASE, "images")

d = json.load(open(STATE))
by_file = {r["extra"]["file"]: r for r in d["records"] if r.get("extra", {}).get("file")}
cells = sorted(os.listdir("/tmp/thumbs_v2"))          # same glob order as the sheet
print(f"cells: {len(cells)}, records with files: {len(by_file)}")

def rec(pos):                                         # 1-based cell position
    return by_file.get(cells[pos - 1])

def show(positions):
    for p in positions:
        r = rec(p)
        if r is None:
            print(f"  cell {p:>2} -> (no record mapped!)")
        else:
            print(f"  cell {p:>2} -> {r['record_id']:<22} {r['title'][:46]}")

print("\n-- reviewer-flagged cells --")
show([46, 65, 67, 68, 8, 9, 10, 19, 35, 2, 3, 4, 5, 12, 13, 14, 15, 16, 17])

if "--dry" in sys.argv:
    print("\nDRY RUN — no changes made.")
    sys.exit(0)

# ---- act: cell 46 reject (both reviewers: room interior, not the object)
r46 = rec(46)
if r46:
    f = r46["extra"].get("file")
    if f and os.path.exists(os.path.join(IMG, f)):
        os.remove(os.path.join(IMG, f))
    d["rejected"].append({"record_id": r46["record_id"], "title": r46["title"],
                          "reason": "photo shows a furnished room interior, not the "
                                    "carpet object (two independent visual reviews)",
                          "full_record": r46})   # full provenance preserved
    d["records"] = [x for x in d["records"] if x["record_id"] != r46["record_id"]]

def tag(positions, key, text):
    n = 0
    for p in positions:
        r = rec(p)
        if r:
            r.setdefault("extra", {}).setdefault(key, text)   # never overwrite
            n += 1
    return n

n1 = tag([65], "qc_note", "very dark, pattern barely readable per visual review")
n2 = tag([67, 68], "qc_note", "in-situ/installation photo, not a clean object shot")
n3 = tag([8, 9, 10, 19, 35], "qc_note",
         "textile fragment/tapestry-like or heavily faded per visual review — "
         "decide: pile-carpet class or exclude")
n4 = tag([2, 3, 4, 5, 12, 13, 14, 15, 16, 17], "scope_note",
         "Navajo/Southwestern US tradition per visual review + style-title evidence "
         "(Chief Blanket/Eyedazzler/Moki/Hubbell vocabulary) — outside Afghan-regional "
         "priority; exclusion pending user review")
print(f"\ntagged: dark={n1}, in-situ={n2}, fragments={n3}, navajo={n4}")
json.dump(d, open(STATE, "w"), indent=1, ensure_ascii=False)
print(f"records now: {len(d['records'])}, rejected: {len(d['rejected'])}")
