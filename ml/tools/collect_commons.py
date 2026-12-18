#!/usr/bin/env python3
"""M3 step 2 — collect licensed carpet images from Wikimedia Commons.
Polite: ~1 request/second, backoff on 429. Strict: only whitelisted licenses.
Every file recorded with source URL, license, author, categories (verbatim).
Region claims ONLY from explicit ethnonyms in category names; else unknown."""
import json, os, time, urllib.request, urllib.parse, csv, re

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "dataset-real")
IMG = os.path.join(OUT, "images")
os.makedirs(IMG, exist_ok=True)
API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "negaar-carpet-dataset/1.0 (educational; challenge cohort)"}

# confirmed categories (probed) + candidates to re-probe politely
CATEGORIES = [
    ("Category:Turkmen carpet", "turkmen"),
    ("Category:Yomut rugs and carpets", "turkmen"),
    ("Category:Salor Main Carpet", "turkmen"),
    ("Category:Baloch carpets", "baluch"),       # confirmed exists (3 files)
    ("Category:Carpets of Afganistan", "afghan"),  # Commons typo-spelling, likely empty -> probe
]
LICENSE_OK = re.compile(r"cc0|cc by(?!-nc)|cc-by(?!-nc)|public domain|pd-|no restrictions", re.I)
LICENSE_BAD = re.compile(r"nc|nd|fair use|non-free", re.I)

def api(params, tries=5):
    params = dict(params, format="json")
    url = API + "?" + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            wait = 12 * (i + 1) if "429" in str(e) else 3 * (i + 1)
            print(f"    backoff {wait}s ({str(e)[:50]})")
            time.sleep(wait)
    return None

def category_files(cat):
    files, cont = {}, None
    while True:
        p = {"action": "query", "list": "categorymembers", "cmtitle": cat,
             "cmtype": "file", "cmlimit": "50"}
        if cont: p["cmcontinue"] = cont
        d = api(p)
        if not d: break
        for m in d.get("query", {}).get("categorymembers", []):
            files[m["title"]] = True
        c = d.get("continue")
        if c and c.get("cmcontinue"):
            cont = c["cmcontinue"]; time.sleep(1.2)
        else:
            break
    return list(files)

def file_metadata(titles):
    """imageinfo + license + categories for up to 40 titles per call."""
    out = []
    for i in range(0, len(titles), 40):
        chunk = titles[i:i + 40]
        d = api({"action": "query", "titles": "|".join(chunk),
                 "prop": "imageinfo|categories", "cllimit": "max",
                 "iiprop": "url|mime|size|extmetadata", "iiurlwidth": "800"})
        if not d: continue
        for pid, page in d["query"]["pages"].items():
            if "imageinfo" not in page: continue
            ii = page["imageinfo"][0]
            em = ii.get("extmetadata", {})
            def f(k): return (em.get(k, {}) or {}).get("value", "") or ""
            lic = f("LicenseShortName")
            out.append({
                "title": page["title"],
                "license": lic,
                "license_url": f("LicenseUrl"),
                "author": re.sub(r"<[^>]+>", "", f("Artist"))[:120],
                "credit": re.sub(r"<[^>]+>", "", f("Credit"))[:120],
                "description": re.sub(r"<[^>]+>", "", f("ImageDescription"))[:200],
                "date": f("DateTimeOriginal")[:40],
                "url": ii.get("thumburl") or ii.get("url"),
                "full_url": ii.get("url"),
                "mime": ii.get("mime"),
                "w": ii.get("thumbwidth") or ii.get("width"),
                "h": ii.get("thumbheight") or ii.get("height"),
                "page_url": ii.get("descriptionurl") or "",
                "categories": [c["title"] for c in page.get("categories", [])],
            })
        time.sleep(1.2)
    return out

def main():
    manifest_path = os.path.join(OUT, "manifest-real.json")
    manifest = json.load(open(manifest_path, encoding="utf-8")) if os.path.exists(manifest_path) else {"images": []}
    have = {r["title"] for r in manifest["images"]}
    collected, skipped_license, skipped_region = 0, 0, 0

    for cat, region_hint in CATEGORIES:
        print(f"\n=== {cat} (claim: {region_hint}) ===")
        files = category_files(cat)
        if not files:
            print("  (empty or missing category — skipped)")
            continue
        print(f"  {len(files)} files")
        metas = file_metadata(files)
        for m in metas:
            if m["title"] in have:
                continue
            if not m["url"] or m["mime"] not in ("image/jpeg", "image/png"):
                skipped_license += 0; continue
            lic = m["license"] or ""
            if LICENSE_BAD.search(lic) or not LICENSE_OK.search(lic):
                skipped_license += 1
                continue
            # region: explicit ethnonym in the CATEGORY NAMES only
            cats_j = " ".join(m["categories"]).lower() + " " + cat.lower()
            if "baluch" in cats_j: claim = "baluch"
            elif "turkmen" in cats_j or "yomut" in cats_j or "salor" in cats_j: claim = "turkmen"
            elif "afghanistan" in cats_j: claim = "afghan"
            else: claim = "unknown"
            image_id = "real-" + re.sub(r"[^a-z0-9]+", "-", m["title"].lower())[:60].strip("-")
            dest = os.path.join(IMG, image_id + (".png" if m["mime"] == "image/png" else ".jpg"))
            try:
                req = urllib.request.Request(m["url"], headers=UA)
                data = None
                for attempt in range(3):
                    try:
                        with urllib.request.urlopen(req, timeout=60) as r:
                            data = r.read()
                        break
                    except Exception as e:
                        if "429" in str(e) and attempt < 2:
                            time.sleep(20)
                            continue
                        raise
                with open(dest, "wb") as fo:
                    fo.write(data)
            except Exception as e:
                print("    download fail:", str(e)[:60]); continue
            manifest["images"].append({
                "image_id": image_id, "title": m["title"], "source_url": m["page_url"],
                "image_url": m["url"], "full_url": m["full_url"],
                "institution": "Wikimedia Commons", "license": lic,
                "license_url": m["license_url"], "author": m["author"], "credit": m["credit"],
                "date_accessed": time.strftime("%Y-%m-%d"),
                "categories_verbatim": m["categories"], "collected_via_category": cat,
                "region_claim": claim,
                "region_basis": f"Commons category names (verbatim): {cat}; file categories recorded",
                "file": os.path.basename(dest), "bytes": os.path.getsize(dest),
                "description": m["description"][:160], "era_claim": "unknown",
            })
            have.add(m["title"]); collected += 1
            time.sleep(1.0)
        time.sleep(1.5)

    json.dump(manifest, open(manifest_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    # sources.csv mirror
    with open(os.path.join(OUT, "sources.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["image_id", "source_url", "institution", "license",
                                          "author", "date_accessed", "region_claim", "era_claim",
                                          "status", "notes"])
        w.writeheader()
        for r in manifest["images"]:
            w.writerow({k: r.get(k, "") for k in w.fieldnames} | {"status": "ingested",
                        "notes": (r.get("description") or "")[:80]})
    print(f"\ncollected {collected} new images | skipped by license: {skipped_license} | total in manifest: {len(manifest['images'])}")
    from collections import Counter
    print("region claims:", dict(Counter(r["region_claim"] for r in manifest["images"])))
    print("licenses:", dict(Counter(r["license"] for r in manifest["images"])))

if __name__ == "__main__":
    main()
