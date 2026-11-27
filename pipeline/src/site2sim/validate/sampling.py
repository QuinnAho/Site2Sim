"""pure helpers for the checks: bilinear sampling of a north-up grid, and a field by field diff."""

from __future__ import annotations

import math

import numpy as np
from rasterio.transform import Affine


def bilinear_at(data: np.ndarray, tr: Affine, x, y) -> np.ndarray:
    """values of grid data (affine tr, pixel-is-area) at points x, y, bilinear between pixel centres.

    points outside the outer pixel centres come back as nan.
    """
    # fractional position in pixel-centre units: centre (0, 0) is at the first pixel's middle
    fc = (np.asarray(x, dtype=np.float64) - tr.c) / tr.a - 0.5
    fr = (np.asarray(y, dtype=np.float64) - tr.f) / tr.e - 0.5
    rows, cols = data.shape
    out_side = (fc < 0) | (fr < 0) | (fc > cols - 1) | (fr > rows - 1)
    c0 = np.clip(np.floor(fc).astype(np.int64), 0, cols - 2)
    r0 = np.clip(np.floor(fr).astype(np.int64), 0, rows - 2)
    tc, tr_ = fc - c0, fr - r0
    d = data.astype(np.float64)
    v = (
        d[r0, c0] * (1 - tc) * (1 - tr_)
        + d[r0, c0 + 1] * tc * (1 - tr_)
        + d[r0 + 1, c0] * (1 - tc) * tr_
        + d[r0 + 1, c0 + 1] * tc * tr_
    )
    return np.where(out_side, np.nan, v)


def slope_deg(data: np.ndarray, pixel_m: float) -> np.ndarray:
    gy, gx = np.gradient(data.astype(np.float64), pixel_m)
    return np.degrees(np.arctan(np.hypot(gx, gy)))


def max_3x3(a: np.ndarray) -> np.ndarray:
    """the largest value in each cell's 3 x 3 neighbourhood, edges padded with their own values."""
    p = np.pad(a, 1, mode="edge")
    return np.lib.stride_tricks.sliding_window_view(p, (3, 3)).max(axis=(2, 3))


def diff_fields(want, got, tol: float, path: str = "") -> list[str]:
    """every path where got differs from want. numbers within tol count as equal."""
    if isinstance(want, dict) and isinstance(got, dict):
        out = []
        for k in sorted(set(want) | set(got)):
            p = f"{path}/{k}" if path else k
            if k not in got:
                out.append(f"{p}: missing")
            elif k not in want:
                out.append(f"{p}: not expected")
            else:
                out += diff_fields(want[k], got[k], tol, p)
        return out
    if isinstance(want, list) and isinstance(got, list):
        if len(want) != len(got):
            return [f"{path}: {len(got)} items, want {len(want)}"]
        pairs = enumerate(zip(want, got, strict=True))
        return [e for i, (a, b) in pairs for e in diff_fields(a, b, tol, f"{path}/{i}")]
    numbers = (int, float)
    if (isinstance(want, numbers) and isinstance(got, numbers)
            and not isinstance(want, bool) and not isinstance(got, bool)):
        return [] if math.isclose(want, got, rel_tol=tol, abs_tol=tol) else [f"{path}: {got}, want {want}"]
    return [] if want == got else [f"{path}: {got!r}, want {want!r}"]
