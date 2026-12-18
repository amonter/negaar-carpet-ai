"""Shared collector infrastructure: record schema, HTTP, license rules.
All source modules produce records conforming to RECORD_SCHEMA. No ML deps."""
import json, time, re, hashlib, urllib.request, urllib.parse, os

UA = {"User-Agent": "negaar-carpet-dataset/2.0 (educational dataset builder)"}
RETRY_ON = ("429", "timeout", "urlopen error", "connection", "reset")

RECORD_SCHEMA = {
    "record_id": "str",          # source-prefixed unique id
    "source": "str",             # met | cleveland | commons | tmc
    "object_id": "str",          # source's own id/accession
    "title": "str",
    "source_url": "str",         # human-readable object page
    "image_url": "str",
    "institution": "str",
    "license": "str",            # verbatim from source if given, else derived + basis
    "license_basis": "str",      # where the license claim comes from
    "author": "str",
    "date_created": "str",       # object dating, verbatim
    "materials": "str",          # medium/technique, verbatim
    "culture_verbatim": "str",   # source's own culture/region field, unedited
    "region_claim": "str",       # our controlled vocabulary or 'unknown'
    "region_basis": "str",       # exactly which field produced the claim
    "provenance_confidence": "str",  # high|medium|low|none
    "categories_verbatim": "list",
    "access_date": "str",
    "extra": "dict",
}

# explicit ethnonyms only — anything else stays 'unknown'
# includes common transliteration variants (Yamut/Yomut, Turcoman, etc.)
ETHNONYMS = [
    (r"herat", "herat"), (r"baluch|baloch|baluchi", "baluch"),
    (r"turkmen|turcoman|turkoman|turkman", "turkmen"),
    (r"tekke|teke", "turkmen-tekke"), (r"yomut|yomud|yamut|yamud|jomud", "turkmen-yomut"),
    (r"salor|salyr", "turkmen-salor"), (r"saryk|saryk|saruq", "turkmen-saryk"),
    (r"ersari|arsari", "turkmen-ersari"), (r"chodor|chowdur", "turkmen-chodor"),
    (r"afghan", "afghan"),
    (r"kazak|qazakh", "caucasus-kazak"), (r"caucasus", "caucasus"),
    (r"persia|iran|safavid", "persia"),
]

# scenes and non-carpet subjects excluded at intake (title-based, from M3 curation)
SCENE_RE = re.compile(
    r"bazaar|bazar|market|shop|store|street|people|woman|man |portrait|interior|"
    r"room|house|building|map|drawing|painting|sketch|embroidery|costume|"
    r"tent band|asmalyk|trapping|saddle|horse cover|flag|emblem|coat of arms|"
    r"chuval|torba|mafrash|bag face", re.I)

LICENSE_OK = re.compile(r"cc0|cc by(?!-nc)|cc-by(?!-nc)|public domain|no restrictions|open access", re.I)
LICENSE_BAD = re.compile(r"nc|nd|fair use|non-free|rights reserved|©", re.I)

REJECT_LOG = []


def reject(object_id, reason, source="", title=""):
    """Record a rejection and return None — drop-in replacement for `return None`."""
    REJECT_LOG.append({"source": source, "object_id": str(object_id),
                       "title": title or "", "reason": reason})
    return None


def fetch(url, timeout=40, tries=3, binary=False):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            return data if binary else json.loads(data.decode("utf-8", "replace"))
        except Exception as e:
            last = e
            wait = 10 * (i + 1) if "429" in str(e) else 2 * (i + 1)
            time.sleep(wait)
    raise RuntimeError(f"fetch failed {url[:80]}: {last}")


def scope_check(title, type_text=""):
    """Out-of-scope subject filter. Returns (ok, reason)."""
    t = (title or "") + " " + (type_text or "")
    m = SCENE_RE.search(t)
    if m:
        return False, f"scene/non-carpet subject matched '{m.group(0).strip()}' in title/type"
    return True, ""


def classify_region(text, basis):
    """Explicit ethnonym in source text -> controlled claim; else unknown."""
    t = (text or "").lower()
    for pat, claim in ETHNONYMS:
        if re.search(pat, t):
            return claim, f"explicit ethnonym in {basis}", "high"
    return "unknown", f"no explicit ethnonym in {basis} — left unknown by policy", "none"


def license_check(license_text, basis):
    lic = license_text or ""
    if LICENSE_BAD.search(lic):
        return False, lic or "(empty)"
    if LICENSE_OK.search(lic):
        return True, lic
    # museum open-access programs: CC0 by program terms even if field is null
    if basis.startswith("program:"):
        return True, f"CC0 ({basis})"
    return False, lic or "(no license evidence)"


def make_record(source, **kw):
    rec = {k: kw.get(k) for k in RECORD_SCHEMA}
    rec["source"] = source
    # deterministic id: source + the source's own object id (unique per source)
    rec["record_id"] = f"{source}:{kw.get('object_id', '')}"
    rec["access_date"] = time.strftime("%Y-%m-%d")
    rec.setdefault("extra", {})
    return rec
