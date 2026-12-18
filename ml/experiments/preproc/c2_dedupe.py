#!/usr/bin/env python3
"""C2: deterministic palette deduplication (v2 overlay — v1 untouched).

Rule: no two yarn codes may share a HEX. For every duplicated hex, later
occurrences are re-assigned the nearest (Lab ΔE) unused candidate color that
keeps >= DMIN distance from every other palette entry. Candidates = v1's
SHADES families (read from engine.js, credited) + Phase A dye palette.
Determinism: no RNG; ties broken by hex string; run-twice assert included.

Inputs : /tmp/weave_out.json (fresh from weave_sample.js — deterministic seeds)
Outputs: ml/reports/visual_review/weave_map_{name}_v2.png
         /tmp/dedup.json (for weave_v2.js)
         ml/reports/visual_review/before_after_modern.png
Originals stay untouched (before-artifacts)."""
import os, sys, json, collections
sys.path.insert(0, os.path.expanduser("~/pylibs"))
sys.path.insert(0, os.path.expanduser("~/negaar-carpet-ai/ml/tools"))
sys.path.insert(0, os.path.expanduser("~/negaar-carpet-ai/ml/experiments/preproc"))
import numpy as np
from png import write_png
from palette import srgb_to_lab, PALETTE_HEX
from validate_maps import read_png_rgb

ROOT = os.path.expanduser("~/negaar-carpet-ai")
VR = os.path.join(ROOT, "ml", "reports", "visual_review")

# v1 engine.js SHADES (read-only copy, for candidate colors only)
SHADES = {
    "red": ["#a8322d", "#7f1d2b", "#b3413a", "#8f1d2f", "#5a1216"],
    "blue": ["#2b3a67", "#1d3a6b", "#3d5a80", "#1b2a4a", "#2b6777"],
    "cream": ["#e8dcc3", "#f1e6cf", "#e0d0b0", "#f6f1e7", "#d9c9a3"],
    "gold": ["#c9a227", "#b48a3c", "#e0b84a", "#8a5a12", "#d4af37"],
    "green": ["#1d3a2b", "#2a9d8f", "#3f5a34", "#4d5a3a", "#52ab98"],
    "brown": ["#6b4a1f", "#8a5a12", "#4d3320", "#b46a3c", "#8e5a3b"],
    "black": ["#1b1b1e", "#2b2417", "#101012", "#3a3a3e", "#1a1a2e"],
    "purple": ["#4b2e83", "#6a4c93", "#2b1b4a", "#7b4b94", "#5a2a6e"],
}
CANDIDATES = sorted({h for arr in SHADES.values() for h in arr} | set(PALETTE_HEX))
DMIN = 15.0          # min Lab distance to every other palette entry

CELL, GAP, SW, BG = 8, 14, 46, 250   # same canvas layout as render_weave.py

def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def lab(hexes):
    return srgb_to_lab(np.array([hexrgb(h) for h in hexes], dtype=float))

def dedupe(palette):
    """Deterministic: duplicate hex -> nearest distinct candidate."""
    pal = list(palette)
    seen_hex = {}
    for i, h in enumerate(pal):
        key = h.lower()
        if key in seen_hex:
            others = [p for j, p in enumerate(pal) if j != i]
            olab = lab(others)
            clab = lab(CANDIDATES)
            best = None
            for ci, cand in enumerate(CANDIDATES):
                lc = clab[ci]
                if any(np.linalg.norm(lc - o) < DMIN for o in olab):
                    continue
                d = np.linalg.norm(lc - lab([h])[0])
                k = (round(d, 6), cand.lower())
                if best is None or k < best[0]:
                    best = (k, cand)
            pal[i] = best[1] if best else pal[i]
        else:
            seen_hex[key] = i
    return pal

def render(name, W, H, pal, grid):
    colors = [hexrgb(c) for c in pal]
    w = W * CELL + GAP + SW + 12
    h = max(H * CELL, len(colors) * 44 + 8)
    canvas = np.full((h, w, 3), BG, dtype=np.uint8)
    for y in range(H):
        for x in range(W):
            canvas[y*CELL:(y+1)*CELL, x*CELL:(x+1)*CELL] = colors[grid[y*W+x]]
    ly = 8
    for i, c in enumerate(colors):
        canvas[ly:ly+32, W*CELL+GAP:W*CELL+GAP+SW] = c
        for k in range(i + 1):
            canvas[ly+34:ly+38, W*CELL+GAP+4+k*4:W*CELL+GAP+8+k*4] = c
        ly += 44
    p = os.path.join(VR, f"weave_map_{name}_v2.png")
    write_png(p, w, h, [canvas[y].tobytes() for y in range(h)])
    return p

def main():
    results = json.load(open("/tmp/weave_out.json"))
    dedup, report = {}, {}
    for r in results:
        before = r["palette"]
        after = dedupe(before)
        assert dedupe(before) == after, "dedupe not deterministic!"
        n_dup_before = len(before) - len(set(h.lower() for h in before))
        n_dup_after = len(after) - len(set(h.lower() for h in after))
        dedup[r["name"]] = after
        report[r["name"]] = {
            "before": before, "after": after,
            "dup_pairs_before": n_dup_before, "dup_pairs_after": n_dup_after,
            "changed_slots": {i: [before[i], after[i]]
                              for i in range(len(before)) if before[i] != after[i]},
        }
        p = render(r["name"], r["view"]["W"], r["view"]["H"], after, r["grid"])
        print(f"{r['name']}: dup {n_dup_before} -> {n_dup_after}; "
              f"changed {report[r['name']]['changed_slots'] or 'none (idempotent)'}")
        print("  v2 png:", p)
    json.dump(dedup, open("/tmp/dedup.json", "w"), indent=1)

    # before/after composite for the modern sample (the failing one)
    r = next(x for x in results if x["name"] == "modern_bold")
    px_b, wb, hb = read_png_rgb(os.path.join(VR, "weave_map_modern_bold.png"))
    px_a, wa, ha = read_png_rgb(os.path.join(VR, "weave_map_modern_bold_v2.png"))
    Hc = max(hb, ha) + 92
    Wc = wb + 16 + wa
    canvas = np.full((Hc, Wc, 3), 255, dtype=np.uint8)
    canvas[:hb, :wb] = px_b
    canvas[:ha, wb + 16:wb + 16 + wa] = px_a
    # swatch strip: codes 4 and 6, before vs after
    rep = report["modern_bold"]
    sx = 8
    for code, (hb_hex, ha_hex) in rep["changed_slots"].items():
        for j, hx in enumerate((hb_hex, ha_hex)):
            canvas[Hc-84:Hc-84+40, sx:sx+40] = hexrgb(hx)
            canvas[Hc-40:Hc-36, sx:sx+40] = 60        # tick per code
            sx += 48
        sx += 24
    p = os.path.join(VR, "before_after_modern.png")
    write_png(p, Wc, Hc, [canvas[y].tobytes() for y in range(Hc)])
    print("composite:", p)
    print(json.dumps(report, indent=1))

if __name__ == "__main__":
    main()
