"""rung v1, terrain: the package's heights against a coarser reference surface the build never used.

all pure numpy. the glue (rung_checks.py) brings each package cell's position in the reference's
pixel grid, so the averaging, the stats and the shift search here can be proved on hand-made grids.

positions are in reference pixel units with 0 at the grid's outer corner, so a pixel's centre is at
(col + 0.5, row + 0.5).
"""

from __future__ import annotations

import numpy as np


def open_ground(canopy: np.ndarray, slope: np.ndarray, water: np.ndarray, canopy_max_m: float,
                slope_max_deg: float) -> np.ndarray:
    """cells where a surface model should see the ground: little canopy, gentle slope, no water."""
    return (canopy <= canopy_max_m) & (slope <= slope_max_deg) & ~water


def block_stats(fx: np.ndarray, fy: np.ndarray, values: dict[str, np.ndarray], shape: tuple[int, int]):
    """average package cells into the reference cells they fall in.

    fx, fy: each package cell's position in reference pixels. values: name -> per-cell array.
    returns (count per reference cell, name -> mean per reference cell, nan where empty).
    """
    rows, cols = shape
    c = np.floor(fx).astype(np.int64)
    r = np.floor(fy).astype(np.int64)
    inside = (c >= 0) & (c < cols) & (r >= 0) & (r < rows)
    idx = (r * cols + c)[inside]
    n = np.bincount(idx, minlength=rows * cols).astype(np.float64)
    means = {}
    for k, v in values.items():
        s = np.bincount(idx, weights=v[inside].astype(np.float64), minlength=rows * cols)
        means[k] = np.where(n > 0, s / np.where(n > 0, n, 1), np.nan).reshape(shape)
    return n.reshape(shape), means


def compared_cells(count: np.ndarray, open_share: np.ndarray, full_count: float, cover_min: float,
                   open_share_min: float) -> np.ndarray:
    """reference cells to compare: wholly inside the site (a full cell's worth of package cells) and
    almost all open ground."""
    return (count >= cover_min * full_count) & (open_share >= open_share_min)


def difference_stats(ref: np.ndarray, pkg: np.ndarray, datum_gap_m: float) -> dict:
    """ref - pkg over the compared cells, before and after the expected datum gap is taken off."""
    d = ref.astype(np.float64) - pkg.astype(np.float64)
    resid = d - datum_gap_m
    n = int(d.size)
    if not n:
        return {"cells": 0, "bias_m": None, "residual_bias_m": None, "rmse_m": None, "std_m": None}
    return {
        "cells": n,
        "bias_m": float(d.mean()),
        "residual_bias_m": float(resid.mean()),
        "rmse_m": float(np.sqrt((resid * resid).mean())),
        "std_m": float(d.std()),
    }


def sample_bilinear(grid: np.ndarray, px: np.ndarray, py: np.ndarray) -> np.ndarray:
    """grid values at positions in pixel units (centres at +0.5), bilinear, nan outside the centres."""
    x = px - 0.5
    y = py - 0.5
    rows, cols = grid.shape
    ok = (x >= 0) & (x <= cols - 1) & (y >= 0) & (y <= rows - 1)
    # the last centre row and column take the block before them, at fraction 1
    c = np.clip(np.floor(x), 0, max(cols - 2, 0)).astype(np.int64)
    r = np.clip(np.floor(y), 0, max(rows - 2, 0)).astype(np.int64)
    out = np.full(px.shape, np.nan)
    c, r, x, y = c[ok], r[ok], x[ok], y[ok]
    fx, fy = x - c, y - r
    g = grid.astype(np.float64)
    top = g[r, c] * (1 - fx) + g[r, c + 1] * fx
    bottom = g[r + 1, c] * (1 - fx) + g[r + 1, c + 1] * fx
    out[ok] = top * (1 - fy) + bottom * fy
    return out


def best_offset(ref: np.ndarray, cx: np.ndarray, cy: np.ndarray, pkg: np.ndarray, search_cells: float,
                step_cells: float) -> dict:
    """the shift (in reference pixels) that lines the reference up best with the package's cell means.

    the reference is sampled at each compared cell's centre plus the shift, and the measure is the
    spread (std) of ref - pkg, so a vertical offset does not pull the shift. a best shift of (+1, 0)
    means the reference's content sits one pixel east of the package's, so the package sits one pixel
    west of the reference.

    rise_m is how much the spread grows from the best shift to the ring one pixel away: on flat ground
    nothing changes when the grids slide, and a shift found there means nothing.
    """
    steps = np.arange(-search_cells, search_cells + step_cells / 2, step_cells)
    best = (np.inf, 0.0, 0.0)
    spread = {}
    for sy in steps:
        for sx in steps:
            v = sample_bilinear(ref, cx + sx, cy + sy)
            if np.isnan(v).any():
                spread = {}  # the search runs off the reference window, so no shift is trusted
                break
            s = float(np.std(v - pkg))
            spread[(round(sx, 6), round(sy, 6))] = s
            if s < best[0]:
                best = (s, float(sx), float(sy))
        else:
            continue
        break
    if not spread:
        return {"dx_cells": None, "dy_cells": None, "std_best_m": None, "std_zero_m": None, "rise_m": None,
                "on_search_edge": None}
    s_best, bx, by = best
    ring = [spread.get((round(bx + dx, 6), round(by + dy, 6)))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    ring = [s for s in ring if s is not None]
    edge = abs(abs(bx) - search_cells) < step_cells / 2 or abs(abs(by) - search_cells) < step_cells / 2
    return {
        "dx_cells": bx,
        "dy_cells": by,
        "std_best_m": s_best,
        "std_zero_m": spread.get((0.0, 0.0)),
        "rise_m": float(np.mean(ring) - s_best) if ring else None,
        "on_search_edge": bool(edge),
    }
