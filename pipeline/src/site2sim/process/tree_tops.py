"""tree finder 1: tops as local maxima of the smoothed canopy, the window growing with height. pure.

the canopy source is whole metres, so a crown often tops out in a flat of equal cells. every cell of
a flat passes the maximum test, so a flat is collapsed to the one cell nearest its middle.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage, spatial

from site2sim.process import tree_tuning as T

NAME = "canopy_maxima"
VERSION = 1


def disk(r: int) -> np.ndarray:
    y, x = np.mgrid[-r : r + 1, -r : r + 1]
    return (x * x + y * y) <= r * r


def window_cells(h: np.ndarray, pitch_m: float) -> np.ndarray:
    m = np.clip(T.WINDOW_PER_HEIGHT * h, T.WINDOW_MIN_M, T.WINDOW_MAX_M)
    return np.maximum(1, np.rint(m / pitch_m)).astype(np.int64)


def collapse_flats(cand: np.ndarray) -> np.ndarray:
    """flat indices of one cell per 8-connected group of candidates: the one nearest the group's middle,
    the first in raster order on a tie."""
    lab, n = ndimage.label(cand, structure=np.ones((3, 3), bool))
    idx = np.flatnonzero(cand)
    if not n:
        return idx
    comp = lab.ravel()[idx]
    r, c = np.divmod(idx, cand.shape[1])
    count = np.bincount(comp, minlength=n + 1)
    mr = np.bincount(comp, r, minlength=n + 1) / np.maximum(count, 1)
    mc = np.bincount(comp, c, minlength=n + 1) / np.maximum(count, 1)
    d2 = (r - mr[comp]) ** 2 + (c - mc[comp]) ** 2
    order = np.lexsort((idx, d2, comp))
    first = np.r_[True, comp[order][1:] != comp[order][:-1]]
    return np.sort(idx[order][first])


def thin(rc: np.ndarray, h: np.ndarray, spacing_cells: float) -> np.ndarray:
    """keep-mask so no two points are closer than spacing: of a close pair the lower one goes, the later
    one on a tie."""
    keep = np.ones(len(rc), bool)
    if len(rc) < 2:
        return keep
    pairs = spatial.cKDTree(rc).query_pairs(spacing_cells - 1e-9, output_type="ndarray")
    for i, j in sorted(map(tuple, pairs)):
        if keep[i] and keep[j]:
            lose = j if (h[i], -i) >= (h[j], -j) else i
            keep[lose] = False
    return keep


def find_tops(canopy: np.ndarray, pitch_m: float) -> np.ndarray:
    """flat indices of the tree tops, in raster order."""
    s = ndimage.gaussian_filter(canopy.astype(np.float32), T.SMOOTH_SIGMA_CELLS / pitch_m, mode="nearest")
    win = window_cells(s, pitch_m)
    cand = np.zeros(canopy.shape, bool)
    for r in np.unique(win):
        cand |= (win == r) & (s == ndimage.maximum_filter(s, footprint=disk(int(r)), mode="nearest"))
    cand &= canopy >= T.MIN_TREE_M
    idx = collapse_flats(cand)
    rc = np.column_stack(np.divmod(idx, canopy.shape[1]))
    keep = thin(rc, canopy.ravel()[idx].astype(np.float64), T.MIN_SPACING_M / pitch_m)
    return idx[keep]


def crowns(xy: np.ndarray, h: np.ndarray, among: np.ndarray) -> np.ndarray:
    """crown radius in metres: a share of the height, capped by a share of the distance to the nearest
    other tree in `among` (which may hold the points themselves), clipped."""
    if not len(xy):
        return np.zeros(0)
    d, _ = spatial.cKDTree(among).query(xy, k=2)
    # a point that is itself in `among` finds itself first at distance 0
    nn = np.where(d[:, 0] == 0, d[:, 1], d[:, 0])
    r = np.minimum(T.CROWN_PER_HEIGHT * h, T.CROWN_NN_SHARE * nn)
    return np.clip(r, T.CROWN_MIN_M, T.CROWN_MAX_M)
