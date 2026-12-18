"""Wikimedia Commons collector — category-based, license-verified per file.
Reuses the proven M3 approach with the shared record schema."""
import time, re, urllib.parse
try:
    from . import base
except ImportError:
    import base

CATEGORIES = [
    ("Category:Turkmen carpet", "turkmen"),
    ("Category:Yomut rugs and carpets", "turkmen-yomut"),
    ("Category:Salor Main Carpet", "turkmen-salor"),
    ("Category:Baloch carpets", "baluch"),
]
LICENSE_OK = base.LICENSE_OK
LICENSE_BAD = base.LICENSE_BAD


def search(_query, limit=10, skip=0):
    """Category walk, returns (title -> region_hint) for up to limit files total."""
    out = []
    for cat, hint in CATEGORIES:
        if len(out) >= limit:
            break
        d = base.fetch("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(
            {"action": "query", "format": "json", "list": "categorymembers",
             "cmtitle": cat, "cmtype": "file", "cmlimit": "50"}))
        files = [m["title"] for m in (d.get("query", {}).get("categorymembers") or [])]
        for t in files[skip:skip + limit]:
            out.append((t, hint))
        time.sleep(1.2)
    return out[:limit]


def file_record(title, region_hint=""):
    import re, urllib.parse
    d = base.fetch("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "query", "format": "json", "titles": title,
         "prop": "imageinfo|categories", "cllimit": "max",
         "iiprop": "url|mime|size|extmetadata", "iiurlwidth": "800"}))
    pages = d.get("query", {}).get("pages", {})
    for pid, page in pages.items():
        if "imageinfo" not in page:
            return None
        ii = page["imageinfo"][0]
        em = ii.get("extmetadata", {})
        def f(k): return (em.get(k, {}) or {}).get("value", "") or ""
        lic = f("LicenseShortName")
        ok, lic_clean = base.license_check(lic, "file: Commons LicenseShortName extmetadata")
        if not ok or ii.get("mime") not in ("image/jpeg", "image/png"):
            return None
        ok_scope, why = base.scope_check(title)
        if not ok_scope:
            return None
        cats = [c["title"] for c in page.get("categories", [])]
        cat_text = " ".join(cats) + " " + title
        claim, basis, conf = base.classify_region(cat_text, "Commons categories/title (verbatim)")
        return base.make_record(
            "commons", object_id=title, title=title.replace("File:", ""),
            source_url=ii.get("descriptionurl") or "",
            image_url=ii.get("thumburl") or ii.get("url"),
            institution="Wikimedia Commons", license=lic_clean,
            license_basis="file: Commons LicenseShortName extmetadata",
            author=re.sub(r"<[^>]+>", "", f("Artist"))[:120],
            date_created=f("DateTimeOriginal")[:40],
            materials=f("ImageDescription")[:150],
            culture_verbatim="; ".join(c for c in cats if "categor" in c.lower())[:200],
            region_claim=claim, region_basis=basis, provenance_confidence=conf,
            categories_verbatim=cats,
            extra={"mime": ii.get("mime"), "w": ii.get("thumbwidth"), "h": ii.get("thumbheight")},
        )
    return None
