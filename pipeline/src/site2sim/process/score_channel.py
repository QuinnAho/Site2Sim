"""channel: 0 to 1, where water really runs on the measured terrain, kept near the mapped streams.

the height is block-meaned to CHANNEL_CELL_M, shallow sinks are filled and flow is accumulated with the
moisture module's multiple flow direction (nothing new in the routing). a cell whose catchment is at least
CHANNEL_AREA_HA is channel. the score is 1 on a channel cell and falls straight to 0 over CHANNEL_FALLOFF_M.
it is then held to 0 outside CHANNEL_BOUND_M of a mapped flowline or waterbody, so no stream is invented.
pure.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

from site2sim.process import nature_tuning as N
from site2sim.process import score_tuning as S
from site2sim.process.moisture import (
    block_mean,
    fill_shallow_sinks,
    mfd_accumulation,
    upsample_nearest,
)
from site2sim.process.ribbons import polygon_mask
from site2sim.process.site_grid import DerivedRule

NAME = "score_channel"
VERSION = 1
VECTOR_IDS = ("flowlines", "waterbodies")  # the vector files the bound is made from

RULE = DerivedRule(
    layer="channel",
    inputs=("height",),
    dtype="float32",
    units="score 0 to 1, 1 on a channel cell",
    method=f"multiple flow direction (the moisture module's) on a {S.CHANNEL_CELL_M} m grid, a cell is "
           f"channel from {S.CHANNEL_AREA_HA} ha of catchment, 1 falling to 0 over {S.CHANNEL_FALLOFF_M} m, "
           f"0 beyond {S.CHANNEL_BOUND_M} m of a mapped flowline or waterbody. starting values, none "
           "sourced for the site",
)


def stream_zone(geoms: list, shape: tuple[int, int], transform,
                buffer_m: float = S.CHANNEL_BOUND_M) -> np.ndarray:
    polys = [g.buffer(buffer_m) for g in geoms if g is not None and not g.is_empty]
    return polygon_mask(polys, shape, transform)


def channel_cells(z: np.ndarray, cell_m: float, area_ha: float = S.CHANNEL_AREA_HA) -> np.ndarray:
    """the cells of a grid (cell_m a side) whose catchment is at least area_ha."""
    s = fill_shallow_sinks(z, N.N2_SINK_MAX_M, N.N2_FLAT_EPS_M)
    acc = mfd_accumulation(s, cell_m, N.N2_FLOW_EXPONENT)
    return acc * cell_m * cell_m >= area_ha * 10_000.0


def falloff(cells: np.ndarray, pitch_m: float, falloff_m: float = S.CHANNEL_FALLOFF_M) -> np.ndarray:
    """1 on the cells, falling straight to 0 at falloff_m from the nearest one."""
    if not cells.any():
        return np.zeros(cells.shape, np.float64)
    d = ndimage.distance_transform_edt(~cells, sampling=pitch_m)
    return np.clip(1.0 - d / falloff_m, 0.0, 1.0)


def channel(height: np.ndarray, pitch_m: float, zone: np.ndarray | None) -> np.ndarray:
    k = max(1, int(round(S.CHANNEL_CELL_M / pitch_m)))
    coarse = channel_cells(block_mean(height, k), k * pitch_m)
    fine = upsample_nearest(coarse, height.shape, k)
    score = falloff(fine, pitch_m)
    if zone is None:
        return np.zeros(height.shape, np.float32)
    return np.where(zone, score, 0.0).astype(np.float32)


def derive(inputs: dict[str, np.ndarray], pitch_m: float, zone: np.ndarray | None = None) -> np.ndarray:
    return channel(inputs["height"], pitch_m, zone)
