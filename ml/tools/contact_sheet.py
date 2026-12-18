#!/usr/bin/env python3
"""Compose a contact sheet from per-image PPM files (decoded via ffmpeg).
Pure stdlib composition; writes PNG via tools/png.py."""
import os, subprocess, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from png import write_png

THUMBS = sys.argv[1] if len(sys.argv) > 1 else "/tmp/thumbs"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/tmp/real_sheet.png"
CELL = 150          # display size per cell
COLS = 10
PAD = 4
BG = (255, 255, 255)


def read_ppm(path):
    with open(path, "rb") as f:
        data = f.read()
    # parse P6 header: magic, width height, maxval
    parts = []
    i = 0
    while len(parts) < 4:
        # skip whitespace/comments
        while i < len(data) and data[i:i + 1].isspace():
            i += 1
        if data[i:i + 1] == b"#":
            while data[i:i + 1] not in (b"\n", b""):
                i += 1
            continue
        j = i
        while j < len(data) and not data[j:j + 1].isspace():
            j += 1
        parts.append(data[i:j]); i = j
    i += 1  # single whitespace after maxval
    w, h = int(parts[1]), int(parts[2])
    return w, h, data[i:i + w * h * 3]


def cover_rgb(path):
    """decode any image via ffmpeg to ppm, center-crop to CELLxCELL rgb."""
    ppm = path + ".ppm"
    if not os.path.exists(ppm):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", path, ppm],
                       check=True, capture_output=True)
    w, h, px = read_ppm(ppm)
    # center-crop to square then scale to CELL (nearest neighbor)
    side = min(w, h)
    x0, y0 = (w - side) // 2, (h - side) // 2
    rows = []
    for y in range(CELL):
        sy = y0 + (y * side) // CELL
        row = bytearray()
        for x in range(CELL):
            sx = x0 + (x * side) // CELL
            o = (sy * w + sx) * 3
            row += px[o:o + 3]
        rows.append(row)
    return rows


files = sorted(f for f in glob.glob(os.path.join(THUMBS, "*"))
               if f.lower().endswith((".jpg", ".jpeg", ".png")) and not f.endswith(".ppm"))
print("images:", len(files))
cells = []
for i, f in enumerate(files):
    try:
        cells.append(cover_rgb(f))
    except Exception as e:
        print("  skip", os.path.basename(f)[:40], str(e)[:50])
print("rendered cells:", len(cells))

rows_n = (len(cells) + COLS - 1) // COLS
W = COLS * (CELL + PAD) + PAD          # 10*154+4 = 1544
H = rows_n * (CELL + PAD) + PAD        # rows*154+4 = 1544
# bytes(n) with an int makes n ZERO bytes (black!) — build white rows explicitly
WROW = bytes(BG) * W                   # one full white row
out = [WROW] * PAD                     # top padding
for r in range(rows_n):
    for y in range(CELL):
        row = bytearray(bytes(BG) * PAD)              # left padding (white)
        for c in range(COLS):
            idx = r * COLS + c
            row += bytes(cells[idx][y]) if idx < len(cells) else bytes(BG) * CELL
            row += bytes(BG) * PAD                    # gap after every column
        out.append(bytes(row))
    out.extend([WROW] * PAD)                          # gap between rows
write_png(OUT, W, H, out)
print("wrote", OUT, f"({W}x{H})")
