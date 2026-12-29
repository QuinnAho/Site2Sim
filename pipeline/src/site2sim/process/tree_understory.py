"""the understory: stems of 2.5 to 12.4 cm dbh under the crowns, from the inventory's stand table (lane us).

the recipe is docs/03 Understory from Inventory, section 5, every number in understory_tuning:

1. forest ground is a cell under canopy or one in a mostly wooded box round it, never a blocked cell, the
   margin round one, or a footing the cliff rule refuses.
2. the target per forest group and class is the stand table's stems per hectare at the floor height and up,
   times the group's forest ground, times the density scale.
3. thin stems: a share in clumps round seeds in gaps, the rest scattered over forest ground with gaps weighted
   up. thick stems all scattered. each pool draws more candidates than it needs.
4. a candidate goes when it is off forest ground, when the canopy over it is too low for the floor height, or
   when it is inside a share of a canopy tree's crown radius from its trunk. then the stems keep their
   spacing, first come first kept in a random order with the clumped first, and each pool keeps its first
   stems up to its target. a clump
   pool short of room hands its shortfall to the scattered stems of its group and class.
5. a stem's height is drawn from its class's height quantiles between the floor and the cap over its point
   (a redraw until it fits, done in one draw). its species from the class's shares.
6. its variant from the variants inside the scale band, its own species' rows first. a stem no variant
   serves is dropped and counted.

pure: the same inputs and seed give the same stems. no loop runs over stems.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy import ndimage, spatial

from site2sim.process import nature_tuning as N
from site2sim.process import tree_place as place
from site2sim.process import tree_tuning as T
from site2sim.process import understory_tuning as U

NAME = "understory_stand"
VERSION = 1
CLASSES = ("thin", "thick")
METHOD = (
    "stems of 2.5 to 12.4 cm from the inventory's stand table per forest group, on forest ground off blocked "
    "cells, gaps weighted up, a share of thin stems clumped round gap seeds, kept off canopy trunks by a "
    "share of their crown radius, spaced, height drawn under a share of the canopy in a disk round the point"
)


def enabled(on: bool | None = None) -> bool:
    """the switch: the argument if given, else S2S_UNDERSTORY (1 or 0) if set, else the tuning's."""
    if on is not None:
        return bool(on)
    env = os.environ.get(U.ENV_ON)
    return U.UNDERSTORY_ON if env is None else env.strip() == "1"


def density_scale(scale: float | None = None) -> float:
    if scale is not None:
        return float(scale)
    env = os.environ.get(U.ENV_SCALE)
    return U.UNDERSTORY_DENSITY_SCALE if env is None else float(env)


@lru_cache(maxsize=1)
def stand_table() -> dict:
    """the stand table rule file shipped with the pipeline."""
    path = Path(__file__).resolve().parents[1] / "rules" / U.STAND_FILE
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass
class Variants:
    names: list[str]
    bounds_m: np.ndarray
    width_m: np.ndarray
    row_of: np.ndarray  # index into rows
    rows: list[str]


@dataclass
class Understory:
    east: np.ndarray
    north: np.ndarray
    cell: np.ndarray
    height: np.ndarray
    species: np.ndarray  # index into tree_tuning.SPECIES
    group: np.ndarray
    thick: np.ndarray
    clumped: np.ndarray
    variant: np.ndarray
    scale: np.ndarray
    crown: np.ndarray
    yaw_deg: np.ndarray
    counts: dict = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.east)


def box(radius_m: float, pitch_m: float) -> int:
    return 2 * max(1, int(round(radius_m / pitch_m))) + 1


def forest_ground(canopy: np.ndarray, blocked: np.ndarray, pitch_m: float,
                  slope: np.ndarray | None = None) -> np.ndarray:
    """cells under canopy, or with FOREST_SHARE of canopy cells in the box round them, off blocked cells and
    the margin round them, and off a footing the cliff rule refuses (slope over its stable limit)."""
    ok = canopy >= T.MIN_TREE_M
    near = ndimage.uniform_filter(ok.astype(np.float32), box(U.FOREST_REACH_M, pitch_m), mode="constant")
    margin = int(round(U.BLOCKED_MARGIN_M / pitch_m))
    shut = (ndimage.binary_dilation(blocked, structure=np.ones((3, 3), bool), iterations=margin)
            if margin > 0 else blocked)
    out = (ok | (near >= U.FOREST_SHARE - 1e-6)) & ~shut
    if slope is not None:
        out &= ~(slope > N.STABLE_SLOPE_MAX_DEG)
    return out


def disk(radius_m: float, pitch_m: float) -> np.ndarray:
    """the cells whose centres are within radius_m of a cell's centre, as a filter footprint."""
    k = int(radius_m / pitch_m + 1e-9)
    y, x = np.mgrid[-k:k + 1, -k:k + 1]
    return np.hypot(y, x) * pitch_m <= radius_m + 1e-9


def height_cap(canopy: np.ndarray, pitch_m: float) -> np.ndarray:
    """the tallest a stem may be at each cell: a share of the highest canopy inside the reach's disk."""
    top = ndimage.maximum_filter(canopy.astype(np.float32), footprint=disk(U.CAP_REACH_M, pitch_m),
                                 mode="nearest")
    return U.HEIGHT_CAP_SHARE * top.astype(np.float64)


def quantiles(stand: dict, key: str, cls: str) -> np.ndarray:
    """a class's height quantiles, made strictly rising so the height draw can invert them."""
    q = np.maximum.accumulate(np.asarray(stand["groups"][key]["classes"][cls]["height_m"], np.float64))
    return q + np.arange(len(q)) * 1e-6


def stand_key(stand: dict, g: int) -> str:
    return str(int(g)) if str(int(g)) in stand["groups"] else U.STAND_OTHER


def targets(forest: np.ndarray, group: np.ndarray, pitch_m: float, stand: dict, scale: float,
            min_h: float) -> dict:
    """(group, class) -> stems wanted: per hectare at min_h and up times forest ground times scale."""
    probs = np.asarray(stand["probs"], np.float64)
    codes, cells = np.unique(group[forest], return_counts=True)
    out = {}
    for g, n in zip(codes.tolist(), cells.tolist(), strict=True):
        key = stand_key(stand, g)
        ha = n * pitch_m * pitch_m / 10_000
        for k in CLASSES:
            above = 1.0 - float(np.interp(min_h, quantiles(stand, key, k), probs))
            per_ha = stand["groups"][key]["classes"][k]["per_ha"]
            out[(int(g), k)] = int(round(per_ha * above * ha * scale))
    return out


def thin_by_priority(xy: np.ndarray, prio: np.ndarray, r: float) -> np.ndarray:
    """the points kept when they are taken in priority order (lowest first) and each one closer than r to a
    kept one goes: the greedy result, found in rounds. a point is kept when no open neighbour comes first."""
    n = len(xy)
    keep = np.zeros(n, bool)
    if not n:
        return keep
    pairs = spatial.cKDTree(xy).query_pairs(r * (1 - 1e-9), output_type="ndarray")
    a, b = pairs[:, 0], pairs[:, 1]
    state = np.zeros(n, np.int8)  # 0 open, 1 kept, 2 gone
    while (state == 0).any():
        op = state == 0
        live = op[a] & op[b]
        a, b = a[live], b[live]
        best = np.full(n, np.inf)
        np.minimum.at(best, a, prio[b])
        np.minimum.at(best, b, prio[a])
        win = op & (prio < best)
        state[win] = 1
        gone = np.zeros(n, bool)
        gone[a[win[b]]] = True
        gone[b[win[a]]] = True
        state[gone & (state == 0)] = 2
    return state == 1


def trunk_clear(east, north, trunk_e, trunk_n, trunk_r) -> np.ndarray:
    """True where a point is at least TRUNK_CLEAR_SHARE x crown radius from each of its nearest trunks."""
    if not len(trunk_e) or not len(east):
        return np.ones(len(east), bool)
    k = min(U.TRUNK_NEIGHBOURS, len(trunk_e))
    reach = U.TRUNK_CLEAR_SHARE * float(np.max(trunk_r))
    d, i = spatial.cKDTree(np.column_stack([trunk_e, trunk_n])).query(
        np.column_stack([east, north]), k=k, distance_upper_bound=reach + 1e-9)
    d, i = d.reshape(len(east), k), i.reshape(len(east), k)
    found = i < len(trunk_e)
    r = np.where(found, np.asarray(trunk_r, np.float64)[np.minimum(i, len(trunk_e) - 1)], 0.0)
    return ~(found & (d < U.TRUNK_CLEAR_SHARE * r)).any(axis=1)


def place_stems(canopy: np.ndarray, blocked: np.ndarray, group: np.ndarray, tr, trunk_e, trunk_n, trunk_r,
                stand: dict, variants: Variants, seed: int, scale: float | None = None,
                min_h: float | None = None, slope: np.ndarray | None = None) -> Understory:
    """the understory stems for a canopy grid (metres, north-up transform tr), its blocked cells and forest
    group codes, the canopy trees' trunks and crown radii (site metres), and the slope layer in degrees when
    given (ground the cliff rule refuses is not forest ground). pure."""
    scale = density_scale(scale)
    min_h = U.UNDERSTORY_MIN_HEIGHT_M if min_h is None else float(min_h)
    pitch = abs(tr.a)
    rows, cols = canopy.shape
    rng = np.random.default_rng([seed, U.STREAM_UNDERSTORY])
    forest = forest_ground(canopy, blocked, pitch, slope)
    cap = height_cap(canopy, pitch)
    want = targets(forest, group, pitch, stand, scale, min_h)
    flat_c = canopy.ravel()
    # candidates, pool by pool in a fixed order: (group, class, clumped)
    pools, cand_cells_r, cand_cells_c, cand_pool = [], [], [], []
    for g in sorted({g for g, _ in want}):
        idx = np.flatnonzero(forest.ravel() & (group.ravel() == g))
        w = np.where(flat_c[idx] < U.GAP_MAX_M, U.GAP_WEIGHT, U.CLOSED_WEIGHT)
        gaps = idx[flat_c[idx] < U.GAP_MAX_M]
        for k in CLASSES:
            n = want[(g, k)]
            n_clump = int(round(U.CLUMP_SHARE * n)) if (k == "thin" and len(gaps)) else 0
            for clumped, m in ((True, n_clump), (False, n - n_clump)):
                if m <= 0:
                    continue
                pid = len(pools)
                pools.append({"group": g, "class": k, "clumped": clumped, "want": m})
                if clumped:
                    count = int(np.ceil(m * U.CLUMP_OVERSAMPLE))
                    seeds = rng.choice(gaps, size=max(1, int(np.ceil(m / U.CLUMP_STEMS))))
                    sr, sc = np.divmod(seeds[rng.integers(len(seeds), size=count)], cols)
                    rad = U.CLUMP_RADIUS_M * np.sqrt(rng.random(count)) / pitch
                    ang = 2 * np.pi * rng.random(count)
                    fr, fc = sr + 0.5 + rad * np.sin(ang), sc + 0.5 + rad * np.cos(ang)
                else:
                    # sized for the whole class, so it can make up a clump pool's shortfall
                    count = int(np.ceil(n * U.OVERSAMPLE))
                    cr, cc = np.divmod(rng.choice(idx, size=count, p=w / w.sum()), cols)
                    fr, fc = cr + rng.random(count), cc + rng.random(count)
                cand_cells_r.append(fr)
                cand_cells_c.append(fc)
                cand_pool.append(np.full(count, pid, np.int32))
    fr = np.concatenate(cand_cells_r) if pools else np.zeros(0)
    fc = np.concatenate(cand_cells_c) if pools else np.zeros(0)
    pool = np.concatenate(cand_pool) if pools else np.zeros(0, np.int32)
    n = len(fr)
    # every draw a candidate may need, made once, so the stems never depend on how many a rule took
    prio = rng.permutation(n).astype(np.float64)
    # clumps claim their room first, then the scattered stems fill round them
    prio += n * ~np.array([p["clumped"] for p in pools] + [False], bool)[pool]
    u_h, u_sp, u_var, u_yaw = rng.random(n), rng.random(n), rng.random(n), rng.random(n)
    east, north = tr.c + fc * tr.a, tr.f + fr * tr.e
    r_i, c_i = np.floor(fr).astype(np.int64), np.floor(fc).astype(np.int64)
    inside = (r_i >= 0) & (r_i < rows) & (c_i >= 0) & (c_i < cols)
    cell = np.where(inside, np.clip(r_i, 0, rows - 1) * cols + np.clip(c_i, 0, cols - 1), 0)
    on_forest = inside & forest.ravel()[cell]
    # the height window each candidate can take, from its pool's quantiles
    probs = np.asarray(stand["probs"], np.float64)
    lo, hi = np.zeros(n), np.zeros(n)
    q_of = {}
    for pid, p in enumerate(pools):
        sel = pool == pid
        q = quantiles(stand, stand_key(stand, p["group"]), p["class"])
        q_of[pid] = q
        lo[sel] = np.interp(min_h, q, probs)
        hi[sel] = np.interp(np.minimum(cap.ravel()[cell[sel]], q[-1]), q, probs)
    fits = hi > lo + 1e-12
    clear = np.ones(n, bool)
    pre = on_forest & fits
    clear[pre] = trunk_clear(east[pre], north[pre], trunk_e, trunk_n, trunk_r)
    ok = pre & clear
    spaced = np.zeros(n, bool)
    spaced[ok] = thin_by_priority(np.column_stack([east[ok], north[ok]]), prio[ok], U.SPACING_M)
    # each pool keeps its first stems by priority up to its target. a clump pool that ran out of room (its
    # gaps are full at the spacing) hands its shortfall to the scattered pool of its group and class, next
    keep = np.zeros(n, bool)
    carry, clump_short, last = 0, 0, None
    for pid, p in enumerate(pools):
        got = np.flatnonzero(spaced & (pool == pid))
        mine = not p["clumped"] and last == (p["group"], p["class"])
        m = p["want"] + (carry if mine else 0)
        last = (p["group"], p["class"])
        took = got[np.argsort(prio[got], kind="stable")][:m]
        keep[took] = True
        carry = m - len(took) if p["clumped"] else 0
        clump_short += carry
    idx = np.flatnonzero(keep)
    idx = idx[np.argsort(prio[idx], kind="stable")]
    # heights: the class's quantile function between the floor and the cap, one draw
    h = np.zeros(len(idx))
    species = np.zeros(len(idx), np.int64)
    for pid, p in enumerate(pools):
        s = pool[idx] == pid
        if not s.any():
            continue
        j = idx[s]
        h[s] = np.interp(lo[j] + u_h[j] * (hi[j] - lo[j]), probs, q_of[pid])
        shares = stand["groups"][stand_key(stand, p["group"])]["classes"][p["class"]]["species"]
        names = list(shares)
        code = np.array([T.SPECIES.index(U.STANDIN_SPECIES if x == "other" else x) for x in names], np.int64)
        cum = np.cumsum([shares[x] for x in names])
        pick = np.minimum(np.searchsorted(cum / cum[-1], u_sp[j], side="right"), len(names) - 1)
        species[s] = code[pick]
    # the variant: inside the band, own row first
    ratio = h[:, None] / variants.bounds_m[None, :]
    served = ((ratio >= U.SCALE_BAND[0]) & (ratio <= U.SCALE_BAND[1])).any(axis=1)
    rank = np.zeros((len(idx), len(variants.rows)), np.int64)
    for sname, own in U.OWN_ROW.items():
        rank[species == T.SPECIES.index(sname)] = np.where(np.isin(variants.rows, own), 0, 1)
    v_idx = (place.choose_variant(h, variants.bounds_m, u_var[idx], U.SCALE_BAND, variants.row_of, None, rank)
             if len(idx) else np.zeros(0, np.int64))
    pool_k = np.array([p["class"] == "thick" for p in pools], bool)[pool[idx]]
    pool_cl = np.array([p["clumped"] for p in pools], bool)[pool[idx]]
    pool_g = np.array([p["group"] for p in pools], np.int64)[pool[idx]]
    sel = idx[served]
    vs = v_idx[served]
    scale_v = h[served] / variants.bounds_m[vs]
    target = int(sum(want.values()))
    thin_kept = ~pool_k[served]
    counts = {
        "target": target, "forest_ha": round(float(forest.sum()) * pitch * pitch / 10_000, 4),
        "density_scale": scale, "min_height_m": min_h, "candidates": int(n),
        "rejected": {"off_forest": int((~on_forest).sum()), "under_cap": int((on_forest & ~fits).sum()),
                     "near_trunk": int((pre & ~clear).sum()), "spacing": int((ok & ~spaced).sum())},
        "kept": int(len(idx)), "short": int(target - len(idx)), "clump_short": int(clump_short),
        "no_variant": int((~served).sum()),
        "placed": int(len(sel)),
        "clumped_share_of_thin": (round(float(pool_cl[served][thin_kept].mean()), 4) if thin_kept.any()
                                  else None),
        "by_target": {f"{g}_{k}": v for (g, k), v in sorted(want.items())},
    }
    return Understory(
        east=east[sel], north=north[sel], cell=cell[sel], height=h[served], species=species[served],
        group=pool_g[served], thick=pool_k[served], clumped=pool_cl[served],
        variant=np.array(variants.names, dtype=object)[vs], scale=scale_v,
        crown=variants.width_m[vs] / 2.0 * scale_v, yaw_deg=u_yaw[sel] * 360.0, counts=counts,
    )


def variants_from(assets: dict) -> Variants:
    """the understory's variants from the tree asset table (tree_assets.ASSETS), in U.VARIANT_ROWS order."""
    names, bounds, widths, row_of, rows = [], [], [], [], list(U.VARIANT_ROWS)
    for i, row in enumerate(rows):
        for v, x in assets[row]["variants"].items():
            names.append(v)
            bounds.append(float(x["height_m"]))
            widths.append(float(x.get("width_m", np.nan)))
            row_of.append(i)
    return Variants(names, np.array(bounds), np.array(widths), np.array(row_of, np.int64), rows)
