# M4.5 Research & Improvement Proposal — Closing the Synthetic→Real Gap

Status: **PROPOSAL ONLY** — no datasets modified, no libraries installed, no
models trained, v1 untouched. Every claim below is backed by the read-only
diagnostic in `m4/diag_domain.py` (results in `out/diag_domain.json`).

---

## P0. What the diagnostic proved (the "why" behind every proposal item)

| measurement | synthetic tiles | real quantized photos | implication |
|---|---|---|---|
| distinct colors per 64×64 grid | **4.59** mean | **8.00** (always all 8) | photos spread gradient/noise across every cluster |
| color-transition rate | **0.095** | **0.433** (4.6×) | photo noise looks "busy" to any texture feature |
| k-means determinism | n/a | **grid agreement 0.24** between two seeds of the SAME photo | the real-image representation is currently **non-deterministic** — a measurement bug, not just a domain gap |
| nearest synthetic class by stats | — | **modern (distance 0.155; next-best ≈ 0.97)** | explains M4's collapse: "modern" is the only class with 8 colors + high transitions, so noisy photo grids statistically *look like* "modern" |

Conclusion: two fixable problems, in this order —
(1) the real-photo→grid conversion is noisy and unstable;
(2) synthetic grids are too clean/regular compared to photo-derived grids.
Fixing (1) alone will make evaluation trustworthy; fixing (2) closes the gap.

---

## 1. Making synthetic carpet patterns more visually realistic

All generator-side changes live in the v2 export pipeline (`ml/tools/`,
new files only — v1 engines stay untouched until the owner approves a copy).

| ID | Change | Why it matters |
|---|---|---|
| G1 | **Abrash (dye-lot variation)**: per-row/per-region low-amplitude noise on the *same* color index (rendered as slight value/hue shifts of one yarn color) | the most characteristic real-carpet texture; completely absent today; survives quantization as *stable* clusters |
| G2 | **Controlled irregularity**: small random displacements of motif elements, imperfect mirror symmetry (blend factor 0–10%), border-width variation | real weavings are never mathematically symmetric; moves synthetic symmetry stats toward real |
| G3 | **Palette enrichment**: 5–7 working colors per carpet (not 3–4) with realistic Afghan dye combinations (madder, indigo, walnut, weld…) | real quantized grids use 5–7 colors; synthetic must match that range |
| G4 | **Render-and-requantize domain randomization**: after rendering tiles to PNG, apply the *same* degradations real photos get (downscale, mild blur, JPEG artifacts, white-balance shift), then requantize with the *fixed* pipeline from §2 | directly shrinks the domain gap in feature space; costs CPU only |
| G5 | **Knot-level texture**: 1-cell color flicker along row boundaries (weft-line effect) at low rate | gives GLCM/transition features a realistic floor |

Acceptance test (pre-registered): after G1–G5, re-run the diagnostic —
synthetic distinct-colors should be 5–7, transition rate 0.10–0.25,
and the nearest-class distance of real grids should no longer be dominated
by a single class.

## 2. Improving real-photo preprocessing and 64×64 knot-grid conversion

**Highest priority — the current converter is non-deterministic (0.24 seed
agreement), which invalidates comparisons until fixed.**

| ID | Change | Detail |
|---|---|---|
| P1 | **Deterministic quantization** | replace per-image free k-means with a **fixed 8-color Afghan-dye reference palette** (madder red, deep indigo, walnut brown, ivory, ochre, teal-green, aubergine, charcoal) mapped by nearest-color in Lab space (numpy only, no sklearn dependency at inference). Fallback: k-means with *locked global init centers* + fixed seed |
| P2 | **Block aggregation before quantization** | 64×64 target reached via 2×2 or 4×4 block **majority color** (mode), not per-pixel clustering — kills photo noise at knot scale |
| P3 | **Gentle denoise + normalization** | 3×3 median filter (numpy), gray-world white balance, optional gamma fix — all numpy, deterministic |
| P4 | **Carpet-crop detection** | largest colorful rectangle heuristic (backgrounds/fringes currently pollute grids); conservative: crop only when a clear border exists, else keep full frame |
| P5 | **Validation harness for the converter** | acceptance criteria: (a) seed agreement = 1.0 (deterministic), (b) distinct colors 5–7 (not 8), (c) transition rate < 0.25, (d) re-run M4 real-eval with the fixed converter and report the new top-3 audit — the all-"modern" collapse should break |

Effort: one working session, pure numpy + ffmpeg (installed). No new libraries.

## 3. A small, well-labeled real Afghan dataset with reliable provenance

| ID | Source / method | Provenance tier | Expected yield |
|---|---|---|---|
| R1 | **Tile the 66 existing museum photos** into overlapping 64×64 crops (labels inherit the object's recorded region/provenance; tiles from one photo always stay in one split — see §4) | high (museum CC0) | ~1,300–2,000 labeled tiles **from data we already have** — zero new downloads, biggest single lever |
| R2 | **Deepen existing museum APIs** (Met department browse / objectName='rug' walks; Cleveland's full 95-object carpet list — we took 33) | high | +30–80 objects |
| R3 | **New museum probes** (Smithsonian Open Access API, GWU Textile Museum, Fine Arts Museums SF) — same license whitelist + rate limits as M3.5 | high | +20–60 objects |
| R4 | **Commons structured-data mining** (Wikidata items linked to carpet images, category refinements) | high/medium | +10–40 |
| R5 | **Community photos** (WhatsApp group call: weavers/dealers photograph their own work; written permission recorded; region = owner-declared) | **low (declared)** — stored in a separate tier, never mixed into high-tier evaluation | +20–100, uniquely valuable: contemporary Herat/Baluch work the museums lack |

Labeling discipline (unchanged from M3/M3.5): ethnonym-only claims from
source text, `unknown` otherwise, two-pass review (title + visual),
license + URL + author + access date per record, real/synthetic separation.
Provenance tier recorded per record; low-tier data used only for training
experiments, never for evaluation claims.

Realistic goal: **~2,000+ high-tier labeled real tiles** (R1) → the first
honest domain-transfer training/eval cycle, plus a modest object-level
expansion (R2–R4) and a low-tier contemporary set (R5).

## 4. Leakage prevention & real-world generalization protocol

1. **Object-level grouping** for real-derived tiles: every tile from one
   photo lives in exactly one split — never split tiles of the same carpet
   across train/test (extends the M4 grouped-by-carpet rule).
2. **Frozen benchmark**: once the fixed converter + tiled real set exist,
   the test objects are frozen and never used for tuning. All experiments
   (synthetic upgrades, preprocessing variants) report against the same
   frozen real test objects.
3. **Two numbers, always labeled**: (a) synthetic-holdout macro-F1 = REAL
   accuracy; (b) real-object macro-F1/plausibility = EXPLORATORY transfer
   metric, computed only over classes with ≥3 test samples, with the
   open-set confidence profile alongside.
4. **Pre-registered transfer targets** (written now): transfer macro-F1
   ≥ 0.60 on the frozen high-tier test = meaningful generalization;
   0.40–0.60 = promising, iterate; < 0.40 = still domain-dominated.
5. **Domain-blind tuning rule**: no experiment decision may be made by
   looking at real test performance more than once per phase (prevents
   silent overfitting to the small real set).

## 5. Priority order under 2 cores / 1.9 GB RAM / zero budget

| Phase | Work | Effort | New deps | Why this order |
|---|---|---|---|---|
| **A** | §2 preprocessing fixes (P1–P5) + re-evaluate | ~1 session | none | removes the *measurement bug* (nondeterminism); every later comparison is meaningless until this is fixed; cheapest possible |
| **B** | §3-R1 tile the 66 photos → frozen real benchmark → rerun transfer eval | ~1 session | none | converts existing assets into 1,300–2,000 labels for free; gives the first honest transfer number |
| **C** | §1 synthetic realism (G1–G5) + regenerate synthetic set (M2 pipeline) | 2–3 sessions | none | now guided by a real benchmark instead of guesswork |
| **D** | §3-R2/R3/R4 museum expansion (collector modules) | incremental, network-bound | none | grows the high-tier set while C iterates |
| **E** | §3-R5 community tier (requires your coordination in the WhatsApp group) | your call | none | unique contemporary Afghan material; only when you want it |

Each phase ends with a read-only evaluation + a report before the next
phase starts. **Explicitly out of scope until separately approved:**
CNN training (M5), ONNX/browser deployment (M6), any paid service,
any modification of v1 app files, any writes to existing datasets.

## Risks & honest limitations

- R1 tile-labels inherit object-level region claims — 47/66 objects are
  `unknown`, so those tiles can train nothing; expected *labeled* yield is
  from the 19 high-confidence + 2 medium objects (~500–800 tiles), not the
  full 2,000. (The unlabeled tiles still serve the open-set analysis.)
- The fixed 8-color reference palette is a design choice; it will be
  validated (P5 criteria) before anything is trained on it.
- Museum depth is finite: R2–R4 may yield less than hoped; R5 is the
  long-term lever for Afghan-specific material.
