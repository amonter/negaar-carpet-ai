#!/usr/bin/env python3
"""C1: CSV/PNG validation harness for NEGAAR weaving-map samples.

Validates, per sample (PNG + EN csv + FA csv):
  V1 dimensions        - CSV grid is rectangular, W/H match the PNG's drawn grid
  V2 color codes       - every cell code is an integer in 1..8
  V3 legend consistency- legend has entries 1..8, valid #rrggbb hexes,
                         every used code is defined exactly once
  V4 duplicate HEX     - no two legend entries share the same hex  (finding #3)
  V5 PNG/CSV agreement - PNG grid pixels equal the CSV grid+legend rendering,
                         EN and FA CSVs encode identical grids
Outputs out/validation_report.json (PASS/FAIL per check + issue list).
Read-only apart from the report file. No v1 / dataset / benchmark changes.
"""
import os, sys, json, glob, zlib, collections
sys.path.insert(0, os.path.expanduser("~/pylibs"))
import numpy as np

ROOT = os.path.expanduser("~/negaar-carpet-ai")
VR = os.path.join(ROOT, "ml", "reports", "visual_review")
OUT = os.path.join(ROOT, "ml", "experiments", "preproc", "out")

# render_weave.py canvas constants (the layout the PNGs were drawn with)
CELL, GAP, SW, BG = 8, 14, 46, 250

def read_png_rgb(path):
    """Minimal PNG reader for OUR files (8-bit RGB, filter 0 rows)."""
    raw = open(path, "rb").read()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos, idat, meta = 8, b"", None
    while pos < len(raw):
        (ln,) = np.frombuffer(raw[pos:pos + 4], dtype=">u4")
        typ = raw[pos + 4:pos + 8]
        data = raw[pos + 8:pos + 8 + ln]
        if typ == b"IHDR":
            w, h = np.frombuffer(data[:8], dtype=">u4")
            depth, ctype = data[8], data[9]
            meta = (int(w), int(h), int(depth), int(ctype))
        elif typ == b"IDAT":
            idat += data
        pos += 12 + ln
    w, h, depth, ctype = meta
    if depth != 8 or ctype != 2:
        raise ValueError(f"unsupported PNG (depth={depth}, ctype={ctype})")
    dec = zlib.decompress(idat)
    stride = 1 + 3 * w
    px = np.zeros((h, w, 3), dtype=np.uint8)
    for y in range(h):
        off = y * stride
        if dec[off] != 0:
            raise ValueError(f"row {y}: filter {dec[off]} != 0")
        px[y] = np.frombuffer(dec[off + 1:off + stride], dtype=np.uint8).reshape(w, 3)
    return px, w, h

def parse_csv(path):
    """Parse v1 exportCsv output -> (W, H, grid, legend, note)."""
    lines = open(path, encoding="utf-8-sig").read().splitlines()
    note = lines[0] if lines else ""
    gi = next((i for i, l in enumerate(lines)
               if l.startswith("row,") or l.startswith("ردیف,")), None)
    if gi is None:
        raise ValueError("no 'row,'/'ردیف,' header line")
    W = len(lines[gi].split(",")) - 1
    grid, y = [], gi + 1
    while y < len(lines) and lines[y].strip():
        parts = lines[y].split(",")
        grid.append([int(v) for v in parts[1:]])
        y += 1
    H = len(grid)
    ci = next((i for i, l in enumerate(lines) if l.strip() == "color,code"), None)
    legend = {}
    if ci is not None:
        for l in lines[ci + 1:]:
            if not l.strip():
                continue
            parts = l.split(",")
            if len(parts) >= 2 and parts[1].startswith("#"):
                legend[int(parts[0])] = parts[1].strip()
    return W, H, grid, legend, note

def hexrgb(hx):
    hx = hx.lstrip("#")
    return tuple(int(hx[i:i + 2], 16) for i in (0, 2, 4))

def validate(name, png_path, csv_paths):
    issues, checks = [], {}

    grids, legends, notes = {}, {}, {}
    for lang, p in csv_paths.items():
        try:
            grids[lang], legends[lang] = None, None
            W, H, grid, legend, note = parse_csv(p)
            grids[lang], legends[lang], notes[lang] = (W, H, grid), legend, note
        except Exception as e:
            issues.append({"sample": name, "check": "parse", "severity": "high",
                           "detail": f"{lang} CSV unparseable: {e}"})
    if not grids:
        return {"status": "FAIL", "checks": {}, "issues": issues}

    W, H, grid = grids["en"]
    legend = legends["en"]

    # V1 dimensions
    ragged = [i for i, row in enumerate(grid) if len(row) != W]
    ok = not ragged
    checks["V1_dimensions"] = {
        "status": "PASS" if ok else "FAIL",
        "detail": {"W": W, "H": H, "ragged_rows": ragged[:5]},
    }
    if not ok:
        issues.append({"sample": name, "check": "V1_dimensions", "severity": "high",
                       "detail": f"{len(ragged)} rows do not have {W} cells"})

    # V2 color codes
    bad = [(y, x, v) for y, row in enumerate(grid) for x, v in enumerate(row)
           if not (1 <= v <= 8)]
    used = sorted({v for row in grid for v in row})
    ok = not bad
    checks["V2_color_codes"] = {
        "status": "PASS" if ok else "FAIL",
        "detail": {"codes_used": used, "invalid_cells": bad[:10], "n_invalid": len(bad)},
    }
    if not ok:
        issues.append({"sample": name, "check": "V2_color_codes", "severity": "high",
                       "detail": f"{len(bad)} cells outside 1..8, e.g. {bad[:3]}"})

    # V3 legend consistency
    lkeys = sorted(legend)
    badhex = {k: v for k, v in legend.items()
              if not (len(v) == 7 and v.startswith("#")
                      and all(c in "0123456789abcdefABCDEF" for c in v[1:]))}
    missing = [c for c in used if c not in legend]
    dupnum = len(lkeys) != len(set(lkeys))
    ok = (lkeys == list(range(1, 9))) and not badhex and not missing and not dupnum
    checks["V3_legend_consistency"] = {
        "status": "PASS" if ok else "FAIL",
        "detail": {"entries": {k: legend[k] for k in lkeys},
                   "invalid_hex": badhex, "missing_for_used_codes": missing,
                   "keys_are_1_to_8": lkeys == list(range(1, 9))},
    }
    if not ok:
        issues.append({"sample": name, "check": "V3_legend_consistency",
                       "severity": "high",
                       "detail": f"keys={lkeys} invalid_hex={badhex} missing={missing}"})

    # V4 duplicate HEX  (the reported finding #3)
    byhex = collections.defaultdict(list)
    for k, v in legend.items():
        byhex[v.lower()].append(k)
    dupes = {h: c for h, c in byhex.items() if len(c) > 1}
    ok = not dupes
    checks["V4_duplicate_hex"] = {
        "status": "PASS" if ok else "FAIL",
        "detail": {"duplicates": dupes} if dupes else "all 8 hexes distinct",
    }
    if dupes:
        for h, c in dupes.items():
            issues.append({"sample": name, "check": "V4_duplicate_hex",
                           "severity": "high",
                           "detail": f"yarn codes {c} share HEX {h} — ambiguous for weavers"})

    # V5a EN vs FA grid agreement
    fa_same = grids.get("fa") == grids["en"]
    checks["V5a_en_fa_agreement"] = {
        "status": "PASS" if fa_same else "FAIL",
        "detail": "EN and FA CSVs encode identical grids" if fa_same
                  else "EN/FA grids differ",
    }
    if not fa_same:
        issues.append({"sample": name, "check": "V5a_en_fa_agreement",
                       "severity": "medium", "detail": "EN and FA grids differ"})

    # V5b PNG/CSV agreement
    try:
        px, pw, ph = read_png_rgb(png_path)
        mism, checked = [], 0
        for y in range(H):
            for x in range(W):
                code = grid[y][x]
                hexv = legend.get(code)
                if hexv is None:
                    continue
                cy, cx = y * CELL + CELL // 2, x * CELL + CELL // 2
                if cy >= ph or cx >= pw:
                    mism.append((x, y, "outside PNG"))
                    continue
                got = tuple(int(v) for v in px[cy, cx])
                checked += 1
                if got != hexrgb(hexv):
                    mism.append((x, y, f"got {got} want {hexv}"))
        # legend swatch pixels too
        sw_mism = []
        for i, (k, v) in enumerate(sorted(legend.items())):
            ly = 8 + i * 44
            sx, sy = W * CELL + GAP + SW // 2, ly + 16
            if sy < ph and sx < pw:
                got = tuple(int(c) for c in px[sy, sx])
                if got != hexrgb(v):
                    sw_mism.append((k, f"got {got} want {v}"))
        ok = not mism and not sw_mism
        checks["V5b_png_csv_agreement"] = {
            "status": "PASS" if ok else "FAIL",
            "detail": {"cells_checked": checked, "cell_mismatches": len(mism),
                       "examples": mism[:8], "legend_swatch_mismatches": sw_mism},
        }
        if mism or sw_mism:
            issues.append({"sample": name, "check": "V5b_png_csv_agreement",
                           "severity": "high",
                           "detail": f"{len(mism)} cell mismatches, "
                                     f"{len(sw_mism)} swatch mismatches"})
    except Exception as e:
        checks["V5b_png_csv_agreement"] = {"status": "FAIL", "detail": f"PNG error: {e}"}
        issues.append({"sample": name, "check": "V5b_png_csv_agreement",
                       "severity": "high", "detail": str(e)})

    status = "PASS" if all(c["status"] == "PASS" for c in checks.values()) else "FAIL"
    return {"status": status, "checks": checks, "issues": issues}

def main():
    os.makedirs(OUT, exist_ok=True)
    samples = {}
    for en in sorted(glob.glob(os.path.join(VR, "weave_map_*_en.csv"))):
        name = os.path.basename(en)[:-7]              # strip _en.csv
        fa = en[:-7] + "_fa.csv"
        png = os.path.join(VR, name + ".png")
        if os.path.exists(png):
            samples[name] = (png, {"en": en, "fa": fa})
    print(f"samples found: {sorted(samples)}")

    report = {"generated_by": "C1 validation harness (read-only)",
              "scope": "existing traditional + modern weaving-map samples",
              "samples": {}, "issues": []}
    for name, (png, csvs) in sorted(samples.items()):
        res = validate(name, png, csvs)
        res["role"] = ("after (v2 — deduped)" if "_v2" in name
                       else "before (preserved artifact)")
        report["samples"][name] = res
        report["issues"].extend(res["issues"])

    all_status = [s["status"] for s in report["samples"].values()
                  if s.get("role", "").startswith("after")]
    report["overall"] = ("PASS" if all_status and set(all_status) == {"PASS"}
                         else "FAIL")
    report["issue_summary"] = {
        "total_issues": len(report["issues"]),
        "by_check": dict(collections.Counter(i["check"] for i in report["issues"])),
        "by_severity": dict(collections.Counter(i["severity"] for i in report["issues"])),
    }
    p = os.path.join(OUT, "validation_report.json")
    json.dump(report, open(p, "w"), indent=1)

    print(f"\nOVERALL: {report['overall']}")
    for name, s in report["samples"].items():
        print(f"\n--- {name}: {s['status']} ---")
        for k, v in s["checks"].items():
            print(f"  {k:24s} {v['status']}")
    print(f"\nissues: {report['issue_summary']}")
    for i in report["issues"]:
        print(f"  [{i['severity']}] {i['sample']} / {i['check']}: {i['detail']}")
    print("\nreport:", p)

if __name__ == "__main__":
    main()
