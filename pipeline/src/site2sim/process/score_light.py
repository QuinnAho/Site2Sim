"""light score: gap, edge or closed, from the canopy height. codes 0 gap, 1 edge, 2 closed.

a gap is canopy under MIN_TREE_M. an edge is a closed cell within LIGHT_EDGE_M of a gap. no gap at all
means every cell is closed. pure.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

from site2sim.process import score_tuning as S
from site2sim.process import tree_tuning as T
from site2sim.process.site_grid import DerivedRule

NAME = "score_light"
VERSION = 1
GAP, EDGE, CLOSED = 0, 1, 2

RULE = DerivedRule(
    layer="light",
    inputs=("canopy",),
    dtype="uint8",
    units="class: 0 gap, 1 edge, 2 closed",
    method=f"from the canopy height: gap is under {T.MIN_TREE_M} m, edge is a closed cell within "
           f"{S.LIGHT_EDGE_M} m of a gap, the rest closed. starting values, none sourced for the site",
)


def light_classes(canopy: np.ndarray, pitch_m: float, edge_m: float = S.LIGHT_EDGE_M,
                  min_tree_m: float = T.MIN_TREE_M) -> np.ndarray:
    gap = canopy < min_tree_m
    out = np.full(canopy.shape, CLOSED, np.uint8)
    if gap.any():
        dist = ndimage.distance_transform_edt(~gap) * pitch_m
        out[dist <= edge_m] = EDGE
    out[gap] = GAP
    return out


def derive(inputs: dict[str, np.ndarray], pitch_m: float) -> np.ndarray:
    return light_classes(inputs["canopy"], pitch_m)
