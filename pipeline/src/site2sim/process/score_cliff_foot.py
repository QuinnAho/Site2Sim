"""cliff foot: 0 to 1, high on the ground just below a cliff and falling to 0 at CLIFF_FOOT_REACH_M.

for each cell the nearest cliff cell (steep code 3) is found with a distance transform. the cell scores
1 - distance / reach when it is lower than that cliff cell, else 0. so a cell above or beside the top of a
wall gets nothing, and a cliff cell itself gets 0 (it is not lower than itself). pure.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

from site2sim.process import score_tuning as S
from site2sim.process.score_steep import CLIFF
from site2sim.process.site_grid import DerivedRule

NAME = "score_cliff_foot"
VERSION = 1

RULE = DerivedRule(
    layer="cliff_foot",
    inputs=("steep", "height"),
    dtype="float32",
    units="score 0 to 1, 1 right under a cliff",
    method=f"1 minus the distance to the nearest cliff cell (steep class 3) over {S.CLIFF_FOOT_REACH_M} m, "
           "on cells lower than that cliff cell, else 0. starting value, from the recess caves note, "
           "not measured on the site",
)


def cliff_foot(steep: np.ndarray, height: np.ndarray, pitch_m: float,
               reach_m: float = S.CLIFF_FOOT_REACH_M) -> np.ndarray:
    cliff = steep == CLIFF
    out = np.zeros(steep.shape, np.float32)
    if not cliff.any():
        return out
    dist, idx = ndimage.distance_transform_edt(~cliff, sampling=pitch_m, return_indices=True)
    h = height.astype(np.float64)
    lower = h < h[idx[0], idx[1]]
    score = np.clip(1.0 - dist / reach_m, 0.0, 1.0)
    return np.where(lower, score, 0.0).astype(np.float32)


def derive(inputs: dict[str, np.ndarray], pitch_m: float) -> np.ndarray:
    return cliff_foot(inputs["steep"], inputs["height"], pitch_m)
