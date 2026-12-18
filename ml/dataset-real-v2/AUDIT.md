# Pre-M4 Audit — 2026-12-18 (read-only audit; only this report + two flag CSVs added)

## 1. Git status
- Branch `main` up to date with `origin/main`; working tree clean (no
  uncommitted, no untracked files).
- All dataset/app changes are committed and pushed (HEAD `9142311`).

## 2. v2 dataset completeness
- `manifest-v2.json`: **66 records**; `images/`: **66 .jpg files**.
- 1:1 mapping verified: no missing files, no orphan files, no duplicates.
- Total 20.0 MB; every record carries source URL, license + basis, region +
  basis + confidence, QC metrics.

## 3. Separately flagged subsets (kept in dataset, listed here)
- `audit_flags_fragments.csv` — 5 records whose titles say fragment /
  embroidered textile (4 Cleveland fragments, 1 Met embroidered carpet).
- `audit_flags_lowres.csv` — **23** records <500px wide, all Met (the Met's
  web-size limit). Earlier "24" included met:206501 (482px), which was later
  rejected as a room interior; 23 is the correct current count.

## 4. Final class distribution (v2, includes unknown-origin)
unknown 47 · persia 7 · herat 3 · turkmen 2 · turkmen-yomut 2 ·
caucasus-kazak 1 · baluch 1 · caucasus 1 · turkmen-tekke 1 · turkmen-salor 1
= 66 total. Provenance confidence: high ×19 (explicit ethnonyms in source
text), none ×47 (museum states nothing — left unknown by policy).

## 5. immutability checks
- v1 app files: byte-identical in working copy and repo, and **unchanged since
  the project's first release commit** (`git diff` empty from root commit).
- M3 `dataset-real/`: unchanged since its commit (`24d4976`); 92 images +
  92 manifest records verified.
- `dataset-synthetic/`: unchanged since its commit (`b6b1b39`); 960 tiles +
  240 reference carpets; 827 QC-keep (column `qc=keep` in `labels_qc.csv`);
  10 styles, floral = 11 (excluded from M4 training by prior decision).
- No ML libraries installed (numpy/sklearn/torch/cv2/onnx all absent).

## Audit self-correction (transparency)
Two initial audit readings were script errors, not data problems: (a) a wrong
directory name for reference carpets; (b) QC verdicts read from the wrong
column/file. Both re-verified directly against the files above.
