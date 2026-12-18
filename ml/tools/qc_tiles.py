#!/usr/bin/env python3
"""M2 quality control: score every tile, flag blanks/low-detail crops.
Writes dataset-synthetic/qc.csv + labels_qc.csv (curated subset used by M4).
Rejected tiles stay on disk (provenance) but are excluded from labels_qc.csv.
Stdlib only."""
import csv, os, sys
from collections import Counter

ROOT = os.path.join(os.path.dirname(__file__), "..")
SYN = os.path.join(ROOT, "dataset-synthetic")
TILE = 64


def stats(buf):
    n = len(buf)
    hist = [0] * 8
    for v in buf:
        hist[v] += 1
    dominant = max(hist) / n
    colors = sum(1 for c in hist if c > 0)
    # color-change edges, horizontal + vertical
    trans = 0
    for y in range(TILE):
        row = buf[y * TILE:(y + 1) * TILE]
        trans += sum(1 for x in range(1, TILE) if row[x] != row[x - 1])
        col = buf[y::TILE]
    for x in range(TILE):
        col = buf[x::TILE]
        trans += sum(1 for y in range(1, TILE) if col[y] != col[y - 1])
    return dominant, colors, trans


def main():
    with open(os.path.join(SYN, "labels.csv"), newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print("scoring", len(rows), "tiles ...")
    scored = []
    for r in rows:
        with open(os.path.join(SYN, "tiles", r["tile_id"] + ".bin"), "rb") as f:
            buf = f.read()
        dom, cols, trans = stats(buf)
        scored.append({**r, "dominant_share": round(dom, 3), "n_colors": cols, "transitions": trans})

    # report distributions to choose honest thresholds
    doms = sorted(s["dominant_share"] for s in scored)
    trs = sorted(s["transitions"] for s in scored)
    def pct(a, p): return a[int(p * (len(a) - 1))]
    print("dominant_share pct10/50/90/99:", pct(doms, .1), pct(doms, .5), pct(doms, .9), pct(doms, .99))
    print("transitions   pct10/50/90/01:", pct(trs, .1), pct(trs, .5), pct(trs, .9), trs[0])

    DOM_MAX = 0.93   # more than 93% one color -> blank-ish crop
    TR_MIN = 24      # fewer than 24 color-change edges -> flat/featureless
    kept, rejected = [], []
    for s in scored:
        reasons = []
        if s["dominant_share"] > DOM_MAX: reasons.append(f"blank-ish({s['dominant_share']})")
        if s["transitions"] < TR_MIN: reasons.append(f"flat({s['transitions']})")
        if s["n_colors"] < 3: reasons.append(f"fewcolors({s['n_colors']})")
        s["qc"] = "keep" if not reasons else "reject"
        s["qc_reason"] = ";".join(reasons)
        (kept if not reasons else rejected).append(s)

    with open(os.path.join(SYN, "qc.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(scored[0].keys()))
        w.writeheader(); w.writerows(scored)
    with open(os.path.join(SYN, "labels_qc.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(kept[0].keys()))
        w.writeheader(); w.writerows(kept)

    print(f"\nkept {len(kept)} / rejected {len(rejected)} (thresholds: dominant<={DOM_MAX}, transitions>={TR_MIN})")
    kc, rc = Counter(s["style"] for s in kept), Counter(s["style"] for s in rejected)
    for style in sorted(kc):
        print(f"  {style}: kept {kc[style]:3d}  rejected {rc.get(style, 0):3d}")
    rr = Counter(s["qc_reason"].split("(")[0] for s in rejected)
    print("rejection reasons:", dict(rr))


if __name__ == "__main__":
    main()
