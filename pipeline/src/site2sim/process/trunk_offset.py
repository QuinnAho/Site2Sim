"""lane tp: the trunk offset. pure, numpy on the grids the tree table already reads.

a canopy tree the cliff rules left alone keeps its crown spot (east, north, where the canopy shows its top)
and its trunk's base stands off it:

  draw       the offset's length from a rayleigh of mean OFFSET_MEAN_M, capped at the crown radius and at
             height times tan(LEAN_MAX_DEG). its direction from a direction function picked by name: uniform,
             or downslope, a von mises round the downslope bearing whose concentration grows with the slope.
             the bearing is the crown's from the base, so the base sits upslope of the crown
  off road   a tree whose crown spot is on a blocked cell takes the nearest free cell in reach instead, at a
             spot drawn inside it. with none it stays and is counted
  landing    a base stands on a free cell, off its cell's centre, on a footing the cliff rule would take. a
             drawn base that does not halves its offset up to LAND_HALVINGS times, then the tree stays
  floor      two bases closer than FLOOR_M halve the offsets of their moved trees, up to FLOOR_PASSES passes,
             then the moved trees still too close stay

every draw is keyed by the tree's crown cell, so adding a tree never moves another's draw. the lean follows
from the move and the height (nature_cliffs.lean_of). numbers are in trunk_offset_tuning.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

import numpy as np
from scipy import spatial

from site2sim.process import nature_cliffs as cliffs
from site2sim.process import nature_tuning as N
from site2sim.process import tree_tuning as TT
from site2sim.process import trunk_offset_tuning as O

NAME = "trunk_offset"
VERSION = 1
SOURCE = ("docs/03 Tree Lean and Trunk Offset: the offset's mean from Getzin and Wiegand 2007 (two deciduous "
          "stands, 1.18 and 0.93 m, pointing downslope). the shape and the spread are design values")
# the rule column's values this rule adds, after nature_cliffs.RULES
RULES = ("trunk_offset", "trunk_off_road")
OFFSET, OFF_ROAD = len(cliffs.RULES), len(cliffs.RULES) + 1
# the uniforms' slots under a tree's key, so each part of the draw has its own
_LENGTH, _BEARING, _SPOT_E, _SPOT_N, _VM = 0, 1, 2, 3, 16


def enabled(on: bool | None = None) -> bool:
    """the switch: the argument if given, else S2S_TRUNK_OFFSET (1 or 0) if set, else the tuning's."""
    if on is not None:
        return bool(on)
    env = os.environ.get(O.ENV_ON)
    return O.TRUNK_OFFSET_ON if env is None else env.strip() == "1"


def direction_name(name: str | None = None) -> str:
    """the argument if given, else S2S_TRUNK_OFFSET_DIRECTION if set, else the tuning's. an unknown name
    fails with the names it knows."""
    out = name if name is not None else os.environ.get(O.ENV_DIRECTION, O.DIRECTION).strip()
    if out not in DIRECTIONS:
        raise ValueError(f"trunk offset direction {out!r} is not one of {sorted(DIRECTIONS)}")
    return out


# -- the seeded uniforms, one stream per tree ----------------------------------------------------------------

_M64 = np.uint64(0xFFFFFFFFFFFFFFFF)


def _mix(x: np.ndarray) -> np.ndarray:
    """splitmix64's finaliser, wrapping in uint64."""
    x = (x + np.uint64(0x9E3779B97F4A7C15)) & _M64
    x = ((x ^ (x >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)) & _M64
    x = ((x ^ (x >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)) & _M64
    return x ^ (x >> np.uint64(31))


def uniforms(seed: int, keys, slot: int) -> np.ndarray:
    """a uniform in [0, 1) per key, from the seed, the rule's stream, the key and the slot alone."""
    keys = np.asarray(keys, np.int64).astype(np.uint64)
    with np.errstate(over="ignore"):
        h = _mix(np.full(keys.shape, np.uint64(seed % 2**64)) ^ np.uint64(O.STREAM_TRUNK_OFFSET))
        h = _mix(h ^ keys)
        h = _mix(h ^ np.uint64(slot))
    return (h >> np.uint64(11)).astype(np.float64) * 2.0**-53


# -- the draw ------------------------------------------------------------------------------------------------

def rayleigh_sigma(mean: float) -> float:
    """the rayleigh's scale for a mean: mean = sigma sqrt(pi / 2)."""
    return mean / np.sqrt(np.pi / 2.0)


def offset_length(u, mean: float, reach) -> np.ndarray:
    """the rayleigh's inverse cdf at u, sigma sqrt(-2 ln(1 - u)), capped at reach."""
    r = rayleigh_sigma(mean) * np.sqrt(-2.0 * np.log1p(-np.asarray(u, np.float64)))
    return np.minimum(r, np.asarray(reach, np.float64))


def reach_of(height, crown) -> np.ndarray:
    """how far a base may stand off its crown spot: the crown radius, and height times tan of the lean cap."""
    cap = np.tan(np.radians(N.LEAN_MAX_DEG))
    return np.minimum(np.asarray(crown, np.float64), np.asarray(height, np.float64) * cap)


def kappa_of(slope_deg) -> np.ndarray:
    """the von mises concentration: KAPPA_AT_REF at REF_SLOPE_DEG, in proportion, capped at KAPPA_MAX."""
    s = np.maximum(np.asarray(slope_deg, np.float64), 0.0)
    return np.minimum(O.KAPPA_AT_REF * s / O.REF_SLOPE_DEG, O.KAPPA_MAX)


def uniform_bearing(keys, seed: int, slope_deg, downslope_deg) -> np.ndarray:
    """any bearing alike, the slope ignored."""
    return 360.0 * uniforms(seed, keys, _BEARING)


def von_mises(keys, seed: int, kappa) -> np.ndarray:
    """a von mises angle in degrees round 0, in (-180, 180], drawn by rejection under a flat envelope: a try
    theta is kept when its uniform is under exp(kappa (cos theta - 1)). a tree with no kept try takes 0."""
    kappa = np.asarray(kappa, np.float64)
    out = np.zeros(kappa.shape)
    todo = np.ones(kappa.shape, bool)
    for k in range(O.VON_MISES_TRIES):
        th = 2.0 * np.pi * uniforms(seed, keys, _VM + 2 * k) - np.pi
        keep = todo & (uniforms(seed, keys, _VM + 2 * k + 1) < np.exp(kappa * (np.cos(th) - 1.0)))
        out[keep] = np.degrees(th[keep])
        todo &= ~keep
        if not todo.any():
            break
    return out


def downslope_bearing(keys, seed: int, slope_deg, downslope_deg) -> np.ndarray:
    """round the downslope bearing, tighter on steeper ground, any bearing alike on flat ground."""
    return (np.asarray(downslope_deg, np.float64) + von_mises(keys, seed, kappa_of(slope_deg))) % 360.0


DIRECTIONS = {"uniform": uniform_bearing, "downslope": downslope_bearing}


def downslope_of(height: np.ndarray, tr, east, north) -> np.ndarray:
    """the compass bearing downhill at each point's cell, horn's 3 x 3 gradient (as slope.py), 0 north,
    90 east. the edge cells read their clipped neighbours."""
    r, c = cliffs.cell_of(tr, height.shape, east, north)
    rows, cols = height.shape

    def at(dr, dc):
        return height[np.clip(r + dr, 0, rows - 1), np.clip(c + dc, 0, cols - 1)].astype(np.float64)
    a, b, cc, d, f = at(-1, -1), at(-1, 0), at(-1, 1), at(0, -1), at(0, 1)
    g, hh, i = at(1, -1), at(1, 0), at(1, 1)
    # east along the columns, the rows run north to south when tr.e is negative
    dz_east = ((cc + 2 * f + i) - (a + 2 * d + g)) / (8 * tr.a)
    dz_north = ((g + 2 * hh + i) - (a + 2 * b + cc)) / (8 * tr.e)
    return np.degrees(np.arctan2(-dz_east, -dz_north)) % 360.0


def unit(bearing_deg) -> tuple[np.ndarray, np.ndarray]:
    """the (east, north) unit vector of a compass bearing."""
    b = np.radians(np.asarray(bearing_deg, np.float64))
    return np.sin(b), np.cos(b)


# -- where a base may land -----------------------------------------------------------------------------------

def lands(east, north, free: np.ndarray, slope: np.ndarray, tr, radius) -> np.ndarray:
    """a base may stand here: a free cell, not its centre, on a footing the cliff rule would take."""
    east, north = np.asarray(east, np.float64), np.asarray(north, np.float64)
    if not east.size:
        return np.zeros(0, bool)
    r, c = cliffs.cell_of(tr, free.shape, east, north)
    ce, cn = tr.c + (c + 0.5) * tr.a, tr.f + (r + 0.5) * tr.e
    off_centre = np.hypot(east - ce, north - cn) > O.CENTRE_TOL_M
    footing = cliffs.footprint_slope(slope, tr, east, north, radius) <= N.STABLE_SLOPE_MAX_DEG
    return free[r, c] & off_centre & footing


def off_road_spot(e0, n0, reach, key, seed, free, slope, tr, radius) -> tuple[float, float] | None:
    """the base of a tree whose crown spot is on a blocked cell: the nearest free cell within reach
    whose drawn spot lands and is in reach, or None."""
    pitch = abs(tr.a)
    je = (uniforms(seed, [key], _SPOT_E)[0] - 0.5) * 2.0 * O.OFF_ROAD_SPOT_SHARE * pitch
    jn = (uniforms(seed, [key], _SPOT_N)[0] - 0.5) * 2.0 * O.OFF_ROAD_SPOT_SHARE * pitch
    ce, cn, rr, cc, _ = cliffs._candidates(tr, free.shape, e0, n0, reach)
    ok = free[rr, cc]
    se, sn = ce[ok] + je, cn[ok] + jn
    good = (np.hypot(se - e0, sn - n0) <= reach) & lands(se, sn, free, slope, tr, np.full(len(se), radius))
    hit = np.flatnonzero(good)
    return (float(se[hit[0]]), float(sn[hit[0]])) if len(hit) else None


# -- the rule ------------------------------------------------------------------------------------------------

@dataclass
class Offsets:
    trunk_east: np.ndarray
    trunk_north: np.ndarray
    rule: np.ndarray  # the rule column: the input's, OFFSET or OFF_ROAD where this rule moved the base
    move_m: np.ndarray  # how far this rule moved each base, 0 where it did not
    counts: dict


def apply(east, north, trunk_east, trunk_north, rule, height, crown, scale, keys, slope_at, downslope_deg,
          slope: np.ndarray, tr, free: np.ndarray, seed: int, direction: str) -> Offsets:
    """the rule on the canopy table. east, north are the crown spots, trunk_* and rule the cliff rules'
    output:
    a row with a cliff rule mark is never touched. keys are each tree's crown cell, slope_at and downslope_deg
    the slope and the downhill bearing there. slope is the slope layer for the footing, free where a trunk may
    stand. direction is a DIRECTIONS name."""
    east, north = np.asarray(east, np.float64), np.asarray(north, np.float64)
    te, tn = np.asarray(trunk_east, np.float64).copy(), np.asarray(trunk_north, np.float64).copy()
    rule = np.asarray(rule).copy()
    height = np.asarray(height, np.float64)
    keys = np.asarray(keys, np.int64)
    radius = TT.TRUNK_RADIUS_M * np.asarray(scale, np.float64)
    n = len(east)
    reach = reach_of(height, crown)
    todo = rule == cliffs.NONE
    r0, c0 = cliffs.cell_of(tr, free.shape, east, north)
    on_road = todo & ~free[r0, c0] if n else np.zeros(0, bool)
    draw = todo & ~on_road
    left = {"off_road_no_free_cell": 0, "no_landing": 0, "floor": 0}

    # the draw, then the landing: halve the offset until the base lands
    length = offset_length(uniforms(seed, keys, _LENGTH), O.OFFSET_MEAN_M, reach)
    bearing = DIRECTIONS[direction](keys, seed, slope_at, downslope_deg)
    ue, un = unit(bearing)
    # the bearing is the crown's from the base, so the base is the crown spot less the offset
    de, dn = -length * ue, -length * un
    pending = draw.copy()
    for _ in range(O.LAND_HALVINGS + 1):
        idx = np.flatnonzero(pending)
        if not len(idx):
            break
        ok = lands(east[idx] + de[idx], north[idx] + dn[idx], free, slope, tr, radius[idx])
        hit = idx[ok]
        te[hit], tn[hit] = east[hit] + de[hit], north[hit] + dn[hit]
        rule[hit] = OFFSET
        pending[hit] = False
        de[pending], dn[pending] = de[pending] / 2.0, dn[pending] / 2.0
    left["no_landing"] = int(pending.sum())

    for i in np.flatnonzero(on_road):
        spot = off_road_spot(east[i], north[i], reach[i], keys[i], seed, free, slope, tr, radius[i])
        if spot is None:
            left["off_road_no_free_cell"] += 1
            continue
        te[i], tn[i] = spot
        rule[i] = OFF_ROAD

    passes, left["floor"] = floor(east, north, te, tn, rule, free, slope, tr, radius)
    moved = (rule == OFFSET) | (rule == OFF_ROAD)
    move = np.where(moved, np.hypot(te - east, tn - north), 0.0)
    counts = {"direction": direction, "offset": int((rule == OFFSET).sum()),
              "off_road": int((rule == OFF_ROAD).sum()), "considered": int(todo.sum()),
              "on_road": int(on_road.sum()), "left": left, "left_total": int(sum(left.values())),
              "floor_passes": int(passes),
              "mean_offset_m": float(move[moved].mean()) if moved.any() else 0.0,
              "largest_offset_m": float(move.max(initial=0.0))}
    return Offsets(te, tn, rule, move, counts)


def floor(east, north, te, tn, rule, free, slope, tr, radius) -> tuple[int, int]:
    """the floor, in place on te, tn and rule: bases of a pair under FLOOR_M halve their moved trees' offsets
    where the halved base lands, up to FLOOR_PASSES passes. then the moved trees still too close go back to
    their crown spots, until no pair with a moved tree is under it. the passes taken and the trees
    sent back."""
    passes = 0
    for _ in range(O.FLOOR_PASSES):
        idx = _mine(_close(te, tn, rule), rule)
        if not len(idx):
            break
        passes += 1
        he, hn = east[idx] + (te[idx] - east[idx]) / 2.0, north[idx] + (tn[idx] - north[idx]) / 2.0
        ok = lands(he, hn, free, slope, tr, radius[idx])
        te[idx[ok]], tn[idx[ok]] = he[ok], hn[ok]
    back = 0
    while len(idx := _mine(_close(te, tn, rule), rule)):
        te[idx], tn[idx] = east[idx], north[idx]
        rule[idx] = cliffs.NONE
        back += len(idx)
    return passes, back


def _mine(idx: np.ndarray, rule: np.ndarray) -> np.ndarray:
    return idx[(rule[idx] == OFFSET) | (rule[idx] == OFF_ROAD)]


def _close(te, tn, rule) -> np.ndarray:
    """the rows in a pair of bases under FLOOR_M where at least one of the two was moved by this rule."""
    if len(te) < 2:
        return np.zeros(0, np.int64)
    pairs = spatial.cKDTree(np.column_stack([te, tn])).query_pairs(O.FLOOR_M, output_type="ndarray")
    if not len(pairs):
        return np.zeros(0, np.int64)
    d = np.hypot(te[pairs[:, 0]] - te[pairs[:, 1]], tn[pairs[:, 0]] - tn[pairs[:, 1]])
    pairs = pairs[d < O.FLOOR_M]
    mine = (rule == OFFSET) | (rule == OFF_ROAD)
    pairs = pairs[mine[pairs[:, 0]] | mine[pairs[:, 1]]]
    return np.unique(pairs.ravel())
