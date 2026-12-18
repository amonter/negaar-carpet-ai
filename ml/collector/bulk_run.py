#!/usr/bin/env python3
"""Controlled bulk collection from Cleveland + Met (user-approved scope).

Rules honored (same as PoC):
- license whitelist + program-CC0 basis, recorded per record
- region claims only from explicit ethnonyms in source text; else unknown
- scope filter (scenes/flags/trappings/tiff excluded)
- dedupe: normalized title, image URL, cross-check vs M3 manifest AND vs
  records already in the v2 state file (resumable)
- image QC at download time via qc.py (ffprobe only, no new libraries)

Output (kept separate from M3 and synthetic):
  dataset-real-v2/manifest-v2.json   {records: [...], rejected: [...]}
  dataset-real-v2/images/<source>_<id>.jpg
State file makes the run resumable; rerunning skips already-collected ids.
"""
import json, os, re, sys, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import base, met, cleveland
from base import fetch
import qc

BASE_DIR = os.environ.get("BULK_OUT_DIR") or os.path.normpath(
    os.path.join(HERE, "..", "dataset-real-v2"))
IMG_DIR = os.path.join(BASE_DIR, "images")
STATE = os.path.join(BASE_DIR, "manifest-v2.json")
os.makedirs(IMG_DIR, exist_ok=True)

MET_MAX_ATTEMPTS = 250          # controlled cap on Met object fetches
CMA_MAX_ATTEMPTS = 120          # all carpet/rug candidates CMA exposes
MET_QUERIES = ["herat carpet", "baluch", "turkmen carpet", "tekke", "salor",
               "yomut", "saryk", "ersari", "afghan carpet", "carpet"]
CMA_QUERIES = ["carpet", "rug"]
SMOKE = "--smoke" in sys.argv   # smoke mode: tiny caps for end-to-end testing
if SMOKE:
    MET_MAX_ATTEMPTS = 4
    CMA_MAX_ATTEMPTS = 4
    MET_QUERIES = MET_QUERIES[:3]
    CMA_QUERIES = CMA_QUERIES[:1]

MET_SEARCH = "https://collectionapi.metmuseum.org/public/collection/v1.1/search"


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())[:40]


def title_key(t):
    """Title-based dedupe key. Generic titles like 'Carpet' or 'Rug' are NOT
    unique identifiers (the Met uses 'Carpet' for many different objects), so
    only specific titles (>=12 alnum chars) may dedupe. Within-source repeats
    are already prevented by object-id sets."""
    nt = norm_title(t)
    return nt if len(nt) >= 12 else None


def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    return {"records": [], "rejected": []}


def safe_name(source, oid):
    return re.sub(r"[^A-Za-z0-9._-]", "_", f"{source}_{oid}")[:80]


def looks_like_carpet(title, type_text):
    t = (title or "").lower() + " " + (type_text or "").lower()
    return any(w in t for w in ("carpet", " rug", "rug,", "rug "))


def m3_titles():
    p = os.path.normpath(os.path.join(HERE, "..", "dataset-real", "manifest-real.json"))
    if not os.path.exists(p):
        return set()
    return {norm_title(str(r.get("title") or "").replace("File:", ""))
            for r in json.load(open(p)).get("images", [])}


def download_and_qc(rec):
    """Download image, run ffprobe QC, move into place. Returns (ok, reason)."""
    fname = safe_name(rec["source"], rec["object_id"]) + ".jpg"
    tmp = os.path.join(IMG_DIR, "_tmp_" + fname)
    final = os.path.join(IMG_DIR, fname)
    if os.path.exists(final):                      # resumable: already downloaded
        ok, met_, reason = qc.check(final)
        return ok, (reason or "already present")
    try:
        data = fetch(rec["image_url"], timeout=90, binary=True)
    except Exception as e:
        return False, f"download failed: {str(e)[:60]}"
    with open(tmp, "wb") as f:
        f.write(data)
    ok, metrics, reason = qc.check(tmp)
    if not ok:
        os.remove(tmp)
        return False, f"QC rejected: {reason} {metrics}"
    os.replace(tmp, final)
    rec["extra"]["file"] = fname
    rec["extra"]["qc"] = metrics
    return True, ""


def add_reject(state, rid, title, reason):
    """Append rejection once (idempotent across resumed runs)."""
    if not any(d["record_id"] == rid and d["reason"] == reason
               for d in state["rejected"]):
        state["rejected"].append({"record_id": rid, "title": title, "reason": reason})


def process(rec, state, seen_titles, seen_imgs, m3t, log):
    if rec is None:
        return False
    rid = rec["record_id"]
    if any(r["record_id"] == rid for r in state["records"]):
        return False                                # resumable skip
    nt = title_key(rec["title"])
    iu = (rec["image_url"] or "").split("?")[0]
    if (nt and nt in seen_titles) or iu in seen_imgs:
        log.append(f"DUP internal [{rid}] {rec['title'][:45]}")
        add_reject(state, rid, rec["title"], "duplicate within v2 collection")
        return False
    if nt and nt in m3t:
        log.append(f"DUP m3 [{rid}] {rec['title'][:45]}")
        add_reject(state, rid, rec["title"], "already in M3 dataset (title match)")
        return False
    ok, reason = download_and_qc(rec)
    if not ok:
        log.append(f"QC/DL fail [{rid}] {reason[:70]}")
        add_reject(state, rid, rec["title"], reason)
        return False
    state["records"].append(rec)
    if nt:
        seen_titles.add(nt)
    seen_imgs.add(iu)
    log.append(f"OK [{rid}] {rec['title'][:45]} | {rec['region_claim']}")
    return True


def main():
    state = load_state()
    m3t = m3_titles()
    seen_titles = {k for k in (title_key(r["title"]) for r in state["records"]) if k}
    seen_imgs = {r["image_url"].split("?")[0] for r in state["records"]}
    log = []

    met_cap = MET_MAX_ATTEMPTS
    cma_cap = CMA_MAX_ATTEMPTS

    # ---- Cleveland: merge both queries by object id
    cma_ids, cma_objs = set(), {}
    for q in CMA_QUERIES:
        try:
            for a in cleveland.search(q, limit=100):
                if looks_like_carpet(a.get("title"), a.get("type")):
                    if a.get("id") not in cma_ids:
                        cma_ids.add(a.get("id"))
                        cma_objs[a.get("id")] = a
        except Exception as e:
            log.append(f"CMA search fail ({q}): {str(e)[:60]}")
        time.sleep(0.5)
    cma_attempted = 0
    for oid in list(cma_objs):
        if cma_attempted >= cma_cap:
            break
        cma_attempted += 1
        try:
            process(cleveland.object_record(cma_objs[oid]), state,
                    seen_titles, seen_imgs, m3t, log)
        except Exception as e:
            log.append(f"CMA {oid} error: {str(e)[:60]}")
            state["rejected"].append({"record_id": f"cleveland:{oid}",
                                      "title": cma_objs[oid].get("title", ""),
                                      "reason": f"error: {str(e)[:60]}"})
        time.sleep(0.4)
        if cma_attempted % 10 == 0:
            json.dump(state, open(STATE, "w"), indent=1, ensure_ascii=False)

    # ---- Met: targeted queries first, then generic, unique ids in order
    met_ids = []
    seen = set()
    for q in MET_QUERIES:
        offset, fetched = 0, 0
        while fetched < 300:
            try:
                d = fetch(f"{MET_SEARCH}?q=" + urllib.parse.quote(q)
                          + f"&limit=100&offset={offset}")
            except Exception as e:
                log.append(f"MET search fail ({q}@{offset}): {str(e)[:50]}")
                break
            ids = d.get("objectIDs") or []
            if not ids:
                break
            for oid in ids:
                if oid not in seen:
                    seen.add(oid)
                    met_ids.append(oid)
            fetched += len(ids)
            offset += 100
            time.sleep(0.4)
    met_attempted = 0
    for oid in met_ids:
        if met_attempted >= met_cap:
            log.append(f"MET cap reached ({met_cap})")
            break
        met_attempted += 1
        try:
            process(met.object_record(oid), state, seen_titles, seen_imgs, m3t, log)
        except Exception as e:
            log.append(f"MET {oid} error: {str(e)[:60]}")
            state["rejected"].append({"record_id": f"met:{oid}", "title": "",
                                      "reason": f"error: {str(e)[:60]}"})
        time.sleep(0.4)
        if met_attempted % 10 == 0:
            json.dump(state, open(STATE, "w"), indent=1, ensure_ascii=False)

    json.dump(state, open(STATE, "w"), indent=1, ensure_ascii=False)
    # merge builder-level rejections (license/scope/not-carpet/no-image) into state
    for r in base.REJECT_LOG:
        add_reject(state, f"{r['source']}:{r['object_id']}", r["title"], r["reason"])
    json.dump(state, open(STATE, "w"), indent=1, ensure_ascii=False)
    print("\n".join(log))
    print(f"\nDONE. records={len(state['records'])} "
          f"rejected_total={len(state['rejected'])} "
          f"(cma attempted={cma_attempted}, met attempted={met_attempted})")


if __name__ == "__main__":
    main()
