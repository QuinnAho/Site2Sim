"""tree fill 1: placed trees inside canopy, up to a target stand density per forest group. pure.

the canopy map resolves fewer tops than a stand has, so the gap is filled by random sequential
placement: candidate cells in a seeded order, each taken only if no tree stands within the fill
spacing. that gives blue noise, not a grid and not clumps. a placed tree is never on a blocked
cell (a ribbon, water, a building) and never taller than the canopy under it.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

from site2sim.process import tree_tuning as T
from site2sim.process.tree_tops import disk

NAME = "blue_noise_fill"
VERSION = 1


def quotas(group: np.ndarray, canopy_ok: np.ndarray, detected_idx: np.ndarray, pitch_m: float) -> dict:
    """per forest group: its canopy area in hectares, the target count, the detected count and the need."""
    ha_per_cell = pitch_m * pitch_m / 10_000
    codes, cells = np.unique(group[canopy_ok], return_counts=True)
    det = dict(zip(*np.unique(group.ravel()[detected_idx], return_counts=True), strict=True))
    out = {}
    for g, n in zip(codes.tolist(), cells.tolist(), strict=True):
        per_ha = T.TARGET_PER_HA.get(g, T.TARGET_PER_HA_DEFAULT)
        target = int(round(per_ha * n * ha_per_cell))
        d = int(det.get(g, 0))
        out[int(g)] = {"canopy_ha": n * ha_per_cell, "per_ha": per_ha, "target": target, "detected": d,
                       "need": max(0, target - d)}
    return out


def place(allowed: np.ndarray, group: np.ndarray, detected_idx: np.ndarray, need: dict[int, int],
          pitch_m: float, rng: np.random.Generator) -> np.ndarray:
    """flat indices of the filled trees' cells, in the order they were placed."""
    rows, cols = allowed.shape
    r = int(np.ceil(T.FILL_SPACING_M / pitch_m))
    fp = disk(r)
    seeds = np.zeros(allowed.shape, bool)
    seeds.ravel()[detected_idx] = True
    blocked = ndimage.binary_dilation(seeds, structure=fp) if len(detected_idx) else seeds
    left = {g: n for g, n in need.items() if n > 0}
    cand = np.flatnonzero(allowed & ~blocked & np.isin(group, list(left)))
    order = rng.permutation(cand)
    flat_b, flat_g = blocked.ravel(), group.ravel()
    out: list[int] = []
    for start in range(0, len(order), T.FILL_BATCH):
        if not left:
            break
        chunk = order[start : start + T.FILL_BATCH]
        for i in chunk[~flat_b[chunk]].tolist():
            g = int(flat_g[i])
            if flat_b[i] or g not in left:
                continue
            out.append(i)
            left[g] -= 1
            if not left[g]:
                del left[g]
            y, x = divmod(i, cols)
            y0, y1, x0, x1 = max(0, y - r), min(rows, y + r + 1), max(0, x - r), min(cols, x + r + 1)
            blocked[y0:y1, x0:x1] |= fp[y0 - y + r : y1 - y + r, x0 - x + r : x1 - x + r]
            if not left:
                break
    return np.asarray(out, dtype=np.int64)


def jitter(n: int, rng: np.random.Generator) -> np.ndarray:
    """(n, 2) east and north offsets from the cell centre, metres, under half a cell."""
    return rng.uniform(-T.FILL_JITTER_M, T.FILL_JITTER_M, size=(n, 2))


def heights(canopy_at: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """the canopy's height at each spot, lowered by up to FILL_HEIGHT_DROP_MAX of it, never raised."""
    return canopy_at * (1 - rng.uniform(0, T.FILL_HEIGHT_DROP_MAX, size=len(canopy_at)))
