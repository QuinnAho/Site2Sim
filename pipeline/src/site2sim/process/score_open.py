"""open ground score: grass, bare or rock from the aerial image NDVI, only where the canopy is a gap.
codes 1 grass, 2 bare, 3 rock, 4 water, and 0 for no data (every cell that is not a gap).

water has a low NDVI too, so without its own code every pond would read as rock. a gap cell the ground
step calls water_bed (the package's one truth for water, mapped or seen) is code 4. the layer is built
after the ground step for that reason (AFTER_GROUND).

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
NODATA, GRASS, BARE, ROCK, WATER = S.OPEN_NODATA, 1, 2, 3, 4
AFTER_GROUND = True  # needs the ground step's water, so process builds it once that is done

RULE = DerivedRule(
    layer="open_ground",
    inputs=("imagery", "canopy"),
    dtype="uint8",
    units=f"class: 1 grass, 2 bare, 3 rock, 4 water, {S.OPEN_NODATA} no data (not a gap)",
    method=f"NDVI of the aerial image on gap cells (canopy under {T.MIN_TREE_M} m): under "
           f"{S.OPEN_NDVI_ROCK_MAX} rock, under {S.OPEN_NDVI_GRASS_MIN} bare, else grass, but a cell "
           f"the ground step calls water is water. every other cell "
           f"is {S.OPEN_NODATA}. starting values, none sourced for the site",
)


def ndvi(red: np.ndarray, nir: np.ndarray) -> np.ndarray:
    r, n = red.astype(np.float64), nir.astype(np.float64)
    tot = n + r
    return np.where(tot > 0, (n - r) / np.where(tot > 0, tot, 1.0), 0.0)


def open_classes(imagery: np.ndarray, canopy: np.ndarray, water: np.ndarray | None = None) -> np.ndarray:
    """imagery is (4, rows, cols) red, green, blue, nir. water is a bool mask of water cells, or None."""
    v = ndvi(imagery[0], imagery[3])
    out = np.full(canopy.shape, GRASS, np.uint8)
    out[v < S.OPEN_NDVI_GRASS_MIN] = BARE
    out[v < S.OPEN_NDVI_ROCK_MAX] = ROCK
    if water is not None:
        out[water] = WATER
    out[canopy >= T.MIN_TREE_M] = NODATA
    return out


def derive(inputs: dict[str, np.ndarray], pitch_m: float, water: np.ndarray | None = None) -> np.ndarray:
    return open_classes(inputs["imagery"], inputs["canopy"], water)
