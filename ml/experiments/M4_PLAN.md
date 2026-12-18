# M4 Experiment Plan — Pattern Classifier Baseline (DRAFT, awaiting approval)

Status: **plan only** — nothing is installed, trained, or modified until the
dataset owner approves. All numbers below are read from the audited datasets
(see `dataset-real-v2/AUDIT.md`).

---

## 1. The 9 synthetic classes and exact sample counts

Training source: `dataset-synthetic/labels_qc.csv` (QC verdict `keep` only).
The `floral` class (11 tiles) stays **excluded** per the M2 decision
(sparse generator — documented in `dataset-synthetic/README.md`).

| # | Class | QC-passed tiles |
|---|---|---|
| 1 | lachak | 96 |
| 2 | herati | 96 |
| 3 | geometric | 96 |
| 4 | modern | 96 |
| 5 | filpai | 95 |
| 6 | kilim | 94 |
| 7 | gul | 93 |
| 8 | boteh | 78 |
| 9 | bam | 72 |
| | **Total (9 classes)** | **816** |

Balance ratio max/min = 96/72 = 1.33 — mild; handled with class weights,
not resampling (no synthetic oversampling of a synthetic dataset).

## 2. Feature extraction and baseline model

**Input representation:** the 64×64 knot-grid tiles (8-color-index Uint8
grids) — the same representation v1's engine already produces. We deliberately
do NOT render to pixels first; features computed on the canonical grid are
deterministic and free of rendering variance.

**Feature groups (all numpy, no extra libraries):**

| Group | Features | Why |
|---|---|---|
| Color usage | 8-bin histogram, dominant share, n_colors | palette signature |
| Texture | hand-rolled GLCM (8×8, 4 directions) → contrast, homogeneity, energy, entropy ×4 | knot-level texture |
| Symmetry | mirror-difference (H/V/diag/180°), quadrant-similarity | the engine's core structure signal |
| Periodicity | row/col autocorrelation peaks (FFT), stripe score | separates kilim/modern stripes from medallion layouts |
| Spatial layout | 4×4 zone color histograms | where motifs sit (border vs field vs center) |
| Edge density | color-transition rate (border band vs center) | motif busyness; already used in QC |

Estimated vector: ~60–80 floats per tile. Matrix: 816×~70 ≈ 0.5 MB.

**Models (scikit-learn only):**

1. `DummyClassifier` (most-frequent) — the floor every result must beat.
2. `LogisticRegression` (multinomial, C sweep 0.1–10) — linear reference;
   shows whether classes are linearly separable in feature space.
3. `RandomForestClassifier` (300–500 trees, `class_weight="balanced"`) —
   the actual baseline; robust on tabular features, no scaling needed.

Model selection happens on the validation split only; the test split is
touched exactly once at the end. The final artifact is the selected model
pickle + frozen feature spec (versioned JSON).

## 3. Train/validation split and leakage prevention

**Leakage risk #1 — same carpet, many tiles.** All 816 tiles derive from
**224 distinct source carpets** (12 crops per carpet; some carpets yielded no
kept tiles). Tiles from one carpet share layout, palette, and motif
placement. Split must therefore be **grouped by `source_carpet`** (present in
`labels_qc.csv`), not by tile.

**Split design:**
- Group split at the carpet level: ~80% train / 10% validation / 10% test
  carpets, stratified per class (each class's carpets distributed across all
  three splits).
- Verified programmatically: zero `source_carpet` overlap between splits;
  per-class tile counts printed for each split.
- Validation used for C/depth selection + early reporting; test used once.
- 5 random seeds → report mean ± std of macro-F1 (split uncertainty).
- **Real images are never in any training split** (they are not tiles at all).

## 4. Evaluation metrics

**Synthetic (valid + test):**
- Per-class precision / recall / F1, macro-F1 (primary), accuracy (reference).
- Confusion matrix (rendered to PNG via the existing `png.py`, no matplotlib).
- Mean ± std over 5 group-split seeds.
- Baseline comparisons on the same splits: Dummy vs LogReg vs RF.

**Real (66 museum records, v2 dataset):**
- No accuracy claim is possible for most records (see §5–6). Instead:
  a) **Top-3 prediction audit** — each real image's top-3 predicted classes
     with probabilities, saved as a per-record CSV.
  b) **Open-set confidence profile** — max-probability distribution on real
     vs synthetic validation tiles. If the model is honest, real images
     should score visibly lower; a threshold with reported coverage/
     rejection trade-off is derived from this (this is the "is this even in
     my domain?" detector).
  c) **Plausibility rate** (only for the 19 high-confidence records, §5).

## 5. The 19 high-confidence real records

These carry region claims from source text (herat ×3, persia ×7,
turkmen ×2, turkmen-yomut ×2, turkmen-tekke ×1, turkmen-salor ×1,
baluch ×1, caucasus-kazak ×1, caucasus ×1).

**Preprocessing (real → feature space):** each photo is downscaled to 64×64,
color-quantized to 8 clusters (MiniBatchKMeans on pixels — sklearn, free),
and the *same* feature functions run on the resulting grid. This domain
shift (photo vs knot-grid) is the main thing we are measuring, so it is
stated up front, not hidden.

**Region→style-family mapping used ONLY for plausibility checking**
(explicit assumption, not a truth claim; results reported both with and
without this mapping):

| Region claim | Expected in top-3 |
|---|---|
| turkmen-tekke / -salor / -yomut / turkmen | gul (gul-motif family) |
| herat | herati |
| persia | herati or boteh or lachak |
| baluch | geometric or boteh |
| caucasus / caucasus-kazak | geometric |

- Metric: plausibility@3 = fraction of the 19 where the expectation table
  intersects the model's top-3. Reported as a **soft** indicator, never
  called "accuracy".
- The 5 fragment-flagged and 23 low-res-flagged records stay in this test
  set (they are tagged); a one-switch sensitivity run excluding them shows
  whether they change conclusions.

## 6. The 47 unknown-origin records

By policy they have **no class label** — the museums state nothing and we
infer nothing. They are therefore used only for:

1. Open-set confidence analysis (§4b) — grouped with the 19 for the
   real-vs-synthetic confidence distribution;
2. Qualitative top-3 listing in the appendix CSV (human-review material);
3. Optional feature-space scatter (2D projection via PCA, pure numpy)
   to see where unlabeled real images fall relative to synthetic classes.

They are **excluded from every accuracy/precision/recall number**. No
accuracy claim in the report may include them.

## 7. Resource requirements (2 cores · ~1.9 GB RAM · 13 GB disk)

| Item | Requirement | Reality check |
|---|---|---|
| New installs | numpy + scikit-learn only (~60 MB wheels, `pip install --user`) | approved scope; no torch/opencv |
| Training RAM | feature matrix <1 MB; RF(500) on 816×70 ≈ well under 200 MB peak | fits easily in ~500 MB free |
| Training time | 5 seeds × 3 models ≈ minutes total | no GPU needed |
| Disk for outputs | model pickle + reports < 5 MB | trivial vs 13 GB free |
| Runtime deps at inference | none (offline experiment) | browser delivery is M6, needs skl2onnx/onnx — **separate approval** |

All work in a new `ml/experiments/m4/` directory; datasets are opened
read-only; v1 files untouched (verified again after M4).

## 8. CNN decision framework (decided BEFORE seeing results)

Pre-registered thresholds — written now, before any experiment, so we cannot
rationalize afterward:

| Outcome (synthetic test macro-F1) | Real plausibility@3 | Decision |
|---|---|---|
| ≥ 0.85 | ≥ 0.6 | Features carry the signal; CNN adds little for now — invest in *more real data* instead (M3.6 style collection), revisit CNN only if browser inference needs it |
| ≥ 0.85 | < 0.6 | The gap is **domain shift**, not model capacity — a CNN on the same synthetic data will NOT fix it; better next step: improve synthetic→real realism or collect more real training data (owner decision) |
| 0.70–0.85 | any | Features underfit; first try richer features (cheap). CNN becomes worth exploring as M5 with a *tiny* architecture (3 conv layers on 64×64 grids) |
| < 0.70 | any | Baseline inadequate; CNN likely needed — M5 proposal with explicit resource analysis (1.9 GB RAM may force a numpy-only micro-CNN or a train-elsewhere/free-tier plan; no purchases) |

Additional decision input: per-class confusion on synthetic (which classes
merge?) — if specific pairs (e.g., lachak/herati) merge, a CNN's advantage
would have to show on exactly those pairs to justify itself.

## Deliverables (upon approval)

1. `ml/experiments/m4/features.py` — shared feature extractor (synthetic + real)
2. `ml/experiments/m4/train_baseline.py` — grouped splits, 3 models, 5 seeds
3. `ml/experiments/m4/evaluate_real.py` — real-image pipeline, top-3 audit CSV,
   confidence profiles, plausibility report
4. `ml/experiments/m4/report.md` — results with every number labeled
   (synthetic-holdout vs real-soft), confusion matrix PNG, decision per §8
5. Model artifact + frozen feature spec JSON

**Not included unless separately approved:** torch, CNN training (M5),
ONNX conversion, any browser/v1 integration.
