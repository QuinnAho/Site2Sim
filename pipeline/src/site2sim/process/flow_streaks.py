"""the streak measure: how much a flow field varies across the slope, where it should be smooth.

water on an even hillside makes a field that changes along the fall line and not across it. a single flow
direction (d8) puts its paths side by side, so the field jumps from one path to the next across the slope.
the measure is the mean absolute second difference of the field one cell either way across the slope
(bilinear reads, so any aspect works), in the field's own units, over the cells steeper than a limit.
for the log of the flow accumulation the unit is nepers. the along-slope figure is the same read down the
slope, and share is cross over cross plus along: 0.5 for a field with no direction, 1 for pure streaks.
pure.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import ndimage

from site2sim.process.moisture import gradients


@dataclass(frozen=True)
class Streaks:
    cross: float
    along: float
    cells: int

    @property
    def share(self) -> float:
        total = self.cross + self.along
        return self.cross / total if total > 0 else 0.0


def _second_diff(f: np.ndarray, du: np.ndarray, dv: np.ndarray) -> np.ndarray:
    """f one cell forward plus one cell back along (du, dv) (rows, cols), less twice f."""
    rr, cc = np.meshgrid(np.arange(f.shape[0], dtype=np.float64), np.arange(f.shape[1], dtype=np.float64),
                         indexing="ij")
    fwd = ndimage.map_coordinates(f, [rr + du, cc + dv], order=1, mode="nearest")
    back = ndimage.map_coordinates(f, [rr - du, cc - dv], order=1, mode="nearest")
    return fwd + back - 2 * f


def measure(field: np.ndarray, z: np.ndarray, cell_m: float, min_slope_deg: float = 5.0) -> Streaks:
    """the cross and along roughness of field over the cells of z steeper than min_slope_deg."""
    f = field.astype(np.float64)
    dx, dy = gradients(z, cell_m)
    mag = np.hypot(dx, dy)
    keep = np.degrees(np.arctan(mag)) >= min_slope_deg
    safe = np.where(mag > 0, mag, 1.0)
    # the fall line as a (row, col) step: east is +col, north is -row, the ground falls against the grade
    fall_r, fall_c = dy / safe, -dx / safe
    along = _second_diff(f, fall_r, fall_c)
    cross = _second_diff(f, fall_c, -fall_r)
    n = int(keep.sum())
    if n == 0:
        return Streaks(0.0, 0.0, 0)
    return Streaks(float(np.abs(cross[keep]).mean()), float(np.abs(along[keep]).mean()), n)


def kink_ratio(fine: np.ndarray, k: int) -> float:
    """the blocks: the mean absolute second difference along the columns at the fine cells next to a coarse
    cell centre, over the mean at every other column. a piecewise bilinear field bends only at the centres
    (a large ratio), a field made with no centre in mind reads about 1. k is even."""
    d2 = np.abs(fine[:, 2:] - 2 * fine[:, 1:-1] + fine[:, :-2])  # at fine columns 1 .. n - 2
    col = np.arange(1, fine.shape[1] - 1)
    near = (col % k == k // 2 - 1) | (col % k == k // 2)
    return float(d2[:, near].mean() / max(d2[:, ~near].mean(), 1e-12))
