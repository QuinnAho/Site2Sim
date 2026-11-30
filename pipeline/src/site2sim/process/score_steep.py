"""steep score: flat, slope, talus or cliff from the 1 m slope in degrees. codes 0 to 3.

talus is 25 to 40 degrees, cliff is over 40, flat is under STEEP_FLAT_MAX_DEG. roughness is not built.
pure.
"""

from __future__ import annotations

import numpy as np

from site2sim.process import score_tuning as S
from site2sim.process.site_grid import DerivedRule

NAME = "score_steep"
VERSION = 1
FLAT, SLOPE, TALUS, CLIFF = 0, 1, 2, 3

RULE = DerivedRule(
    layer="steep",
    inputs=("slope",),
    dtype="uint8",
    units="class: 0 flat, 1 slope, 2 talus, 3 cliff",
    method=f"from the 1 m terrain slope: flat under {S.STEEP_FLAT_MAX_DEG} degrees, talus from "
           f"{S.STEEP_TALUS_MIN_DEG} to {S.STEEP_CLIFF_MIN_DEG}, cliff over {S.STEEP_CLIFF_MIN_DEG}, slope "
           "between. starting values, none sourced for the site",
)


def steep_classes(slope_deg: np.ndarray) -> np.ndarray:
    out = np.full(slope_deg.shape, SLOPE, np.uint8)
    out[slope_deg < S.STEEP_FLAT_MAX_DEG] = FLAT
    out[slope_deg >= S.STEEP_TALUS_MIN_DEG] = TALUS
    out[slope_deg > S.STEEP_CLIFF_MIN_DEG] = CLIFF
    return out


def derive(inputs: dict[str, np.ndarray], pitch_m: float) -> np.ndarray:
    return steep_classes(inputs["slope"])
