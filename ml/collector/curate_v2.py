#!/usr/bin/env python3
"""Post-collection curation for v2 dataset (title-evidence based, all recorded).
1. cleveland:2022.363 'Untitled (reclining nude on carpet...)' — the subject is
   a person in a modern artwork, not a carpet photograph → move to rejected,
   delete image. Evidence: the object's own title.
2. North American Navajo-rug titles (Chief Blanket, Eyedazzler, Hubbell, Moki,
   Germantown...) — genuine rugs but outside the Afghan-regional priority →
   kept, tagged with extra.scope_note for the user's review decision.
No origin is inferred anywhere: tagging keys on explicit words in titles only."""
import json, os, re, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..", "dataset-real-v2")
STATE = os.path.join(BASE, "manifest-v2.json")
IMG = os.path.join(BASE, "images")

NAVAJO_RE = re.compile(r"navajo|chief blanket|eyedazzler|hubbell|moki|moqui|germantown", re.I)

d = json.load(open(STATE))
kept, moved = [], 0
for r in d["records"]:
    if r["record_id"] == "cleveland:2022.363":
        f = r.get("extra", {}).get("file")
        if f and os.path.exists(os.path.join(IMG, f)):
            os.remove(os.path.join(IMG, f))
        d["rejected"].append({"record_id": r["record_id"], "title": r["title"],
                              "reason": "modern artwork photo — subject is a person, "
                                        "not a carpet (evidence: object title)"})
        moved += 1
        continue
    if NAVAJO_RE.search(r["title"] or ""):
        r.setdefault("extra", {})["scope_note"] = (
            "North American (Navajo) tradition per title — outside Afghan-regional "
            "priority; kept pending user review")
    kept.append(r)

d["records"] = kept
json.dump(d, open(STATE, "w"), indent=1, ensure_ascii=False)
print(f"moved to rejected: {moved}; records now: {len(kept)}")
print("scope-tagged (Navajo etc.):",
      sum(1 for r in kept if (r.get('extra') or {}).get('scope_note')))
