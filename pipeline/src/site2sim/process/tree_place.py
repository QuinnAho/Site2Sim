"""the placement rules for a tree: which variant, how it is turned, how big, and where its base sits.

pure functions on arrays, seeded by the request's seed and the tree's id. the engine step only places what
these decide (lane 2e). numbers are in tree_tuning, the assets, band and mix in tree_assets.

  variant  the candidates are the variants of the tree's species rows with a weight above 0 at its height
           and a scale inside the rule file's band, in the first of the species' preference groups that has
           one (lane tl). each row with a candidate takes its weight's share, split evenly over its
           candidates in table order, and the draw picks by the running sum. one row with candidates is
           drawn as floor(u * count), as before the mix (lane tm). with form_sigma set, each candidate's
           share is times form_fit and the shares are drawn the same way (lane tl). with no candidate in
           any group, the variant nearest scale 1 by ratio among all the species' rows with a weight above 0,
           so size wins over species and form (D-022)
  scale    the row's height over the variant's bounds height, exact, never clamped
  yaw      uniform, 0 to 360 degrees
  base     the lowest ground over the trunk's footprint (a circle of TRUNK_RADIUS_M times the scale, read at
           its centre and CIRCLE_POINTS points round it, on the landscape's triangles), minus SINK_CM, and
           never more than BASE_CLAMP_CM under the ground at the centre (a cliff edge)
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from site2sim.process import tree_assets as A
from site2sim.process import tree_tuning as T


def draws(seed: int, n: int) -> tuple[np.ndarray, np.ndarray]:
    """n variant draws in [0, 1) and n yaws in [0, 360) degrees. tree i always gets draw i of its own stream,
    whatever the count, so a table that grows keeps the trees it had."""
    u = np.random.default_rng([seed, T.STREAM_PLACE]).random((n, 2))
    return u[:, 0], u[:, 1] * 360.0


def form_fit(tree_ratio: np.ndarray, variant_ratio: np.ndarray, sigma: float) -> np.ndarray:
    """(trees, variants): exp(-(ln(r_v / r_t) / sigma)^2), 1 where a variant's width over height equals the
    tree's crown width over height, falling off by the log of the ratio so twice as wide and half as wide
    count the same."""
    lr = np.log(np.asarray(variant_ratio, np.float64)[None, :] / np.asarray(tree_ratio, np.float64)[:, None])
    return np.exp(-((lr / sigma) ** 2))


def choose_variant(height_m: np.ndarray, bounds_m: np.ndarray, u: np.ndarray, band: tuple[float, float],
                   row_of: np.ndarray | None = None, weights: np.ndarray | None = None,
                   rank: np.ndarray | None = None, fit: np.ndarray | None = None) -> np.ndarray:
    """the index into bounds_m for each tree. u is each tree's draw in [0, 1). row_of[j] is variant j's row
    (default one row), weights[i, r] tree i's weight for row r (default 1). rank[i, r] is row r's preference
    group for tree i (default all 0), fit[i, j] the form term for tree i on variant j (default none). a tree
    needs a row with a weight above 0."""
    h = np.asarray(height_m, np.float64)
    bounds = np.asarray(bounds_m, np.float64)
    row_of = np.zeros(len(bounds), np.int64) if row_of is None else np.asarray(row_of, np.int64)
    n_rows = int(row_of.max()) + 1 if len(row_of) else 0
    weights = np.ones((len(h), n_rows)) if weights is None else np.asarray(weights, np.float64)
    ratio = h[:, None] / bounds[None, :]
    live = weights[:, row_of] > 0
    cand = live & (ratio >= band[0]) & (ratio <= band[1])
    if rank is not None:
        # only the first group with a candidate stays, so a species takes its own stand-in where one fits
        rank_v = np.asarray(rank, np.int64)[:, row_of]
        first = np.min(np.where(cand, rank_v, np.iinfo(np.int64).max), axis=1)
        cand &= rank_v == first[:, None]
    count = cand.sum(axis=1)
    per_row = np.zeros((len(h), n_rows), np.int64)
    for r in range(n_rows):
        per_row[:, r] = cand[:, row_of == r].sum(axis=1)
    # one row with candidates: the draw as it was before the mix, so a pack-only build stays byte for byte
    pick = np.minimum((u * count).astype(np.int64), np.maximum(count - 1, 0)) + 1
    single = np.argmax(cand & (np.cumsum(cand, axis=1) == pick[:, None]), axis=1)
    # several: each row's weight share split evenly over its candidates, picked by the running sum
    share = np.where(per_row > 0, weights, 0.0)
    share = share / np.maximum(share.sum(axis=1, keepdims=True), np.finfo(np.float64).tiny)
    p = np.where(cand, share[:, row_of] / np.maximum(per_row[:, row_of], 1), 0.0)
    if fit is not None:
        pf = p * fit
        total = pf.sum(axis=1, keepdims=True)
        # a fit that underflows to 0 on every candidate leaves the plain shares
        p = np.where(total > 0, pf / np.where(total > 0, total, 1.0), p)
    under = cand & (np.asarray(u, np.float64)[:, None] < np.cumsum(p, axis=1))
    last = cand.shape[1] - 1 - np.argmax(cand[:, ::-1], axis=1)  # a sum a hair under 1 takes the last one
    multi = np.where(under.any(axis=1), np.argmax(under, axis=1), last)
    nearest = np.argmin(np.where(live, np.abs(np.log(ratio)), np.inf), axis=1)
    one_row = (per_row > 0).sum(axis=1) == 1
    if fit is not None:
        one_row = np.zeros(len(h), bool)  # the form term weights every draw, one row or many
    return np.where(count == 0, nearest, np.where(one_row, single, multi))


def triangles_clamped(data: np.ndarray, tr, east, north) -> np.ndarray:
    """grid data (pixel-is-area, affine tr) read at site metres on the surface the landscape draws: each cell
    between four pixel centres is two flat triangles split on the diagonal from its north-west corner to its
    south-east one. measured in lane 2e: the engine's straight-down trace at 47,870 trees matched this to
    0.11 cm, a bilinear read missed by up to 35 cm on cliffs and the other diagonal by up to 1 m.
    a place past the outer centres reads the nearest edge, so a tree at the site's edge still has a ground."""
    rows, cols = data.shape
    fc = np.clip((np.asarray(east, np.float64) - tr.c) / tr.a - 0.5, 0.0, cols - 1.0)
    fr = np.clip((np.asarray(north, np.float64) - tr.f) / tr.e - 0.5, 0.0, rows - 1.0)
    c0 = np.minimum(np.floor(fc).astype(np.int64), cols - 2)
    r0 = np.minimum(np.floor(fr).astype(np.int64), rows - 2)
    tc, tr_ = fc - c0, fr - r0
    nw, ne, sw, se = data[r0, c0], data[r0, c0 + 1], data[r0 + 1, c0], data[r0 + 1, c0 + 1]
    return np.where(tc >= tr_, nw + tc * (ne - nw) + tr_ * (se - ne), nw + tr_ * (sw - nw) + tc * (se - sw))


def base_height_m(ground_at: Callable, east: np.ndarray, north: np.ndarray, scale: np.ndarray) -> np.ndarray:
    """the base of each tree in metres: the lowest ground at its centre and round its footprint, less the
    sink. ground_at(east, north) gives the ground in metres."""
    east, north = np.asarray(east, np.float64), np.asarray(north, np.float64)
    low = np.asarray(ground_at(east, north), np.float64)
    radius = T.TRUNK_RADIUS_M * np.asarray(scale, np.float64)
    for k in range(T.CIRCLE_POINTS):
        a = 2.0 * np.pi * k / T.CIRCLE_POINTS
        low = np.minimum(low, ground_at(east + radius * np.cos(a), north + radius * np.sin(a)))
    centre = np.asarray(ground_at(east, north), np.float64)
    return np.maximum(low - T.SINK_CM / 100.0, centre - T.BASE_CLAMP_CM / 100.0)


@dataclass
class Placement:
    variant: np.ndarray  # variant names, one per tree
    yaw_deg: np.ndarray
    scale: np.ndarray
    base_m: np.ndarray


def place(height_m, crown_m, species: list[str], east, north, seed: int, ground_at: Callable) -> Placement:
    """variant, yaw, scale and base for every tree, row i being tree id i, from the tree table in force.
    crown_m is each tree's crown radius, read only by the form term."""
    height_m = np.asarray(height_m, np.float64)
    n = len(height_m)
    u, yaw = draws(seed, n)
    rows = list(A.ASSETS)
    keys = [v for r in rows for v in A.ASSETS[r]["variants"]]
    bounds = np.array([x["height_m"] for r in rows for x in A.ASSETS[r]["variants"].values()])
    row_of = np.array([i for i, r in enumerate(rows) for _ in A.ASSETS[r]["variants"]], np.int64)
    if n:
        fit = None
        if A.FORM_SIGMA is not None:
            tree_ratio = 2.0 * np.asarray(crown_m, np.float64) / height_m
            # a row with no width is never in use (land_use_rules.tree_problems), so its fit is 0
            fit = np.nan_to_num(form_fit(tree_ratio, A.variant_widths() / bounds, A.FORM_SIGMA), nan=0.0)
        idx = choose_variant(height_m, bounds, u, A.SCALE_BAND, row_of, A.row_weights(height_m, species),
                             A.row_ranks(species), fit)
        names = np.array(keys, dtype=object)[idx]
        scale = height_m / bounds[idx]
    else:
        names, scale = np.empty(0, dtype=object), np.zeros(0)
    base = base_height_m(ground_at, east, north, scale) if n else np.zeros(0)
    return Placement(names, yaw, scale, base)
