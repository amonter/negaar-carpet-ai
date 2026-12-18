"""Cleveland Museum of Art — open access API.
Program terms: open-access objects are CC0. License field may be null in API;
recorded with explicit program basis."""
import urllib.parse
try:
    from . import base
except ImportError:
    import base

API = "https://openaccess-api.clevelandart.org/api/artworks/"


def search(query, limit=10):
    d = base.fetch(f"{API}?q={urllib.parse.quote(query)}&has_image=1&limit={limit}")
    return d.get("data") or []


def object_record(a):
    typ = (a.get("type") or "").lower()
    title = (a.get("title") or "").lower()
    oid = str(a.get("accession_number") or a.get("id") or "")
    if not any(w in typ + " " + title for w in ("carpet", " rug")):
        return base.reject(oid, "not a carpet/rug per title/type", "cleveland",
                           a.get("title") or "")
    ok_scope, why = base.scope_check(a.get("title") or "", typ)
    if not ok_scope:
        return base.reject(oid, why, "cleveland", a.get("title") or "")
    img = ((a.get("images") or {}).get("web") or {}).get("url")
    if not img:
        return base.reject(oid, "no image URL in record", "cleveland",
                           a.get("title") or "")
    culture = "; ".join(a.get("culture") or [])
    lic_field = a.get("share_license_status") or a.get("license") or ""
    ok, lic = base.license_check(lic_field if lic_field else "cc0", "program: CMA Open Access")
    if not ok:
        return base.reject(oid, f"license check failed ({lic_field or 'no license field'})",
                           "cleveland", a.get("title") or "")
    claim, basis, conf = base.classify_region(
        culture + " " + title + " " + (a.get("technique") or ""), "culture/title/technique fields")
    return base.make_record(
        "cleveland",
        object_id=oid,
        title=a.get("title") or "",
        source_url=a.get("url") or f"https://www.clevelandart.org/art/{a.get('accession_number','')}",
        image_url=img,
        institution="The Cleveland Museum of Art",
        license=lic,
        license_basis="field share_license_status/license; fallback program: CMA Open Access (CC0)",
        author="; ".join(
            (c.get("description", "") if isinstance(c, dict) else str(c))
            for c in (a.get("creators") if isinstance(a.get("creators"), list) else [])
        ) or "(not provided by source)",
        date_created=a.get("creation_date") or "",
        materials=(a.get("technique") or "") + "; " + (a.get("materials") or ""),
        culture_verbatim=culture, region_claim=claim, region_basis=basis,
        provenance_confidence=conf,
        categories_verbatim=[a.get("type") or "", a.get("collection") or ""],
        extra={"department": a.get("department"), "description": (a.get("description") or "")[:200]},
    )
