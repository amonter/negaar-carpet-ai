#!/usr/bin/env python3
"""M3 step 1 — collect candidate carpet records from The Met Open Access API.
Only objects with isPublicDomain=true AND a downloadable image are kept.
No image download here — just metadata (candidates.json) for review.
Region claims are recorded VERBATIM from the catalog 'culture' field;
mapping to our categories happens only when the ethnonym is explicit."""
import json, os, sys, time, urllib.request, urllib.parse

OUT = os.path.join(os.path.dirname(__file__), "..", "dataset-real")
os.makedirs(OUT, exist_ok=True)
API = "https://collectionapi.metmuseum.org/public/collection/v1"

QUERIES = [
    "turkmen carpet", "baluch carpet", "ersari carpet", "tekke carpet",
    "yomut carpet", "afghan carpet", "herat carpet", "turkoman rug",
]

def get(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "negaar-dataset/1.0"}), timeout=25) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            if i == tries - 1:
                print("  ! failed:", url[:80], str(e)[:80])
                return None
            time.sleep(1.5 * (i + 1))

def search(q):
    d = get(f"{API}/search?q={urllib.parse.quote(q)}&hasImages=true")
    return (d or {}).get("objectIDs") or []

seen, records = set(), []
for q in QUERIES:
    ids = search(q)
    print(f"[{q}] -> {len(ids) if ids else 0} candidates")
    for oid in (ids or [])[:25]:          # gentle: max 25 per query
        if oid in seen:
            continue
        seen.add(oid)
        obj = get(f"{API}/objects/{oid}")
        time.sleep(0.35)                   # rate-limit courtesy
        if not obj:
            continue
        name = (obj.get("objectName") or "").lower()
        title = (obj.get("title") or "").lower()
        if "carpet" not in name and "carpet" not in title and "rug" not in name:
            continue
        if not obj.get("isPublicDomain") or not obj.get("primaryImageSmall"):
            continue
        culture = obj.get("culture") or ""
        records.append({
            "object_id": obj["objectID"],
            "title": obj.get("title") or "",
            "culture_verbatim": culture,
            "object_name": obj.get("objectName") or "",
            "object_date": obj.get("objectDate") or "",
            "accession": obj.get("accessionNumber") or "",
            "credit_line": obj.get("creditLine") or "",
            "source_url": obj.get("objectURL") or "",
            "image_url": obj.get("primaryImageSmall") or "",
            "institution": "The Metropolitan Museum of Art",
            "license": "CC0 (Met Open Access)",
        })

# explicit-region mapping ONLY when the ethnonym is unambiguous in catalog culture
EXPLICIT = ["turkmen", "turkoman", "turcoman", "baluch", "baluch", "ersari",
            "tekke", "yomut", "saryk", "salor", "afghan", "herat"]
for r in records:
    c = r["culture_verbatim"].lower()
    hit = [k for k in EXPLICIT if k in c]
    r["region_claim"] = hit[0] if len(hit) == 1 else ("unknown")
    r["region_basis"] = ("catalog culture field: " + r["culture_verbatim"]) if hit else "catalog culture field silent/ambiguous -> unknown"

with open(os.path.join(OUT, "candidates.json"), "w", encoding="utf-8") as f:
    json.dump(records, f, indent=1, ensure_ascii=False)
print(f"\nsaved {len(records)} public-domain carpet records -> candidates.json")
from collections import Counter
print("region claims:", dict(Counter(r["region_claim"] for r in records)))
for r in records[:6]:
    print(f"  {r['accession']:>12} | {r['culture_verbatim'][:28]:<28} | {r['title'][:44]}")
