# dataset-real — rules (M3)

This folder will hold **real photographs of carpets** from open-access and
properly licensed sources only. It is kept strictly separate from
`dataset-synthetic/`.

## Rules

1. **License first:** every image must have a recorded license that permits
   redistribution and dataset use. Priority sources:
   - Metropolitan Museum Open Access (CC0) — has Afghan & Turkmen carpets
   - Wikimedia Commons (CC0 / CC-BY / CC-BY-SA only; attribute per license)
   - Other museum open-access programs on request
2. **Per-image record** in `manifest-real.json`:
   `image_id, source_url, institution, license, author, date_accessed,
   region_claim (herat|turkmen|baluchi|other-afghan|unknown), era_claim,
   notes, derived_tiles[]`
3. **Region claims** (Herat, Turkmen, Baluchi…) are editorial attributions
   based on institutional catalog text, cited per image. Where the catalog is
   silent, the region is recorded as `unknown` — never guessed.
4. Photos sent by the user are stored here only with an explicit note of the
   owner's permission.
5. Real tiles may be used as a **test set** immediately, and as **training
   data only after** a documented decision, so metrics never mix the two.

## sources.template.csv

Copy to `sources.csv` and fill one row per downloaded image.
`status` starts as `candidate` and becomes `ingested` only after the license
is verified and the file is added.
