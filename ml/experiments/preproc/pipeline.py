#!/usr/bin/env python3
"""Deterministic real-photo -> 64x64 knot-grid pipeline (Phase A).

Pipeline (every step fixed, no random seeds, no sklearn):
  1. decode image at working size (min side WS, aspect preserved) via ffmpeg
  2. gray-world white balance
  3. 3x3 median filter (numpy)
  4. per-pixel nearest fixed-palette color in Lab space
  5. 2x2 block majority (mode) -> 64x64 color-index grid
Determinism contract: identical input bytes -> identical output grid bytes.
"""
import os, io, json, hashlib, subprocess
import numpy as np
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.expanduser("~/pylibs"))
sys.path.insert(0, HERE)
from palette import palette_lab

WS = 128          # working size: min side before block aggregation (2x2 -> 64)
TILE = 64


def ffprobe_dims(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                       capture_output=True, text=True, timeout=60)
    w, h = r.stdout.strip().split(",")[:2]
    return int(w), int(h)


def decode_rgb(path, min_side):
    """Decode full image scaled so min side = min_side (aspect preserved)."""
    w, h = ffprobe_dims(path)
    if w <= h:
        tw, th = min_side, max(1, round(min_side * h / w))
    else:
        tw, th = max(1, round(min_side * w / h)), min_side
    tw, th = max(tw, 64), max(th, 64)
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", path,
                        "-vf", f"scale={tw}:{th}", "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True, timeout=180)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed {path}: {r.stderr[:80]}")
    n = tw * th * 3
    buf = r.stdout
    if len(buf) < n:
        buf = buf + b"\x00" * (n - len(buf))     # pad rare rounding edge cases
    return np.frombuffer(buf[:n], dtype=np.uint8).reshape(th, tw, 3)


def gray_world(rgb):
    means = rgb.reshape(-1, 3).mean(axis=0)
    gray = means.mean()
    scale = gray / np.maximum(means, 1e-6)
    out = rgb.astype(np.float64) * scale
    return np.clip(out, 0, 255).astype(np.uint8)


def median3(rgb):
    pad = np.pad(rgb, ((1, 1), (1, 1), (0, 0)), mode="edge")
    stack = np.stack([pad[y:y + rgb.shape[0], x:x + rgb.shape[1]]
                      for y in range(3) for x in range(3)], axis=0)
    return np.median(stack, axis=0).astype(np.uint8)


def to_palette_indices(rgb):
    lab = srgb_to_lab_stable(rgb.astype(np.float64))
    plat = palette_lab()                                  # (8, 3)
    d = ((lab[..., None, :] - plat[None, None, :, :]) ** 2).sum(-1)
    return d.argmin(-1).astype(np.uint8)


def srgb_to_lab_stable(rgb255):
    from palette import srgb_to_lab
    return srgb_to_lab(rgb255)


def block_mode(idx, block=2):
    H, W = idx.shape
    Hb, Wb = H // block, W // block
    cut = idx[:Hb * block, :Wb * block]
    onehot = np.eye(8, dtype=np.uint8)[cut]
    sums = onehot.reshape(Hb, block, Wb, block, 8).sum(axis=(1, 3))
    return sums.argmax(-1).astype(np.uint8)               # 64x64


def image_to_grid(path):
    """Full deterministic pipeline: path -> 64x64 uint8 grid (whole-object view).
    Square center-crop of the min-side, so no aspect artifacts."""
    rgb = decode_rgb(path, WS)
    H, W, _ = rgb.shape
    s = min(H, W)
    y0, x0 = (H - s) // 2, (W - s) // 2
    rgb = rgb[y0:y0 + s, x0:x0 + s]
    rgb = gray_world(rgb)
    rgb = median3(rgb)
    idx = to_palette_indices(rgb)                          # 128 x 128
    grid = block_mode(idx, block=WS // TILE)               # 2x2 -> 64x64
    return grid


def grid_sha(grid):
    return hashlib.sha256(grid.tobytes()).hexdigest()


def extract_crops(path, min_side=256, stride=32):
    """Phase B: deterministic overlapping 64x64 crops at higher working size."""
    rgb = decode_rgb(path, min_side)
    rgb = gray_world(rgb)
    rgb = median3(rgb)
    idx = to_palette_indices(rgb)
    H, W = idx.shape
    crops = []
    for y in range(0, max(H - TILE, 0) + 1, stride):
        for x in range(0, max(W - TILE, 0) + 1, stride):
            block = idx[y:y + TILE, x:x + TILE]
            crops.append((x, y, block.copy()))
    return crops, (H, W)
