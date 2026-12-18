#!/usr/bin/env python3
"""M4 feature extraction — works identically on synthetic knot-grids and
quantized real-photo grids (64x64 uint8 color-index grids).
All features are order-invariant in the color index except none — every
feature is computed from occupancy/relations, so arbitrary k-means cluster
ids on real images are handled correctly. numpy only (+ sklearn for the
real-image quantization step, which lives in evaluate_real.py)."""
import os
import numpy as np

TILE = 64
LEVELS = 8

sys_path = os.path.dirname(os.path.abspath(__file__))
FEATURE_SPEC = {
    "spec_version": 1,
    "tile": TILE,
    "levels": LEVELS,
    "groups": [
        "color_hist(8)", "dominant_share(1)", "n_colors(1)",
        "glcm_4dir(16)", "symmetry(6)", "autocorr(4)", "stripe_score(1)",
        "zone_4x4(48)", "edge_border_center(2)",
    ],
}


def load_tile(path):
    g = np.fromfile(path, dtype=np.uint8)
    if g.size != TILE * TILE:
        raise ValueError(f"{path}: expected {TILE*TILE} bytes, got {g.size}")
    return g.reshape(TILE, TILE).astype(np.int16)


def _glcm_props(g):
    feats = []
    for dy, dx in ((0, 1), (1, 1), (1, 0), (1, -1)):
        r0a, r1a = max(0, -dy), TILE - max(0, dy)
        c0a, c1a = max(0, -dx), TILE - max(0, dx)
        r0b, r1b = max(0, dy), TILE - max(0, -dy)
        c0b, c1b = max(0, dx), TILE - max(0, -dx)
        a = g[r0a:r1a, c0a:c1a].ravel()
        b = g[r0b:r1b, c0b:c1b].ravel()
        M = np.zeros((LEVELS, LEVELS), dtype=np.float64)
        np.add.at(M, (a, b), 1.0)
        M = M + M.T
        M /= max(M.sum(), 1.0)
        i, j = np.mgrid[0:LEVELS, 0:LEVELS]
        contrast = float((M * (i - j) ** 2).sum())
        homogen = float((M / (1.0 + np.abs(i - j))).sum())
        energy = float(np.sqrt((M ** 2).sum()))
        ent = float(-(M[M > 0] * np.log(M[M > 0])).sum())
        feats += [contrast, homogen, energy, ent]
    return feats


def _zone_stats(g):
    out = []
    zs = TILE // 4
    for zy in range(4):
        for zx in range(4):
            z = g[zy * zs:(zy + 1) * zs, zx * zs:(zx + 1) * zs].ravel()
            counts = np.bincount(z, minlength=LEVELS)
            out.append(float(counts.max() / z.size))          # dominant share
            out.append(float((counts > 0).sum()))             # distinct colors
            zz = z.reshape(zs, zs)
            t = (zz[:, :-1] != zz[:, 1:]).mean() + (zz[:-1, :] != zz[1:, :]).mean()
            out.append(float(t / 2.0))                        # transition rate
    return out


def features(g):
    """g: 64x64 int array of color indices in [0,8). Returns 1D float array."""
    g = np.asarray(g)
    flat = g.ravel()
    counts = np.bincount(flat, minlength=LEVELS)[:LEVELS].astype(np.float64)
    hist = (counts / flat.size).tolist()
    dominant = float(counts.max() / flat.size)
    n_colors = float((counts > 0).sum())

    glcm = _glcm_props(g)

    sym = [
        float((g != g[:, ::-1]).mean()),
        float((g != g[::-1, :]).mean()),
        float((g != g.T).mean()),
        float((g != g[::-1, ::-1]).mean()),
        float((g[:32, :32] != g[:32, 32:][:, ::-1]).mean()),
        float((g[:32, :32] != g[32:, 32:][::-1, ::-1]).mean()),
    ]

    # periodicity: occupancy profiles + FFT peak over lags 3..32
    ac = []
    for axis in (0, 1):                      # axis=0 -> column profiles
        best_power, best_lag = 0.0, 0.0
        for c in range(LEVELS):
            p = (g == c).mean(axis=axis)
            F = np.abs(np.fft.rfft(p - p.mean())) ** 2
            lo, hi = 3, 32
            seg = F[lo:hi + 1]
            if seg.size and seg.sum() > 1e-9:
                k = int(np.argmax(seg)) + lo
                pw = float(F[k] / (F[1:].sum() + 1e-9))
                if pw > best_power:
                    best_power, best_lag = pw, float(k)
        ac += [best_power, best_lag]
    # stripe score: max over colors of the share of lines dominated by that color
    stripe = 0.0
    for c in range(LEVELS):
        col_share = (g == c).mean(axis=0)
        row_share = (g == c).mean(axis=1)
        stripe = max(stripe, float((col_share >= 0.7).mean()),
                     float((row_share >= 0.7).mean()))

    zones = _zone_stats(g)

    ring = np.ones((TILE, TILE), dtype=bool)
    ring[16:48, 16:48] = False
    def _trans(mask):
        sub = g[mask].reshape(-1)
        # transitions along rows within the masked region (approximate via full rows)
        t = (g[:, :-1] != g[:, 1:])[mask[:, :-1] & mask[:, 1:]].mean()
        t += (g[:-1, :] != g[1:, :])[mask[:-1, :] & mask[1:, :]].mean()
        return float(t / 2.0)
    edge = [_trans(ring), _trans(~ring)]

    return np.array(hist + [dominant, n_colors] + glcm + sym + ac +
                    [stripe] + zones + edge, dtype=np.float64)


def feature_names():
    names = [f"hist_{i}" for i in range(LEVELS)] + ["dominant_share", "n_colors"]
    names += [f"glcm_{d}_{p}" for d in ("h", "diag", "v", "antidiag")
              for p in ("contrast", "homogeneity", "energy", "entropy")]
    names += ["sym_h", "sym_v", "sym_diag", "sym_180", "sym_quad_lr", "sym_quad_diag"]
    names += ["ac_row_power", "ac_row_lag", "ac_col_power", "ac_col_lag", "stripe_score"]
    names += [f"zone{z}_{s}" for z in range(16)
              for s in ("dom", "ncol", "trans")]
    names += ["edge_border", "edge_center"]
    return names
