"""wet score: 0 to 1 from the moisture index, raised inside a stream zone.

the index (0 to 100) over 100, then WET_STREAM_BOOST added within WET_STREAM_BUFFER_M of a mapped
flowline or waterbody, capped at 1. the zone comes from the package's own vector files, so it is an
extra input beside the layers. pure.
"""

from __future__ import annotations

import numpy as np

from site2sim.process import score_tuning as S
from site2sim.process.ribbons import polygon_mask
from site2sim.process.site_grid import DerivedRule

NAME = "score_wet"
VERSION = 1
VECTOR_IDS = ("flowlines", "waterbodies")  # the vector files the zone is made from

RULE = DerivedRule(
    layer="wet",
    inputs=("moisture",),
    dtype="float32",
    units="score 0 to 1, higher is wetter",
    method=f"the moisture index over 100, plus {S.WET_STREAM_BOOST} within {S.WET_STREAM_BUFFER_M} m of a "
           "mapped flowline or waterbody (the vector files hydrography wrote), capped at 1. starting "
           "values, none sourced for the site",
)


def stream_zone(geoms: list, shape: tuple[int, int], transform,
                buffer_m: float = S.WET_STREAM_BUFFER_M) -> np.ndarray:
    """the cells whose centre is within buffer_m of any of the geometries."""
    polys = [g.buffer(buffer_m) for g in geoms if g is not None and not g.is_empty]
    return polygon_mask(polys, shape, transform)


def wet_score(imi: np.ndarray, zone: np.ndarray | None) -> np.ndarray:
    w = np.clip(imi.astype(np.float64) / 100.0, 0.0, 1.0)
    if zone is not None:
        w = np.where(zone, np.minimum(w + S.WET_STREAM_BOOST, 1.0), w)
    return w.astype(np.float32)


def derive(inputs: dict[str, np.ndarray], pitch_m: float, zone: np.ndarray | None = None) -> np.ndarray:
    return wet_score(inputs["moisture"], zone)
