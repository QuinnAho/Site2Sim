"""world anchor: sites that name one anchor share its frame and one vertex lattice, so their levels tile.

the frame is the transverse mercator at scale 1 on the anchor. a site's centre is projected into it and
its grid's first vertex snaps to a whole number of pitches from the anchor, so every site with that
anchor and pitch has its vertices on the points (i * pitch, j * pitch). pure.
"""

from __future__ import annotations

import math

# engine fact: EngineDefines.h:41-42 and :53-56 in ue 5.9, with UE_USE_UE4_WORLD_MAX 0 (:46) WORLD_MAX is
# UE_LARGE_WORLD_MAX, 8796093022208 cm across, and HALF_WORLD_MAX is half of it, from the origin
ENGINE_HALF_WORLD_MAX_CM = 8796093022208.0 * 0.5


def snap_first_vertex(centre_e: float, centre_n: float, vertices: int, pitch_m: float) -> tuple[float, float]:
    """(east, north) of the first vertex of a grid of `vertices` per axis around the centre, moved to the
    nearest lattice point. the grid's centre moves by under half a pitch per axis."""
    if vertices < 2 or pitch_m <= 0:
        raise ValueError("a grid needs at least 2 vertices and a positive pitch")
    half = (vertices - 1) / 2 * pitch_m
    # whole pitches times the pitch, so two sites compute bit-equal vertices for one lattice point
    return round((centre_e - half) / pitch_m) * pitch_m, round((centre_n + half) / pitch_m) * pitch_m


def grid_centre(first_e: float, first_n: float, vertices: int, pitch_m: float) -> tuple[float, float]:
    """the middle of the grid whose first vertex is given: the site's offset from the anchor."""
    half = (vertices - 1) / 2 * pitch_m
    return first_e + half, first_n - half


def far_corner_m(centre_e: float, centre_n: float, half_m: float) -> float:
    """distance from the anchor to the grid's farthest corner, in frame metres."""
    return math.hypot(abs(centre_e) + half_m, abs(centre_n) + half_m)


def pitches_off_lattice(x: float, pitch_m: float) -> float:
    """how far x is from the nearest whole number of pitches, in pitches."""
    k = x / pitch_m
    return abs(k - round(k))
