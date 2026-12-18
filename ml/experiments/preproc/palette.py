#!/usr/bin/env python3
"""Fixed 8-color Afghan dye reference palette + sRGB->Lab conversion.
All constants are hardcoded (deterministic); no random seeds anywhere."""

# Fixed reference palette (sRGB hex) — chosen from traditional Afghan dye
# chemistry: madder, indigo, walnut, ivory, weld-ochre, teal-green, plum, charcoal
PALETTE_HEX = [
    "#9E3B2E",  # 0 madder red
    "#2C3E70",  # 1 deep indigo
    "#5B4632",  # 2 walnut brown
    "#EDE3D0",  # 3 ivory / cream
    "#C89B3C",  # 4 ochre gold (weld)
    "#3E6B5C",  # 5 teal-green
    "#4A2C3A",  # 6 aubergine / plum
    "#2B2B2B",  # 7 charcoal / near-black
]
PALETTE_NAMES = ["madder_red", "deep_indigo", "walnut_brown", "ivory_cream",
                 "ochre_gold", "teal_green", "aubergine_plum", "charcoal"]


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def srgb_to_lab(rgb):
    """rgb: float array (..., 3) in 0..255 -> Lab (D65). Vectorized numpy."""
    import numpy as np
    c = np.asarray(rgb, dtype=np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124564, 0.3575761, 0.1804375],
                  [0.2126729, 0.7151522, 0.0721750],
                  [0.0193339, 0.1191920, 0.9503041]])
    xyz = lin @ M.T
    xyz /= np.array([0.95047, 1.0, 1.08883])
    eps, kap = 216.0 / 24389.0, 24389.0 / 27.0
    f = np.where(xyz > eps, np.cbrt(xyz), (kap * xyz + 16.0) / 116.0)
    L = 116.0 * f[..., 1] - 16.0
    a = 500.0 * (f[..., 0] - f[..., 1])
    b = 200.0 * (f[..., 1] - f[..., 2])
    return np.stack([L, a, b], axis=-1)


def palette_lab():
    import numpy as np
    rgb = np.array([hex_to_rgb(h) for h in PALETTE_HEX], dtype=np.float64)
    return srgb_to_lab(rgb)          # (8, 3)
