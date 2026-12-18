# dataset-real (M3)

Real photographs of Afghan-regional-tradition carpets from **open-access and
properly licensed sources only**. Strictly separate from `dataset-synthetic/`.

## Collection summary

| | |
|---|---|
| Records in `manifest-real.json` | 92 |
| Downloaded image files (`images/`) | 92 (all verified on disk, unique) |
| License-whitelisted | 92 (0 rejected — filter ran before download) |
| **Curated KEEP for M4 test set** | **76** |
| Curated EXCLUDE | 16 (5 bazaar scenes, 3 non-rectangular asmalyk/trappings, 1 trapping detail, 1 people/scene, 7 museum/room interiors found by visual review) |

## Sources

- **Wikimedia Commons** — categories: `Turkmen carpet`, `Yomut rugs and carpets`,
  `Salor Main Carpet`, `Baloch carpets`. Every record stores the exact
  source page URL, thumbnail/full URL, institution, license (name + URL),
  author, credit, access date, and the verbatim category list.

## Licenses (kept set)

CC0 48 · Public domain 9 · CC BY-SA 4.0 8 · CC BY-SA 3.0 4 · CC BY 2.0 2 ·
CC BY 2.5 3 · No restrictions 2 — all redistribution-permitted. None
NonCommercial/NoDerivs.

## Regional attribution policy (no guessing)

`region_claim` is derived **only** from explicit ethnonyms in verbatim Commons
category names or file titles; the basis string records which field was used.
Final distribution (kept): turkmen-salor 27, turkmen-yomut 23, turkmen 19,
turkmen-tekke 2, turkmen-saryk 1, turkmen-ersari 1, baluch 3.

Known limitation, recorded honestly: no Herat-workshop carpets were
available under open licenses on Commons at collection time. Herat remains
represented in the synthetic dataset's region taxonomy; real Herat samples
need a future source (e.g., user-contributed photos with documented
permission).

## Curation process

1. License whitelist before download (non-commercial/no-derivs refused).
2. Contact-sheet visual review (independent passes): flagged bazaar scenes,
   interiors, furniture, framed pictures.
3. Title-based rules recorded the *reason* for every exclusion; borderline
   images (carpet fills ~90% of frame) were kept with a note.
4. Very dark but genuine carpets (6) kept and flagged as a "hard subset".

Every exclusion/keep decision lives in the record (`m4_test_include`,
`curation_note`) and is mirrored in `sources.csv`.

## M4 usage

These 76 images are the **held-out real-world test set** for the classifier
trained on synthetic tiles. They quantify the synthetic→real gap honestly.
They are *not* training data; changing that requires a documented decision.
