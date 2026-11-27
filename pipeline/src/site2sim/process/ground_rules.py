"""ground rule set 1: rules only, from canopy, imagery, slope and the mapped vectors. pure functions.

each surface gets a coverage score in 0 .. 1 per cell. the scores are then stacked in priority
order (asphalt, gravel, water, rock, then the natural split), so the weights of a cell always sum
to 1: a surface higher in the stack takes its share first, and the rest goes down. a second rule
set is a new file beside this one with the same `weights` signature.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import ndimage

from site2sim.process import ground_tuning as G

NAME = "ground_rules"
VERSION = 1
METHOD = (
    "rules only: ribbons of the mapped roads and car parks first, then flat open ground the imagery or the "
    "mapped water confirms, then very steep ground, then canopy, green and bare ground share the rest"
)


def ramp(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """0 at lo, 1 at hi, linear between. hi below lo gives a falling ramp."""
    t = (np.asarray(x, dtype=np.float32) - np.float32(lo)) / np.float32(hi - lo)
    return np.clip(t, 0.0, 1.0).astype(np.float32)


def index(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """(a - b) / (a + b) as float32, 0 where both are 0."""
    a = a.astype(np.float32)
    b = b.astype(np.float32)
    s = a + b
    return np.where(s > 0, (a - b) / np.where(s > 0, s, 1), 0).astype(np.float32)


def soften(a: np.ndarray, sigma_cells: float) -> np.ndarray:
    return ndimage.gaussian_filter(a, sigma_cells, mode="nearest").astype(np.float32) if sigma_cells else a


@dataclass
class GroundInputs:
    canopy: np.ndarray  # metres
    slope: np.ndarray  # degrees
    red: np.ndarray
    green: np.ndarray
    nir: np.ndarray
    asphalt: np.ndarray  # ribbon and car park coverage, 0 .. 1
    gravel: np.ndarray
    water_map: np.ndarray  # how close the mapped water is, 0 .. 1


def scores(i: GroundInputs) -> dict[str, np.ndarray]:
    """one coverage score per surface and cell, before the stacking."""
    open_ = ramp(i.canopy, *G.WATER_OPEN_CANOPY_RAMP_M)
    flat = ramp(i.slope, *G.FLAT_RAMP_DEG)
    seen = ramp(index(i.green, i.nir), *G.WATER_NDWI_RAMP)
    return {
        "asphalt": i.asphalt,
        # the stack puts asphalt first, so a paved road over a track stays paved
        "gravel": i.gravel,
        "water_bed": flat * open_ * np.maximum(seen, i.water_map),
        "rock": ramp(i.slope, *G.ROCK_SLOPE_RAMP_DEG),
        "forest": soften(ramp(i.canopy, *G.CANOPY_RAMP_M), G.SOFTEN_SIGMA_CELLS),
        "green": soften(ramp(index(i.nir, i.red), *G.GREEN_NDVI_RAMP), G.SOFTEN_SIGMA_CELLS),
    }


def stack(s: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """the priority stack: each surface takes its score of what is left. sums to 1 per cell."""
    left = np.ones_like(s["rock"])
    w = {}
    for name in ("asphalt", "gravel", "water_bed", "rock"):
        w[name] = s[name] * left
        left = left - w[name]
    w["forest_floor"] = left * s["forest"]
    rest = left - w["forest_floor"]
    w["grass"] = rest * s["green"]
    w["bare_soil"] = rest - w["grass"]
    return {n: np.clip(w[n], 0.0, 1.0) for n in G.NAMES}


def weights(i: GroundInputs) -> np.ndarray:
    """(surfaces, rows, cols) float32 in table order, summing to 1 in every cell."""
    w = stack(scores(i))
    return np.stack([w[n] for n in G.NAMES]).astype(np.float32)
