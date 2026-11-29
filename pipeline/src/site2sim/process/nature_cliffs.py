"""nature rules n1 and n5: trees on cliffs. pure, numpy on the grids the tree table already reads.

  n5  a filled tree whose trunk footprint is steeper than FACE_SLOPE_MAX_DEG is dropped. its place was
      deduced, and a cliff face does not hold a full-size tree. a detected tree is never dropped
  n1  a tree whose trunk footprint is steeper than STABLE_SLOPE_MAX_DEG moves its trunk to the nearest stable
      ground (footprint at or under the limit) within its crown radius, keeping MIN_SPACING_M from every other
      trunk. a detected tree keeps its crown on the measured top and leans, lean = atan(move / height), capped
      at LEAN_MAX_DEG. a filled tree moves whole, with no lean, onto a cell its height and the fill allow.
      with no stable ground in reach a detected tree stays as it is and a filled one is dropped

the footprint's slope is the steepest slope layer cell under the trunk circle (TRUNK_RADIUS_M times the
scale), read at its centre and FOOTPRINT_POINTS points round it. candidates are cell centres, nearest first,
ties by row then column, and trees move in id order, so the same table always gives the same moves.
numbers are in nature_tuning.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import spatial

from site2sim.process import nature_tuning as N
from site2sim.process import tree_tuning as TT

NAME = "nature_cliffs"
VERSION = 1
SOURCE = ("none opened. the rules and their limits are the approaches note's (docs/02 design, nature rules "
          "approaches), from general knowledge of rim trees, not from a field or forestry source")
RULES = ("", "n1_moved", "n1_unmoved")
NONE, MOVED, UNMOVED = 0, 1, 2


@dataclass
class Cliffs:
    keep: np.ndarray  # bool, the rows that survive
    east: np.ndarray  # where each tree's crown top (and a filled tree itself) now stands
    north: np.ndarray
    trunk_east: np.ndarray
    trunk_north: np.ndarray
    rule: np.ndarray  # index into RULES
    lean_deg: np.ndarray
    lean_toward_deg: np.ndarray  # compass bearing from the trunk to the crown top, 0 north, 90 east
    move_m: np.ndarray  # how far the trunk moved
    dropped_n5: int
    dropped_n1: int


def cell_of(tr, shape, east, north) -> tuple[np.ndarray, np.ndarray]:
    """the row and column of the cell each point stands on, clipped to the grid."""
    c = np.floor((np.asarray(east, np.float64) - tr.c) / tr.a).astype(np.int64)
    r = np.floor((np.asarray(north, np.float64) - tr.f) / tr.e).astype(np.int64)
    return np.clip(r, 0, shape[0] - 1), np.clip(c, 0, shape[1] - 1)


def footprint_slope(slope: np.ndarray, tr, east, north, radius) -> np.ndarray:
    """the steepest slope cell under each trunk circle, in the slope layer's degrees."""
    east, north = np.asarray(east, np.float64), np.asarray(north, np.float64)
    radius = np.broadcast_to(np.asarray(radius, np.float64), east.shape)
    worst = slope[cell_of(tr, slope.shape, east, north)].astype(np.float64)
    for k in range(N.FOOTPRINT_POINTS):
        a = 2.0 * np.pi * k / N.FOOTPRINT_POINTS
        rc = cell_of(tr, slope.shape, east + radius * np.cos(a), north + radius * np.sin(a))
        worst = np.maximum(worst, slope[rc])
    return worst


def lean_of(trunk_e, trunk_n, top_e, top_n, height) -> tuple[np.ndarray, np.ndarray]:
    """lean in degrees, atan(move / height), and the compass bearing from trunk to top. no move, no lean."""
    de = np.asarray(top_e, np.float64) - trunk_e
    dn = np.asarray(top_n, np.float64) - trunk_n
    move = np.hypot(de, dn)
    lean = np.degrees(np.arctan2(move, np.asarray(height, np.float64)))
    toward = np.where(move > 0, np.degrees(np.arctan2(de, dn)) % 360.0, 0.0)
    return lean, toward


def unchanged(east, north) -> Cliffs:
    """the table as it is, the rules off."""
    n = len(east)
    e, no = np.asarray(east, np.float64), np.asarray(north, np.float64)
    return Cliffs(np.ones(n, bool), e.copy(), no.copy(), e.copy(), no.copy(), np.zeros(n, np.int8),
                  np.zeros(n), np.zeros(n), np.zeros(n), 0, 0)


def _candidates(tr, shape, e0, n0, reach):
    """cell centres within reach of (e0, n0), nearest first, ties by row then column."""
    pitch = abs(tr.a)
    r0, c0 = cell_of(tr, shape, e0, n0)
    k = int(np.ceil(reach / pitch)) + 1
    rows = slice(max(r0 - k, 0), min(r0 + k, shape[0] - 1) + 1)
    rr, cc = np.mgrid[rows, max(c0 - k, 0):min(c0 + k, shape[1] - 1) + 1]
    rr, cc = rr.ravel(), cc.ravel()
    e = tr.c + (cc + 0.5) * tr.a
    n = tr.f + (rr + 0.5) * tr.e
    d = np.hypot(e - e0, n - n0)
    ok = d <= reach
    order = np.lexsort((cc[ok], rr[ok], d[ok]))
    return e[ok][order], n[ok][order], rr[ok][order], cc[ok][order], d[ok][order]


def apply(origin, east, north, height, crown, scale, slope: np.ndarray, tr, free: np.ndarray,
          canopy: np.ndarray) -> Cliffs:
    """n5 then n1 on the full table. origin 0 detected, 1 filled. free is where a trunk may stand (off
    ribbons, water and buildings). canopy is read where a filled tree moves to: it stays at or under the
    canopy there, within the fill's allowed drop, on a cell with canopy."""
    out = unchanged(east, north)
    origin = np.asarray(origin)
    height = np.asarray(height, np.float64)
    radius = TT.TRUNK_RADIUS_M * np.asarray(scale, np.float64)
    if not len(origin):
        return out
    steep = footprint_slope(slope, tr, out.east, out.north, radius)
    filled = origin == 1
    n5 = filled & (steep > N.FACE_SLOPE_MAX_DEG)
    out.keep[n5] = False
    out.dropped_n5 = int(n5.sum())
    todo = np.flatnonzero(out.keep & (steep > N.STABLE_SLOPE_MAX_DEG))
    if not len(todo):
        return out
    # neighbours are found where they stood before the rule, so the search widens by the largest move so far
    index = spatial.cKDTree(np.column_stack([out.east, out.north]))
    largest = 0.0
    cap = np.tan(np.radians(N.LEAN_MAX_DEG))
    gap = TT.MIN_SPACING_M
    for i in todo:
        e0, n0 = out.trunk_east[i], out.trunk_north[i]
        reach = float(crown[i]) if filled[i] else min(float(crown[i]), height[i] * cap)
        near = np.array(index.query_ball_point([e0, n0], reach + gap + largest), dtype=np.int64)
        near = near[(near != i) & out.keep[near]]
        ce, cn, rr, cc, d = _candidates(tr, slope.shape, e0, n0, reach)
        ok = free[rr, cc] & (footprint_slope(slope, tr, ce, cn, radius[i]) <= N.STABLE_SLOPE_MAX_DEG)
        # a trunk keeps the spacing from every other trunk, and a filled tree, which moves whole, from every
        # top as well
        others = [(out.trunk_east[near], out.trunk_north[near])]
        if filled[i]:
            can = canopy[rr, cc].astype(np.float64)
            low = can * (1 - TT.FILL_HEIGHT_DROP_MAX)
            ok &= (can >= TT.MIN_TREE_M) & (height[i] <= can) & (height[i] >= low)
            others.append((out.east[near], out.north[near]))
        for oe, on in others:
            if len(oe):
                dist = np.hypot(ce[:, None] - oe[None, :], cn[:, None] - on[None, :]).min(axis=1)
                ok &= dist >= gap
        hit = np.flatnonzero(ok)
        if not len(hit):
            if filled[i]:
                out.keep[i] = False
                out.dropped_n1 += 1
            else:
                out.rule[i] = UNMOVED
            continue
        j = hit[0]
        out.trunk_east[i], out.trunk_north[i] = ce[j], cn[j]
        if filled[i]:
            out.east[i], out.north[i] = ce[j], cn[j]
        out.rule[i] = MOVED
        out.move_m[i] = d[j]
        largest = max(largest, float(d[j]))
    out.lean_deg, out.lean_toward_deg = lean_of(out.trunk_east, out.trunk_north, out.east, out.north, height)
    return out


def summary(c: Cliffs, origin) -> dict:
    """the counts the manifest records, on the kept rows: moved, unmoved, dropped, the largest move and
    lean."""
    k = c.keep
    moved = c.rule[k] == MOVED
    # only a detected tree leans, a filled one moves whole
    leaning = moved & (np.asarray(origin)[k] == 0)
    lean = c.lean_deg[k][leaning]
    return {
        "moved": int(moved.sum()),
        "moved_detected": int(leaning.sum()),
        "unmoved": int((c.rule[k] == UNMOVED).sum()),
        "dropped": c.dropped_n5 + c.dropped_n1,
        "dropped_n5": c.dropped_n5,
        "dropped_n1": c.dropped_n1,
        "largest_move_m": float(c.move_m[k].max(initial=0.0)),
        "largest_lean_deg": float(lean.max(initial=0.0)),
        "median_lean_deg": float(np.median(lean)) if len(lean) else 0.0,
    }
