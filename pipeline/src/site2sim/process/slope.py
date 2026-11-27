"""slope layer: degrees from the height layer, the first layer made from layers instead of a raw window.

horn's 3 x 3 rule, the one gdaldem and most gis tools use: each gradient is a weighted difference
across the cell's neighbours, so one noisy height does not spike the slope.
"""

from __future__ import annotations

import numpy as np

from site2sim.process.site_grid import DerivedRule

NAME = "slope"
VERSION = 1

RULE = DerivedRule(
    layer="slope",
    inputs=("height",),
    dtype="float32",
    units="degree",
    method="horn 3 x 3 gradient of the height layer, edges extended linearly",
)


def slope_deg(h: np.ndarray, pitch_m: float) -> np.ndarray:
    """slope in degrees of a north-up grid with square cells of pitch_m.

    the edge is padded by odd reflection (2 * edge - inner), which extends a plane exactly, so the
    outer cells read the same slope as their neighbours instead of half of it.
    """
    p = np.pad(h.astype(np.float64), 1, mode="reflect", reflect_type="odd")
    a, b, c = p[:-2, :-2], p[:-2, 1:-1], p[:-2, 2:]
    d, f = p[1:-1, :-2], p[1:-1, 2:]
    g, hh, i = p[2:, :-2], p[2:, 1:-1], p[2:, 2:]
    dzdx = ((c + 2 * f + i) - (a + 2 * d + g)) / (8 * pitch_m)
    dzdy = ((g + 2 * hh + i) - (a + 2 * b + c)) / (8 * pitch_m)
    return np.degrees(np.arctan(np.hypot(dzdx, dzdy)))


def derive(inputs: dict[str, np.ndarray], pitch_m: float) -> np.ndarray:
    return slope_deg(inputs["height"], pitch_m).astype(RULE.dtype)
