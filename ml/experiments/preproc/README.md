# Phase A+B — Deterministic Preprocessing & Frozen Real-Crop Benchmark

Owner-approved scope: Phase A (preprocessing) + Phase B (benchmark) ONLY.
No datasets modified, no v1 files changed, no training, no new libraries.
Nothing here was used to tune anything: the M4 model is untouched.

## Layout
- `palette.py` — fixed 8-color Afghan dye reference palette (hardcoded hex, Lab space)
- `pipeline.py` — deterministic photo→64×64 grid: ffmpeg decode → gray-world
  white balance → 3×3 median → nearest-palette (Lab) → 2×2 block majority
  (whole-object view) / 64×64 crops with stride 32 (benchmark view).
  No k-means, no random seeds anywhere. Contract: identical input bytes →
  identical grid bytes (verified across processes).
- `acceptance_test.py` + `out/acceptance_results.json` — Phase A acceptance
- `build_phase_b.py` + `out/phase_b/` — benchmark build (read-only w.r.t. datasets)
- `evaluate_phase_b.py` + `out/phase_b_eval.json` — BEFORE snapshot of the
  existing M4 RF on the frozen test (no tuning)
- `make_crop_sheet.py` + `out/phase_b/frozen_test_crop_sheet.png` — visual review sheet
- `AB_REPORT.md` — full before/after report, acceptance outcomes, limitations

## Frozen benchmark (out/phase_b/benchmark.json)
- 66 objects → 4,620 crops (64×64, stride 32, min_side 256)
- 19 high-confidence objects → 1,484 LABELED crops
- 47 unknown-confidence objects → 3,136 EXPLORATORY-ONLY crops (never scored)
- Splits are by OBJECT: frozen test = 5 objects / 427 crops (deterministic
  every-4th after region+id sort); pool = 14 objects / 1,057 crops (UNUSED);
  exploratory = 47 objects / 3,136 crops (analysis only, never a benchmark)
- Crop `.bin` files are NOT committed: they regenerate byte-identically from
  the frozen museum JPEGs via `build_phase_b.py` (pipeline sha256 recorded in
  benchmark.json). `crops.csv` carries every crop's sha256 for verification.
- Region→expected-style table is the SAME pre-registered table used in M4.
