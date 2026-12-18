#!/usr/bin/env python3
"""M2 verification: render dataset tiles + reference carpets to contact-sheet PNGs.
Stdlib only. Outputs to ml/reports/."""
import csv, json, base64, os, sys, random
sys.path.insert(0, os.path.dirname(__file__))
from png import write_png, scale_grid_to_rgb, hex_to_rgb

ROOT = os.path.join(os.path.dirname(__file__), "..")
SYN = os.path.join(ROOT, "dataset-synthetic")
REPORTS = os.path.join(ROOT, "reports")
os.makedirs(REPORTS, exist_ok=True)
TILE = 64


def load_rows():
    with open(os.path.join(SYN, "labels.csv"), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def grid_of_tile(tile_id):
    with open(os.path.join(SYN, "tiles", tile_id + ".bin"), "rb") as f:
        return list(f.read())


def grid_of_carpet(carpet_id):
    with open(os.path.join(SYN, "reference_carpets", carpet_id + ".json"), encoding="utf-8") as f:
        j = json.load(f)
    return list(base64.b64decode(j["grid_b64"])), j["palette"], j["W"], j["H"]


def contact_sheet(path, cells, cols, cell_px, bg=(240, 234, 214), labels=None):
    """cells: list of (grid, palette, w, h). Renders grid + label strip."""
    import math
    rows_n = math.ceil(len(cells) / cols)
    LABEL_H = 14 if labels else 0
    W = cols * cell_px
    H = rows_n * (cell_px + LABEL_H)
    out = []
    font = {  # tiny 3x5 font for A-Z0-9- only
        'A': ["010","101","111","101","101"], 'B': ["110","101","110","101","110"],
        'C': ["011","100","100","100","011"], 'D': ["110","101","101","101","110"],
        'E': ["111","100","110","100","111"], 'F': ["111","100","110","100","100"],
        'G': ["011","100","101","101","011"], 'H': ["101","101","111","101","101"],
        'I': ["111","010","010","010","111"], 'J': ["001","001","001","101","010"],
        'K': ["101","110","100","110","101"], 'L': ["100","100","100","100","111"],
        'M': ["101","111","111","101","101"], 'N': ["110","101","101","101","101"],
        'O': ["010","101","101","101","010"], 'P': ["110","101","110","100","100"],
        'Q': ["010","101","101","110","011"], 'R': ["110","101","110","110","101"],
        'S': ["011","100","010","001","110"], 'T': ["111","010","010","010","010"],
        'U': ["101","101","101","101","111"], 'V': ["101","101","101","101","010"],
        'W': ["101","101","111","111","101"], 'X': ["101","101","010","101","101"],
        'Y': ["101","101","010","010","010"], 'Z': ["111","001","010","100","111"],
        '-': ["000","000","111","000","000"], '0': ["111","101","101","101","111"],
        '1': ["010","110","010","010","111"], '2': ["110","001","010","100","111"],
        '3': ["111","001","011","001","111"], '4': ["101","101","111","001","001"],
        '5': ["111","100","111","001","111"], '6': ["011","100","111","101","111"],
        '7': ["111","001","010","010","010"], '8': ["111","101","111","101","111"],
        '9': ["111","101","111","001","111"], '.': ["000","000","000","000","010"],
        ' ': ["000","000","000","000","000"],
    }
    for r in range(rows_n):
        # tile rows
        for yy in range(cell_px):
            row = bytearray()
            for c in range(cols):
                idx = r * cols + c
                if idx >= len(cells):
                    row += bytes(bg) * cell_px
                    continue
                grid, pal, w, h = cells[idx]
                scale = max(1, cell_px // max(w, h))
                gx = (yy * w) // cell_px
                for xx in range(cell_px):
                    gxi = (xx * w) // cell_px
                    v = grid[gx * w + gxi] if (gx < h and gxi < w) else 0
                    col = pal[v] if v < len(pal) else bg
                    row += bytes(col)
            out.append(row)
        # label rows
        if labels:
            for yy in range(LABEL_H):
                row = bytearray()
                for c in range(cols):
                    idx = r * cols + c
                    txt = labels[idx] if idx < len(labels) else ""
                    row += bytes((60, 50, 30)) * cell_px
                    if txt:
                        # draw text centered-ish
                        chars = [ch for ch in txt.upper() if ch in font][: (cell_px // 4)]
                        xoff = max(0, (cell_px - len(chars) * 4) // 2)
                        for ci, ch in enumerate(chars):
                            glyph = font[ch]
                            if 0 <= yy < 5:
                                for px in range(3):
                                    if glyph[yy][px] == '1':
                                        x = xoff + ci * 4 + px
                                        if x < cell_px:
                                            row[x * 3:x * 3 + 3] = bytes((255, 240, 200))
                out.append(row)
    write_png(path, W, H, out)
    print("wrote", path, f"({W}x{H}, {len(cells)} cells)")


def main():
    rows = load_rows()
    styles = sorted({r["style"] for r in rows})
    print("styles:", ", ".join(styles))
    print("total tiles:", len(rows))

    # 1) per-style tile sheet: up to 8 tiles each, 80px cells (bigger = reviewable)
    for style in styles:
        srows = [r for r in rows if r["style"] == style][:8]
        cells, labels = [], []
        for r in srows:
            g = grid_of_tile(r["tile_id"])
            pal = [hex_to_rgb(h) for h in r["palette_hex"].split("|")]
            cells.append((g, pal, TILE, TILE))
            labels.append(r["tile_id"][-8:])
        contact_sheet(os.path.join(REPORTS, f"tiles_{style}.png"), cells, 4, 80, labels=labels)

    # 1b) single overview mosaic: 2 tiles per style, 80px, labeled with style name
    mosaic_cells, mosaic_labels = [], []
    for style in styles:
        srows = [r for r in rows if r["style"] == style][:2]
        for r in srows:
            g = grid_of_tile(r["tile_id"])
            pal = [hex_to_rgb(h) for h in r["palette_hex"].split("|")]
            mosaic_cells.append((g, pal, TILE, TILE))
            mosaic_labels.append(style[:10])
    contact_sheet(os.path.join(REPORTS, "mosaic_all_styles.png"), mosaic_cells, 5, 80, labels=mosaic_labels)

    # 2) one reference carpet per style (full carpet, 220px)
    carpet_cells, carpet_labels = [], []
    for style in styles:
        cid = f"syn-carpet-{style}-000"
        try:
            g, palhex, W, H = grid_of_carpet(cid)
        except FileNotFoundError:
            continue
        pal = [hex_to_rgb(h) for h in palhex]
        carpet_cells.append((g, pal, W, H))
        carpet_labels.append(style[:10])
    contact_sheet(os.path.join(REPORTS, "reference_carpets.png"), carpet_cells, 5, 200, labels=carpet_labels)

    # 3) class balance summary
    from collections import Counter
    c = Counter(r["style"] for r in rows)
    fam = Counter(r["family"] for r in rows)
    sym = Counter(r["symmetry"] for r in rows)
    reg = Counter(r["region"] for r in rows)
    pk = Counter(r["palette_kind"] for r in rows)
    print("\nclass balance (tiles):", dict(c))
    print("families:", dict(fam))
    print("symmetry groups:", dict(sym))
    print("regions:", dict(reg))
    print("palettes:", dict(pk))
    # verify every tile file exists and is exactly 4096 bytes
    bad = 0
    for r in rows:
        p = os.path.join(SYN, "tiles", r["tile_id"] + ".bin")
        if not os.path.exists(p) or os.path.getsize(p) != TILE * TILE:
            bad += 1
    print("\nintegrity: missing/wrong-size tiles =", bad, f"of {len(rows)}")


if __name__ == "__main__":
    main()
