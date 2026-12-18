#!/usr/bin/env python3
"""Read-only estimate of bulk-collection candidates per source and region.
No downloads. Uses the same region rules as the collector so the estimate
reflects the controlled vocabulary. Candidates = raw API hits matching
carpet/rug in title/type BEFORE license/scope/image checks (upper bound)."""
import os, sys, json, re, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import classify_region, scope_check
import met, cleveland

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "estimate.json")

def norm(text):
    return (text or "").lower()

def looks_like_carpet(title, type_text):
    t = norm(title) + " " + norm(type_text)
    return any(w in t for w in ("carpet", " rug", "rug,", "rug "))

# ---- Met: walk targeted queries first, then generic, collecting unique ids
met_ids, met_region_counts = {}, {}
MET_QUERIES = ["herat carpet", "baluch", "turkmen carpet", "tekke", "salor",
               "yomut", "saryk", "ersari", "afghan carpet", "carpet"]
for q in MET_QUERIES:
    offset = 0
    fetched = 0
    while fetched < 300:          # up to 3 pages of 100 per query
        from base import fetch
        import urllib.parse
        d = fetch("https://collectionapi.metmuseum.org/public/collection/v1.1/search?q="
                  + urllib.parse.quote(q) + f"&limit=100&offset={offset}")
        ids = d.get("objectIDs") or []
        if not ids:
            break
        for oid in ids:
            if oid not in met_ids:
                met_ids[oid] = q
        fetched += len(ids)
        offset += 100
        time.sleep(0.4)
        if len(met_ids) > 1200:   # hard safety cap for the estimate walk
            break
    print(f"met query '{q}': cumulative unique ids = {len(met_ids)}")

# ---- CMA: full carpet list in one call
cma = cleveland.search("carpet", limit=95)
cma_ids = [a.get("id") for a in cma if looks_like_carpet(a.get("title"), a.get("type"))]

# region estimates using ONLY the fields we would use for a claim
est = {"met": {"candidates": 0, "regions": {}}, "cma": {"candidates": 0, "regions": {}}}

def region_estimate(text):
    claim, basis, conf = classify_region(text, "estimate")
    return claim

# sample Met ids to estimate regions without fetching every object
sample = list(met_ids)[::max(1, len(met_ids)//60)][:60]
for oid in sample:
    try:
        o = met.object_record(oid)
    except Exception:
        o = None
    if o:
        est["met"]["regions"][o["region_claim"]] = est["met"]["regions"].get(o["region_claim"], 0) + 1
    time.sleep(0.4)

for a in cma:
    if looks_like_carpet(a.get("title"), a.get("type")):
        ok, _ = scope_check(a.get("title") or "", a.get("type") or "")
        if not ok:
            continue
        claim = region_estimate(" ".join(a.get("culture") or []) + " " + (a.get("title") or ""))
        est["cma"]["regions"][claim] = est["cma"]["regions"].get(claim, 0) + 1

est["met"]["candidates"] = len(met_ids)
est["met"]["sampled"] = len(sample)
est["cma"]["candidates"] = len(cma_ids)
json.dump(est, open(OUT, "w"), indent=1)
print(json.dumps(est, indent=1))
