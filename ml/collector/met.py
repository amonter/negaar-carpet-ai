"""Met Museum collector — NEW v1.1 Elastic search endpoint
(old /v1/search retired 2026-10-01). Object details still at /v1/objects/{id}."""
import urllib.parse
try:
    from . import base
except ImportError:
    import base

SEARCH = "https://collectionapi.metmuseum.org/public/collection/v1.1/search"
OBJECT = "https://collectionapi.metmuseum.org/public/collection/v1/objects"


def search(query, limit=10):
    d = base.fetch(f"{SEARCH}?q={urllib.parse.quote(query)}&limit={limit}")
    return (d.get("objectIDs") or [])[:limit]


def object_record(oid):
    o = base.fetch(f"{OBJECT}/{oid}")
    if not o.get("isPublicDomain"):
        return base.reject(oid, "not public domain (isPublicDomain=false)", "met",
                           o.get("title") or "")
    img = o.get("primaryImageSmall") or o.get("primaryImage")
    if not img:
        return base.reject(oid, "no image URL in record", "met", o.get("title") or "")
    name = (o.get("objectName") or "").lower()
    title = (o.get("title") or "").lower()
    if not any(w in name + " " + title for w in ("carpet", " rug", "rug,", "rug ")):
        return base.reject(oid, "not a carpet/rug per title/objectName", "met",
                           o.get("title") or "")
    ok_scope, why = base.scope_check(o.get("title") or "", name)
    if not ok_scope:
        return base.reject(oid, why, "met", o.get("title") or "")
    culture = o.get("culture") or ""
    geo = (o.get("geography") or "") + " " + (o.get("city") or "") + " " + (o.get("region") or "")
    # preserve whatever the source states, verbatim (culture, else region)
    culture_verbatim = ("; ".join(x for x in (culture, o.get("region") or "") if x)
                        or "(none stated by source)")
    claim, basis, conf = base.classify_region(
        culture + " " + title + " " + geo, "culture/geography/title fields")
    ok, lic = base.license_check("cc0", "program: Met Open Access")
    if not ok:
        return base.reject(oid, "license check failed", "met", o.get("title") or "")
    return base.make_record(
        "met", object_id=str(oid), title=o.get("title") or "",
        source_url=o.get("objectURL") or "", image_url=img,
        institution="The Metropolitan Museum of Art",
        license=lic, license_basis="program: Met Open Access — isPublicDomain=true (CC0)",
        author=(o.get("artistDisplayName") or "").strip() or "(not provided by source)",
        date_created=o.get("objectDate") or "",
        materials=o.get("medium") or "",
        culture_verbatim=culture_verbatim, region_claim=claim, region_basis=basis,
        provenance_confidence=conf,
        categories_verbatim=[o.get("department") or "", o.get("classification") or ""],
        extra={"period": o.get("period"), "geography_verbatim": geo.strip()},
    )
