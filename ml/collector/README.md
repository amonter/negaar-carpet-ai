# Multi-Source Collector (v2.0, M3.5)

Modular collector for real carpet images + structured metadata.
Separate from the M3 one-off script (`../tools/collect_commons.py`) and from
everything in `dataset-synthetic/` (synthetic data is NEVER mixed in here).

## Source investigation results (read-only probes, 2026-12-18)

| Source | API | Open access | Status |
|---|---|---|---|
| Cleveland Museum of Art | `openaccess-api.clevelandart.org` (no key) | CC0 program | **active** |
| Metropolitan Museum | `collectionapi.metmuseum.org` **v1.1 search** (v1 retired 2026-10-01) | CC0 via `isPublicDomain` | **active** |
| Wikimedia Commons | `commons.wikimedia.org/w/api.php` | per-file CC/PD | **active** |
| Textile Museum of Canada | no public API (`wp-json` → HTTP 500); HTML search only | license status unclear per object | **deferred** — needs manual license review before any use |
| State Museum of Oriental Art | no API found; site is a website only | no reuse-permission evidence | **excluded** — no automation without clear permission |

Met quirk: only `v1.1/search` exists for search; object details remain at
`v1/objects/{id}`. `baluch carpet` / `afghan carpet` returned 0 hits (their
catalog vocabulary differs); `turkmen carpet` + `carpet` carry the results.

## Architecture

- `base.py` — record schema (18 fields incl. `region_claim`, `region_basis`,
  `provenance_confidence`, verbatim source fields), ethnonym matcher with
  transliteration variants (Yamut/Yomut, Turcoman…), license whitelist
  (CC0 / PD / CC-BY / CC-BY-SA — NC/ND refused), scene/non-carpet title filter,
  polite fetch (UA string, backoff).
- `met.py`, `cleveland.py`, `commons.py` — one module per source, each returns
  records conforming to the schema or `None` (rejected with reason logged).
- `poc_run.py` — orchestration: per-source quotas, dedupe (normalized title +
  image URL + cross-check against the M3 manifest), record writing.

## Policy decisions encoded in code

1. **Region claims only from explicit ethnonyms in source text** — otherwise
   `unknown` with `provenance_confidence: none`. Never guessed.
2. **License evidence recorded per record** (`license` + `license_basis`).
3. **Museum program CC0** (Met `isPublicDomain`, CMA Open Access) accepted with
   the program named as basis; per-file licenses for Commons.
4. **Scope filter** refuses bazaar scenes, interiors, flags/emblems, portraits,
   drawings, trappings (asmalyk/chuval/torba…), TIFF/other formats, and
   licenses outside the whitelist.
5. **Cross-dataset dedupe** against `dataset-real/manifest-real.json` so the
   M3 collection is never duplicated.
6. `record_id` = `source:object_id` (deterministic, stable).

## PoC (10-record cap) — 2026-12-18

Result: **8 records** (Cleveland 4, Met 4, Commons 0 new eligible).

- All 8 image URLs verified HTTP 200 image/jpeg (87–976 KB).
- Regions: herat ×2 (two Cleveland fragments), turkmen-tekke ×1,
  turkmen-salor ×1, turkmen-yomut ×1, turkmen ×1, persia ×1, unknown ×1
  (all with basis + confidence recorded; unknown means the source itself
  states nothing — never guessed).
- Honest finds: a Commons "Turkmen flag carpet" was the national **flag
  graphic** (excluded); a Saryk main-carpet TIFF on Commons is CC0 but is a
  duplicate of a Cleveland object (and TIFF is out of format scope); FAL-licensed
  files were refused by the whitelist.
- Commons contributed 0: the remaining un-collected files in the target
  categories are TIFF/FAL/flag/bazaar — the whitelist did its job. Cleveland +
  Met are the productive sources for bulk collection.

## Next (pending approval)

Bulk collection from Cleveland + Met (+ Commons for genuinely new files),
staying under polite rate limits, then pixel-level QC (blur/darkness checks)
at download time — the same gate used in M3 curation.
