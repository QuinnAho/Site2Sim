"""registration between two layers on the same grid: the shift that lines them up best, and how sharp
that best match is. pure numpy, so a hand-made pair with a known shift proves it.

the measure is the normalised cross-correlation (pearson r) over a fixed central window of the
reference, against the moving layer's window shifted by whole cells, refined below a cell by a
parabola through the peak and its neighbours. it is the standard area-based image matching measure.
"""

from __future__ import annotations

import numpy as np


def ndvi(red: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """(nir - red) / (nir + red), and 0 where both are 0. vegetation is bright in near infrared."""
    r, n = red.astype(np.float32), nir.astype(np.float32)
    s = n + r
    return np.where(s > 0, (n - r) / np.where(s > 0, s, 1), 0).astype(np.float32)


def box_mean(a: np.ndarray, k: int) -> np.ndarray:
    """mean over a k x k box around each cell (k odd), edges padded with their own values."""
    h = k // 2
    p = np.pad(a.astype(np.float64), ((h + 1, h), (h + 1, h)), mode="edge")
    c = p.cumsum(0).cumsum(1)
    s = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    return (s / (k * k)).astype(np.float32)


def highpass(a: np.ndarray, k: int) -> np.ndarray:
    """a minus its k x k local mean, so the match rides on edges and crowns, not on the slow trend.
    k 0 leaves it as it is."""
    return a.astype(np.float32) if k <= 0 else (a - box_mean(a, k)).astype(np.float32)


def correlation_surface(ref: np.ndarray, mov: np.ndarray, max_shift: int) -> np.ndarray:
    """r[dy + s, dx + s] for every whole-cell shift up to max_shift each way.

    r at (dy, dx) compares ref's centre window with mov's window moved dy rows down and dx columns
    right, so a peak at dy = +2 means mov's content sits 2 rows south of ref's.
    """
    s = max_shift
    rows, cols = ref.shape
    a = ref[s : rows - s, s : cols - s].astype(np.float64)
    a = a - a.mean()
    na = np.sqrt((a * a).sum())
    out = np.full((2 * s + 1, 2 * s + 1), np.nan)
    for dy in range(-s, s + 1):
        for dx in range(-s, s + 1):
            b = mov[s + dy : rows - s + dy, s + dx : cols - s + dx].astype(np.float64)
            b = b - b.mean()
            nb = np.sqrt((b * b).sum())
            if na > 0 and nb > 0:
                out[dy + s, dx + s] = float((a * b).sum() / (na * nb))
    return out


def parabola_offset(m1: float, c0: float, p1: float) -> float:
    """where a parabola through (-1, m1), (0, c0), (1, p1) peaks, in (-0.5, 0.5) for a true peak."""
    den = m1 - 2 * c0 + p1
    return 0.0 if den == 0 or not np.isfinite(den) else float(0.5 * (m1 - p1) / den)


def weak_reason(r: dict, min_psr: float) -> str:
    """why a best_shift result is too weak to trust, or "" when it is not. one rule for every pair.

    a peak on the search edge may lie beyond it, and a peak that does not stand out of the surface
    (sharpness under min_psr) is not placed. either is no result, never a confident shift.
    """
    if r["peak_on_search_edge"]:
        return "peak on the search edge"
    psr = r["sharpness_psr"]
    if psr is None or psr < min_psr:
        return f"sharpness {psr if psr is None else round(psr, 2)} under {min_psr}"
    return ""


def best_shift(ref: np.ndarray, mov: np.ndarray, max_shift: int, peak_exclude: int = 1) -> dict:
    """the shift of mov against ref with the highest r, and how much it stands out.

    sharpness is the peak-to-sidelobe ratio: (peak - mean) / std of r outside the peak's
    (2 * peak_exclude + 1) square. a flat surface gives a small number, one clear match a large one.
    """
    r = correlation_surface(ref, mov, max_shift)
    s = max_shift
    iy, ix = np.unravel_index(int(np.nanargmax(r)), r.shape)
    peak = float(r[iy, ix])
    on_edge = iy in (0, 2 * s) or ix in (0, 2 * s)
    fy = 0.0 if on_edge else parabola_offset(r[iy - 1, ix], peak, r[iy + 1, ix])
    fx = 0.0 if on_edge else parabola_offset(r[iy, ix - 1], peak, r[iy, ix + 1])
    side = r.copy()
    e = peak_exclude
    side[max(iy - e, 0) : iy + e + 1, max(ix - e, 0) : ix + e + 1] = np.nan
    sd = float(np.nanstd(side))
    return {
        "dx_cells": int(ix - s),
        "dy_cells": int(iy - s),
        "dx_sub_cells": float(ix - s + fx),
        "dy_sub_cells": float(iy - s + fy),
        "peak_r": peak,
        "zero_r": float(r[s, s]),
        "sharpness_psr": float((peak - np.nanmean(side)) / sd) if sd > 0 else None,
        "peak_on_search_edge": bool(on_edge),
    }
