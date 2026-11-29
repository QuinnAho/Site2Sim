"""the placement rules for a tree: which variant, how it is turned, how big, and where its base sits.

pure functions on arrays, seeded by the request's seed and the tree's id. the engine step only places what
these decide (lane 2e). numbers are in tree_tuning, the assets in tree_assets.

  variant  the variants whose scale would be inside SCALE_MIN to SCALE_MAX are the candidates, and one is
           drawn. with none, the variant whose scale is nearest 1, measured as a ratio
  scale    the row's height over the variant's bounds height, exact, never clamped
  yaw      uniform, 0 to 360 degrees
  base     the lowest ground over the trunk's footprint (a circle of TRUNK_RADIUS_M times the scale, read at
           its centre and CIRCLE_POINTS points round it, on the landscape's triangles), minus SINK_CM, and
           never more than BASE_CLAMP_CM under the ground at the centre (a cliff edge)
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from site2sim.process import tree_assets as A
from site2sim.process import tree_tuning as T


def draws(seed: int, n: int) -> tuple[np.ndarray, np.ndarray]:
    """n variant draws in [0, 1) and n yaws in [0, 360) degrees. tree i always gets draw i of its own stream,
    whatever the count, so a table that grows keeps the trees it had."""
    u = np.random.default_rng([seed, T.STREAM_PLACE]).random((n, 2))
    return u[:, 0], u[:, 1] * 360.0


def choose_variant(height_m: np.ndarray, bounds_m: np.ndarray, u: np.ndarray) -> np.ndarray:
    """the index into bounds_m for each tree. u is each tree's draw in [0, 1)."""
    ratio = np.asarray(height_m, np.float64)[:, None] / np.asarray(bounds_m, np.float64)[None, :]
    cand = (ratio >= T.SCALE_MIN) & (ratio <= T.SCALE_MAX)
    count = cand.sum(axis=1)
    pick = np.minimum((u * count).astype(np.int64), np.maximum(count - 1, 0)) + 1
    drawn = np.argmax(cand & (np.cumsum(cand, axis=1) == pick[:, None]), axis=1)
    nearest = np.argmin(np.abs(np.log(ratio)), axis=1)
    return np.where(count > 0, drawn, nearest)


def triangles_clamped(data: np.ndarray, tr, east, north) -> np.ndarray:
    """grid data (pixel-is-area, affine tr) read at site metres on the surface the landscape draws: each cell
    between four pixel centres is two flat triangles split on the diagonal from its north-west corner to its
    south-east one. measured in lane 2e: the engine's straight-down trace at 47,870 trees matched this to
    0.11 cm, a bilinear read missed by up to 35 cm on cliffs and the other diagonal by up to 1 m.
    a place past the outer centres reads the nearest edge, so a tree at the site's edge still has a ground."""
    rows, cols = data.shape
    fc = np.clip((np.asarray(east, np.float64) - tr.c) / tr.a - 0.5, 0.0, cols - 1.0)
    fr = np.clip((np.asarray(north, np.float64) - tr.f) / tr.e - 0.5, 0.0, rows - 1.0)
    c0 = np.minimum(np.floor(fc).astype(np.int64), cols - 2)
    r0 = np.minimum(np.floor(fr).astype(np.int64), rows - 2)
    tc, tr_ = fc - c0, fr - r0
    nw, ne, sw, se = data[r0, c0], data[r0, c0 + 1], data[r0 + 1, c0], data[r0 + 1, c0 + 1]
    return np.where(tc >= tr_, nw + tc * (ne - nw) + tr_ * (se - ne), nw + tr_ * (sw - nw) + tc * (se - sw))


def base_height_m(ground_at: Callable, east: np.ndarray, north: np.ndarray, scale: np.ndarray) -> np.ndarray:
    """the base of each tree in metres: the lowest ground at its centre and round its footprint, less the
    sink. ground_at(east, north) gives the ground in metres."""
    east, north = np.asarray(east, np.float64), np.asarray(north, np.float64)
    low = np.asarray(ground_at(east, north), np.float64)
    radius = T.TRUNK_RADIUS_M * np.asarray(scale, np.float64)
    for k in range(T.CIRCLE_POINTS):
        a = 2.0 * np.pi * k / T.CIRCLE_POINTS
        low = np.minimum(low, ground_at(east + radius * np.cos(a), north + radius * np.sin(a)))
    centre = np.asarray(ground_at(east, north), np.float64)
    return np.maximum(low - T.SINK_CM / 100.0, centre - T.BASE_CLAMP_CM / 100.0)


@dataclass
class Placement:
    variant: np.ndarray  # variant names, one per tree
    yaw_deg: np.ndarray
    scale: np.ndarray
    base_m: np.ndarray


def place(height_m, species: list[str], east, north, seed: int, ground_at: Callable,
          species_asset: dict | None = None, assets: dict | None = None) -> Placement:
    """variant, yaw, scale and base for every tree, row i being tree id i."""
    species_asset = A.SPECIES_ASSET if species_asset is None else species_asset
    assets = A.ASSETS if assets is None else assets
    height_m = np.asarray(height_m, np.float64)
    n = len(height_m)
    u, yaw = draws(seed, n)
    names = np.empty(n, dtype=object)
    scale = np.zeros(n)
    which = np.array([species_asset[s] for s in species], dtype=object) if n else np.empty(0, object)
    for asset, row in assets.items():
        m = which == asset
        if not m.any():
            continue
        keys = list(row["variants"])
        bounds = np.array([row["variants"][k][1] for k in keys])
        idx = choose_variant(height_m[m], bounds, u[m])
        names[m] = np.array(keys, dtype=object)[idx]
        scale[m] = height_m[m] / bounds[idx]
    base = base_height_m(ground_at, east, north, scale) if n else np.zeros(0)
    return Placement(names, yaw, scale, base)
