# Phase A+B Report — Deterministic Preprocessing & Frozen Real-World Benchmark

Scope: **Phase A + Phase B ONLY** (owner-approved). No synthetic upgrades, no
CNN/M5, no new collection, no M6, no v1 changes. No datasets were modified.
No model was trained or tuned — the M4 RF is byte-identical to its M4 state.

---

## Compliance with the 8 conditions

| # | Condition | Status |
|---|---|---|
| 1 | Existing datasets / M3 / synthetic / M4 results / v1 unchanged | ✅ verified by diff vs repo at end of run |
| 2 | New preprocessing separate + fully deterministic | ✅ new `ml/experiments/preproc/` package; no seeds, no k-means |
| 3 | Tested on existing 66 museum images before training data | ✅ acceptance suite ran on all 66 first |
| 4 | Only 19 high-confidence objects labeled; 47 exploratory-only | ✅ enforced in code + benchmark.json |
| 5 | All crops of one carpet in a single split | ✅ enforced; asserted in build |
| 6 | Frozen independent test set, never used for tuning | ✅ 5 objects, frozen + sha-recorded; untouched by training |
| 7 | Crop counts vs object counts distinguished | ✅ everywhere below |
| 8 | Before/after results, limitations, acceptance outcomes | ✅ this report |

---

## Phase A — the new pipeline (what changed)

Old: `ffmpeg 64×64 → per-image k-means(8)` — non-deterministic (same photo,
two seeds → grids only 24% identical), always exactly 8 colors, 0.433 noise
transition rate, statistically nearest to "modern".

New (deterministic, numpy + ffmpeg only):
`decode(min-side 128) → square center-crop → gray-world white balance →
3×3 median filter → nearest color in Lab space to a FIXED 8-color Afghan
dye palette (madder, indigo, walnut, ivory, ochre, teal, aubergine, charcoal)
→ 2×2 block majority → 64×64 grid`. Contract: identical input bytes →
identical output bytes, verified within-process (66/66) and across a second
process (6/6). For Phase B crops: decode at min-side 256, then overlapping
64×64 crops, stride 32, same fixed palette per pixel (no k-means at all).

### Acceptance outcomes (pre-registered criteria, run on all 66 images)

| test | criterion | old pipeline | new pipeline | verdict |
|---|---|---|---|---|
| A1 determinism | identical grids across runs/processes | 0.24 agreement | **1.00 (66/66 within, 6/6 cross-process)** | **PASS** |
| A2 palette usage | mean distinct colors 5–7, low share at 8 | always 8.00 | **6.00 mean, 6.1% at 8** | **PASS** |
| A3 texture floor | transition rate < 0.25 | 0.433 | **0.296** | **FAIL (improved 32%, misses bar)** |
| A4 nearest synthetic class | not uniquely "modern" | modern 0.155 (next 0.97) | **herati 0.533 (modern 1.054)** | **PASS** |

A3 is an honest miss: residual pixel noise/wear keeps real grids busier than
synthetic ones. Documented as the top open item for a future approved phase
(candidate fix noted in the proposal, NOT executed here).

### Before/after effect (existing M4 model, all 66 images, diagnostic only)

- Top-3 predictions: 1 unique combo → **12 unique combos** (constant
  "modern/herati/kilim" attractor broken)
- Mean top-1 confidence: 0.723 → **0.495** (inflated false certainty gone)

---

## Phase B — frozen real-crop benchmark

Built from the 66 museum photos ONLY (no downloads). Counts stated as
**crops AND objects** per condition 7:

| set | objects | crops | role |
|---|---|---|---|
| total | 66 | 4,620 | — |
| labeled (provenance=high) | 19 | 1,484 | scoring / future training |
| exploratory (unknown) | 47 | 3,136 | analysis only — **never scored, never trained on** |
| **frozen test** | **5** | **427** | evaluation only, from today |
| pool (unused) | 14 | 1,057 | reserved for a separately approved training phase |

Split rule: every crop of an object stays in exactly one split; test objects
chosen deterministically (sorted by region+record_id, every 4th → test).
Test composition: persia ×2, herat ×1, baluch ×1, turkmen-tekke ×1.
Fingerprint: pipeline sha256 recorded in `benchmark.json`; crop sha256 in
`crops.csv`; crop binaries regenerate byte-identically from the read-only
museum JPEGs (`python3 build_phase_b.py`) — nothing dataset-owned was copied.

### BEFORE results — existing M4 model on the frozen test (no tuning)

Crop level (427 crops): plausibility@3 = **243/427 = 0.569**; mean top-1
confidence **0.363**.

Object level (5 objects — the honest unit):

| object | region | crops | majority top-1 | expected | top-3 plausible |
|---|---|---|---|---|---|
| cleveland:1926.533 | persia | 77 | modern | boteh/herati/lachak | ✅ |
| cleveland:1961.385 | baluch | 77 | modern | boteh/geometric | ✅ |
| cleveland:1962.263 | herat | 126 | modern | herati | ✅ |
| cleveland:1988.243 | persia | 77 | bam | boteh/herati/lachak | ❌ |
| met:447504 | turkmen-tekke | 70 | geometric | gul | ❌ |

Object-level plausibility: majority-top1 **0/5**, aggregated top-3 **3/5**.
Against the pre-registered transfer targets (≥0.60 meaningful / 0.40–0.60
promising / <0.40 domain-dominated): crop-level 0.569 sits in "promising"
territory but object-level top-1 is **0/5 — transfer is still
domain-dominated**. The Herat object is the one clear positive signal
(top-3 contains "herati", the culturally expected family).

Honest reading: the fixed pipeline made measurement *trustworthy* and broke
the degenerate all-"modern" attractor, but the M4 model (trained on clean
synthetic grids) still cannot classify real knots. This is now a *measured,
frozen* baseline instead of an anecdote — exactly what the frozen benchmark
was built to provide.

---

## Limitations (all stated, none hidden)

1. A3 texture-floor criterion failed (0.296 > 0.25) — residual noise gap remains.
2. Frozen test = 5 objects / 427 crops; region coverage is thin (1 Herat,
   1 Baluch, 1 Tekke). Object-level numbers are indicative, not definitive.
3. Labels inherit catalog ethnonyms (object level), not knot-level ground
   truth; plausibility@3 is a weak, declared-table metric.
4. Pool crops (1,057 / 14 objects) exist but were NEVER used — no training,
   no parameter selection, no threshold tuning happened in A+B.
5. "before" numbers on the old pipeline are diagnostic context; the old
   pipeline's non-determinism means its numbers carry that uncertainty.
6. Visual QA of the crop sheet (independent review of
   `frozen_test_crop_sheet.png`): 10–12/12 crops show genuine carpet
   structure (background/field boundaries, border bands, periodic motif
   lattices, a medallion) — no pure-noise cells. Two flags recorded for a
   future phase: (a) red appears only as isolated specks — possible
   red→brown palette merging to verify; (b) pervasive teal-green mottling
   on brown fields may be a quantization artifact (mixed brown/blue pixels
   snapping to teal) or real faded green dye — verify against originals.
   Two low-information crops (one near-uniform dark, one mostly photo
   background) are expected artifacts of stride-cropping whole photos.

## Files

`ml/experiments/preproc/`: `palette.py`, `pipeline.py`, `acceptance_test.py`,
`out/acceptance_results.json`, `out/preview_*.png`, `build_phase_b.py`,
`out/phase_b/benchmark.json`, `out/phase_b/objects.json`, `out/phase_b/crops.csv`,
`out/phase_b/features_all.npy`, `out/phase_b/features_index.csv`,
`evaluate_phase_b.py`, `out/phase_b_eval.json`, `make_crop_sheet.py`,
`out/phase_b/frozen_test_crop_sheet.png`, `README.md`, this report.

## Explicitly NOT done (awaiting separate approval)

Phase C synthetic realism (G1–G5), any training on pool crops, CNN (M5),
new data collection (R2–R5), M6 deployment, v1 modifications.
