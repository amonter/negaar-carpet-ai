#!/usr/bin/env python3
"""PoC multi-source collector run (max 10 records, quota per source).
Dedupe: normalized title + image_url, plus cross-check against the M3 real dataset.
Quality gate here: record-level (min image size reported in extra). Full pixel QC
runs only in the approved bulk phase. Writes poc_records.json + prints report."""
import json, os, sys, time, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import met, cleveland, commons

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "poc_records.json")
MAX_RECORDS = 10
QUOTA = {"cleveland": 4, "met": 4, "commons": 2}
QUERIES = {
    # Afghan-regional traditions first, generic last (per prioritization policy)
    "cleveland": ["turkmen carpet", "baluch carpet", "herat carpet", "carpet"],
    "met": ["turkmen carpet", "baluch carpet", "herat carpet", "carpet"],
}

def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())[:40]

records, counts = [], {k: 0 for k in QUOTA}
report = []
seen_title, seen_img = set(), set()

M3_MANIFEST = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                            "..", "dataset-real", "manifest-real.json"))
m3_titles = set()
if os.path.exists(M3_MANIFEST):
    for r in json.load(open(M3_MANIFEST)).get("images", []):
        t = str(r.get("title") or r.get("object_id") or "").replace("File:", "")
        if t:
            m3_titles.add(norm_title(t))
    report.append(f"M3 manifest loaded: {len(m3_titles)} known titles for cross-dataset dedupe")

def add(rec, src):
    if not rec:
        return False
    if counts[src] >= QUOTA[src] or len(records) >= MAX_RECORDS:
        return False
    nt, iu = norm_title(rec["title"]), (rec["image_url"] or "").split("?")[0]
    if nt in seen_title or iu in seen_img:
        report.append(f"DUPLICATE skipped: [{src}] {rec['title'][:50]}")
        return False
    if nt in m3_titles:
        report.append(f"DUPLICATE (in M3 dataset) skipped: [{src}] {rec['title'][:50]}")
        return False
    seen_title.add(nt); seen_img.add(iu)
    records.append(rec); counts[src] += 1
    report.append(f"OK {src}: {rec['title'][:55]} | region={rec['region_claim']} ({rec['provenance_confidence']})")
    return True

# 1) Cleveland
for q in QUERIES["cleveland"]:
    if counts["cleveland"] >= QUOTA["cleveland"]:
        break
    try:
        for a in cleveland.search(q, limit=15):
            if add(cleveland.object_record(a), "cleveland"):
                pass
            if counts["cleveland"] >= QUOTA["cleveland"]:
                break
            time.sleep(0.3)
    except Exception as e:
        report.append(f"CLEVELAND fail ({q}): {str(e)[:70]}")

# 2) Met v1.1
for q in QUERIES["met"]:
    if counts["met"] >= QUOTA["met"]:
        break
    try:
        ids = met.search(q, limit=10)
    except Exception as e:
        report.append(f"MET search fail ({q}): {str(e)[:70]}")
        continue
    for oid in ids:
        if counts["met"] >= QUOTA["met"] or len(records) >= MAX_RECORDS:
            break
        try:
            add(met.object_record(oid), "met")
        except Exception as e:
            report.append(f"met object {oid} fail: {str(e)[:60]}")
        time.sleep(0.3)

# 3) Commons — pre-filter titles already in M3, then take 2 new ones
try:
    cands = commons.search("carpet", limit=40)
    fresh = [(t, h) for t, h in cands if norm_title(t.replace("File:", "")) not in m3_titles]
    report.append(f"Commons: {len(cands)} candidates, {len(fresh)} not already in M3")
    for title, hint in fresh:
        if counts["commons"] >= QUOTA["commons"] or len(records) >= MAX_RECORDS:
            break
        add(commons.file_record(title, hint), "commons")
        time.sleep(1.2)
except Exception as e:
    report.append(f"COMMONS fail: {str(e)[:70]}")

json.dump({"records": records, "report": report}, open(OUT, "w"), indent=1, ensure_ascii=False)
print("\n".join(report))
print(f"\nTOTAL: {len(records)} / max {MAX_RECORDS} | per source: {counts}")
