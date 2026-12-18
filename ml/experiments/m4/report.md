# M4 Baseline Results — Random Forest on hand-rolled knot-grid features

Scope: synthetic training/evaluation only + exploratory real-world evaluation (no accuracy claims on real data). Pre-registered plan: `../M4_PLAN.md`. Datasets were opened read-only; v1 untouched.

## 1. Training data & split integrity

- 816 QC-passed tiles, 9 classes (floral excluded), 224 source carpets
- Split: grouped by source carpet, ~80/10/10, stratified per class
- Leakage check: no shared carpet across train/val/test (asserted in code)
- Tiles per split (seed 0): train 680, val 69, test 67

## 2. All five seeds — every run

| seed | model | val macro-F1 | test macro-F1 | test acc |
|---|---|---|---|---|
| 0 | dummy | 0.0231 | 0.0237 | 0.1194 |
| 0 | logreg | 0.9721 | 1.0 | 1.0 |
| 0 | rf | 0.9861 | 1.0 | 1.0 |
| 0 | **SELECTED->rf** | 0.9861 | 1.0 | 1.0 |
| 1 | dummy | 0.024 | 0.0237 | 0.1194 |
| 1 | logreg | 0.9685 | 0.9825 | 0.9851 |
| 1 | rf | 1.0 | 0.9861 | 0.9851 |
| 1 | **SELECTED->rf** | 1.0 | 0.9861 | 0.9851 |
| 2 | dummy | 0.0231 | 0.0234 | 0.1176 |
| 2 | logreg | 0.958 | 1.0 | 1.0 |
| 2 | rf | 0.984 | 1.0 | 1.0 |
| 2 | **SELECTED->rf** | 0.984 | 1.0 | 1.0 |
| 3 | dummy | 0.0231 | 0.0237 | 0.1194 |
| 3 | logreg | 1.0 | 1.0 | 1.0 |
| 3 | rf | 1.0 | 1.0 | 1.0 |
| 3 | **SELECTED->logreg** | 1.0 | 1.0 | 1.0 |
| 4 | dummy | 0.0228 | 0.0231 | 0.1159 |
| 4 | logreg | 1.0 | 0.9712 | 0.971 |
| 4 | rf | 1.0 | 0.9861 | 0.9855 |
| 4 | **SELECTED->logreg** | 1.0 | 0.9712 | 0.971 |

## 3. Mean ± std over 5 seeds (test split)

| model | val macro-F1 | test macro-F1 |
|---|---|---|
| dummy | 0.023 ± 0.000 | **0.024 ± 0.000** |
| logreg | 0.980 ± 0.017 | **0.991 ± 0.012** |
| rf | 0.994 ± 0.007 | **0.994 ± 0.007** |

## 4. Per-class metrics — Random Forest (mean over 5 seeds, test split)

| class | precision | recall | F1 | support/seed |
|---|---|---|---|---|
| bam | 1.000 | 1.000 | 1.000 | 5 |
| boteh | 1.000 | 1.000 | 1.000 | 6 |
| filpai | 0.978 | 1.000 | 0.988 | 8 |
| geometric | 1.000 | 1.000 | 1.000 | 8 |
| gul | 1.000 | 0.975 | 0.987 | 8 |
| herati | 0.978 | 1.000 | 0.988 | 8 |
| kilim | 1.000 | 1.000 | 1.000 | 8 |
| lachak | 1.000 | 1.000 | 1.000 | 8 |
| modern | 1.000 | 0.975 | 0.987 | 8 |

## 5. Confusion matrix — Random Forest, seed 0 test split

Rows = true class, columns = predicted. Values are tile counts.

| true \ pred | bam | boteh | filpai | geometric | gul | herati | kilim | lachak | modern |
|---|---|---|---|---|---|---|---|---|---|
| **bam** | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **boteh** | 0 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **filpai** | 0 | 0 | 8 | 0 | 0 | 0 | 0 | 0 | 0 |
| **geometric** | 0 | 0 | 0 | 8 | 0 | 0 | 0 | 0 | 0 |
| **gul** | 0 | 0 | 0 | 0 | 8 | 0 | 0 | 0 | 0 |
| **herati** | 0 | 0 | 0 | 0 | 0 | 8 | 0 | 0 | 0 |
| **kilim** | 0 | 0 | 0 | 0 | 0 | 0 | 8 | 0 | 0 |
| **lachak** | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 8 | 0 |
| **modern** | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 8 |

Image version: `out/confusion_rf_seed0.png` (blue diagonal = correct, red off-diagonal = confusion).


## 6. Top features (Random Forest importance)

| rank | feature | importance |
|---|---|---|
| 1 | hist_2 | 0.061 |
| 2 | hist_0 | 0.06 |
| 3 | sym_h | 0.0462 |
| 4 | glcm_h_contrast | 0.0461 |
| 5 | hist_4 | 0.0433 |
| 6 | glcm_h_homogeneity | 0.0407 |
| 7 | hist_3 | 0.0399 |
| 8 | hist_1 | 0.038 |
| 9 | glcm_antidiag_contrast | 0.0369 |
| 10 | n_colors | 0.0345 |

---

# 7. REAL-WORLD EVALUATION — EXPLORATORY ONLY

**No accuracy is claimed on real data.** The 47 unknown-origin records have no labels by policy; the 19 high-confidence records are evaluated only as *plausibility@3* against the pre-declared region→family table. Real photos pass through a domain shift (photo → 64×64 → k-means 8-color grid) that synthetic tiles never experienced.

### 7.1 Open-set confidence profile (max predicted probability)

| distribution | p10 | p25 | p50 | p75 | p90 | mean |
|---|---|---|---|---|---|---|
| synthetic val tiles | 0.938 | 0.963 | 0.993 | 1.0 | 1.0 | 0.974 |
| all 66 real images | 0.7 | 0.713 | 0.725 | 0.738 | 0.745 | 0.723 |

Coverage trade-off (fraction of real images above threshold vs synthetic val tiles above the same threshold):

| threshold | real coverage | synthetic surviving |
|---|---|---|
| 0.3 | 1.0 | 1.0 |
| 0.4 | 1.0 | 1.0 |
| 0.5 | 1.0 | 1.0 |
| 0.6 | 1.0 | 1.0 |
| 0.7 | 0.909 | 1.0 |

### 7.2 Plausibility@3 — the 19 high-confidence records

- Result: **10/19 = 0.526**

| record | region claim | expected family | model top-3 | plausible |
|---|---|---|---|---|
| cleveland:1926.533 | persia | herati, boteh, lachak | modern, herati, kilim | ✓ |
| cleveland:1962.263 | herat | herati | modern, herati, kilim | ✓ |
| cleveland:1989.473 | caucasus-kazak | geometric | modern, herati, kilim | ✗ |
| cleveland:2010.190 | turkmen | gul | modern, herati, kilim | ✗ |
| cleveland:1988.243 | persia | herati, boteh, lachak | modern, herati, kilim | ✓ |
| cleveland:1922.349 | persia | herati, boteh, lachak | modern, herati, kilim | ✓ |
| cleveland:1961.385 | baluch | geometric, boteh | modern, herati, kilim | ✗ |
| cleveland:1961.390 | persia | herati, boteh, lachak | modern, herati, kilim | ✓ |
| cleveland:1961.392 | persia | herati, boteh, lachak | modern, herati, kilim | ✓ |
| cleveland:1953.128 | persia | herati, boteh, lachak | modern, herati, kilim | ✓ |
| cleveland:1927.374 | herat | herati | modern, herati, kilim | ✓ |
| cleveland:1916.1259 | persia | herati, boteh, lachak | modern, herati, kilim | ✓ |
| cleveland:1945.166 | caucasus | geometric | modern, herati, kilim | ✗ |
| cleveland:2010.191 | turkmen | gul | modern, herati, kilim | ✗ |
| met:445994 | herat | herati | modern, herati, kilim | ✓ |
| met:447503 | turkmen-yomut | gul | modern, herati, kilim | ✗ |
| met:447504 | turkmen-tekke | gul | modern, herati, kilim | ✗ |
| met:452598 | turkmen-salor | gul | modern, herati, kilim | ✗ |
| met:452596 | turkmen-yomut | gul | modern, herati, kilim | ✗ |

### 7.3 Sensitivity — excluding the 5 fragment + 23 low-res flagged

- Result: **7/13 = 0.538** (vs 0.526 with all 19) — flagged images do not drive the conclusion.

### 7.4 Per-record predictions

- Full top-3 with probabilities: `out/real_top3.csv` (all 66 records)
- 2D feature-space projection (PCA, synthetic vs real): `out/pca_scatter.csv`

## 8. Pre-registered decision (M4_PLAN §8)

- Synthetic test macro-F1: **0.994 ± 0.007**
- Real plausibility@3: **0.526**

> **DOMAIN SHIFT DOMINATES — a CNN on the same synthetic data would NOT fix the real-world gap. Recommended next: improve synthetic realism or collect real training data (owner decision).**

## 9. Artifacts

out/runs.csv · out/summary.json · out/rf_per_class.csv · out/confusion_rf_seed0.png · out/rf_baseline.joblib · out/feature_spec.json · out/real_top3.csv · out/confidence_profile.json · out/plausibility.json · out/plausibility_sensitivity.json · out/pca_scatter.csv · out/split_sizes_seed0.json · out/rf_top_features.csv
