# dataset-real-v2 (M3.5 bulk collection)

Museum-source carpet images collected with the modular multi-source collector
(`../collector/`). **Strictly separate** from `dataset-real/` (M3) and from
`dataset-synthetic/` — never mixed.

## Final numbers (after curation)

| Metric | Value |
|---|---|
| Records kept | **66** (Met ×33, Cleveland ×33) |
| Images on disk | 66 files, ~20 MB (`images/`) |
| Candidates rejected (all logged) | **233** |
| License | CC0 ×66 (Met: isPublicDomain program; CMA: Open Access program) |
| Region claims (source-text evidence only) | herat ×3, turkmen-yomut ×2, turkmen ×2, turkmen-tekke ×1, turkmen-salor ×1, persia ×7, baluch ×1, caucasus-kazak ×1, caucasus ×1, **unknown ×47** |
| Unknown origins | 47/66 (71%) — the museums themselves state nothing; never guessed |

## Files

- `manifest-v2.json` — every record: full provenance (source URL, object ID,
  title, author/date/materials, verbatim culture text, license + basis,
  region + basis + confidence, QC metrics, tags), plus the complete
  rejection log with reasons.
- `sources.csv` — human-readable mirror of the manifest (66 rows).
- `rejected.csv` — all 233 rejections with machine-recorded reasons.
- `summary-v2.json` — machine-readable aggregate.

## Why 233 candidates were rejected (top reasons)

1. **108** — not public domain (`isPublicDomain=false` at the Met)
2. **57** — not a carpet/rug per the museum's own title/objectName
3. **10** — duplicates within the v2 collection
4. **8** — image QC (too small <400px, low color content, undecodable)
5. **3** — transient API fetch failures
6. **3** — verified at cell level by visual review: 1 furnished room interior,
   2 archival in-situ photos (rugs on a wooden floor, people partially visible)
7. rest — license/scope/other, each individually logged

## Quality-control layers applied

1. License whitelist (CC0/PD/CC-BY/CC-BY-SA; NC/ND refused) at metadata stage
2. Scope filter (scenes, flags, trappings, non-carpet subjects) at metadata stage
3. Dedupe: object-id, image URL, specific-title match (generic titles like
   "Carpet" never treated as identifiers), cross-check vs M3 manifest
4. Download-time image QC (ffprobe only): min side 400px, decodable,
   brightness ≥28, saturation ≥12
5. Post-collection visual review (two independent passes + cell-level crop
   verification on the final sheet): 3 records rejected (1 room interior,
   2 in-situ archival shots) with full provenance preserved in the log;
   5 records carry a title-based advisory `qc_note` (fragment/embroidered
   titles — kept, decision reserved for the dataset owner). An earlier
   position-mapping error (one wrong deletion) was caught by re-review and
   repaired: the wrongly deleted record was restored and re-QC'd, and the
   two actually-flagged images were rejected instead.

## Review flags for the dataset owner

- 24 images are narrower than 500px (Met web-size limit) — usable, but listed
  in `manifest-v2.json` QC metrics for an upscale-or-drop decision.
- 5 records carry `qc_note` (title says fragment/embroidered textile) — kept
  but flagged; include or exclude per your decision, nothing is silent.

## Regeneration

Fully reproducible: `cd ../collector && python3 bulk_run.py` (resumable;
state in `manifest-v2.json`), then `python3 report_v2.py`. Image QC is in
`qc.py`; curation passes are `curate_v2.py`, `curate_v2b.py` (dry-run mode
available), `curate_v2c.py` (repair) and `curate_v2d.py`. No ML libraries
involved.
