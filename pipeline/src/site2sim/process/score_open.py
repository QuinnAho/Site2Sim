"""open ground score: grass, bare or rock from the aerial image NDVI, only where the canopy is a gap.
codes 1 grass, 2 bare, 3 rock, and 0 for no data (every cell that is not a gap).

NDVI is (nir - red) / (nir + red) on the 8 bit bands. under a closed canopy the image sees only the
crowns, so the floor there is left to the other scores. pure.
"""

from __future__ import annotations

import numpy as np

from site2sim.process import score_tuning as S
from site2sim.process import tree_tuning as T
from site2sim.process.site_grid import DerivedRule

NAME = "score_open"
VERSION = 1
NODATA, GRASS, BARE, ROCK = S.OPEN_NODATA, 1, 2, 3

RULE = DerivedRule(
    layer="open_ground",
    inputs=("imagery", "canopy"),
    dtype="uint8",
    units=f"class: 1 grass, 2 bare, 3 rock, {S.OPEN_NODATA} no data (not a gap)",
    method=f"NDVI of the aerial image on gap cells (canopy under {T.MIN_TREE_M} m): under "
           f"{S.OPEN_NDVI_ROCK_MAX} rock, under {S.OPEN_NDVI_GRASS_MIN} bare, else grass. every other cell "
           f"is {S.OPEN_NODATA}. starting values, none sourced for the site",
)


def ndvi(red: np.ndarray, nir: np.ndarray) -> np.ndarray:
    r, n = red.astype(np.float64), nir.astype(np.float64)
    tot = n + r
    return np.where(tot > 0, (n - r) / np.where(tot > 0, tot, 1.0), 0.0)


def open_classes(imagery: np.ndarray, canopy: np.ndarray) -> np.ndarray:
    """imagery is (4, rows, cols) red, green, blue, nir."""
    v = ndvi(imagery[0], imagery[3])
    out = np.full(canopy.shape, GRASS, np.uint8)
    out[v < S.OPEN_NDVI_GRASS_MIN] = BARE
    out[v < S.OPEN_NDVI_ROCK_MAX] = ROCK
    out[canopy >= T.MIN_TREE_M] = NODATA
    return out


def derive(inputs: dict[str, np.ndarray], pitch_m: float) -> np.ndarray:
    return open_classes(inputs["imagery"], inputs["canopy"])
