#!/usr/bin/env python3
"""Minimal pure-stdlib PNG writer (zlib+struct only) — for dataset visualizations."""
import struct, zlib


def write_png(path, width, height, rgb_rows):
    """rgb_rows: list of `height` rows, each a bytes/bytearray of width*3 bytes."""
    raw = b"".join(b"\x00" + bytes(r) for r in rgb_rows)
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def scale_grid_to_rgb(grid, w, h, palette, scale):
    """knot grid (values 0..7) -> rgb rows at `scale` px per knot."""
    rows = []
    for y in range(h * scale):
        gy = grid[(y // scale) * w:( (y // scale) + 1) * w]
        row = bytearray()
        for x in range(w * scale):
            r, g, b = palette[gy[x // scale]]
            row += bytes((r, g, b))
        rows.append(row)
    return rows


def hex_to_rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
