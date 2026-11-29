"""species picker 2, rule N2: inside each forest type group the species move to the landform they favour.

picker 1 (species.py) draws each tree's species from its group's mix. this picker keeps every group's species
counts exactly, and hands the species out again by landform: most species by the moisture index, down the
trees from dry to wet in the order of their optimum index, hemlock by the gorge flag first (and off the
ridges), sycamore by the stream buffer only. a tree's measured numbers never change (D-022), only its species.
pure.
"""

from __future__ import annotations

import os

import numpy as np

from site2sim.process import nature_tuning as N
from site2sim.process import tree_tuning as T
from site2sim.process.ribbons import polygon_mask

NAME = "landform_rank"
VERSION = 1
RULES = ("drawn", "ruled")
ENV = "S2S_NATURE_SPECIES"


def enabled(override: bool | None = None) -> bool:
    """the switch: the argument if given, else S2S_NATURE_SPECIES (1 or 0) if set, else the tuning's."""
    if override is not None:
        return bool(override)
    env = os.environ.get(ENV)
    return N.NATURE_SPECIES_ON if env is None else env.strip() == "1"


def _unit_rank(x: np.ndarray) -> np.ndarray:
    """0 to 1 by order, ties broken by position, so a flat patch of equal values still spreads."""
    n = len(x)
    out = np.empty(n)
    out[np.argsort(x, kind="stable")] = (np.arange(n) + 0.5) / max(n, 1)
    return out


def assign(species: np.ndarray, group: np.ndarray, imi: np.ndarray, gorge: np.ndarray, ridge: np.ndarray,
           stream: np.ndarray, seed: int, table: dict | None = None) -> np.ndarray:
    """a new species index per tree. each group keeps picker 1's count of every species.
    gorge, ridge and stream are per tree flags. hemlock takes the gorge first, then any ground but a ridge,
    then the wettest. table is nature_tuning.N2_SPECIES."""
    table = N.N2_SPECIES if table is None else table
    n = len(species)
    rng = np.random.default_rng([seed, T.STREAM_LANDFORM])
    # three draws for every tree in table order, so one group's draw never depends on another's size
    u_rank, u_jit, u_pick = rng.random(n), rng.random(n), rng.random(n)
    out = species.copy()
    for g in np.unique(group):
        idx = np.flatnonzero(group == g)
        left = np.ones(len(idx), bool)
        counts = {s: int((species[idx] == s).sum()) for s in np.unique(species[idx])}

        def rule_of(s):
            return table[T.SPECIES[s]]["rule"]
        # stream species first, from the buffer only. the quota's shortfall goes on down the index
        for s in (s for s in counts if rule_of(s) == "stream"):
            cand = np.flatnonzero(left & stream[idx])
            take = cand[np.argsort(u_pick[idx][cand], kind="stable")][:counts[s]]
            out[idx[take]] = s
            left[take] = False
            counts[s] -= len(take)
        for s in (s for s in counts if rule_of(s) == "gorge"):
            cand = np.flatnonzero(left)
            key = (gorge[idx][cand] * 1000.0 - ridge[idx][cand] * 10000.0 + imi[idx][cand]
                   + u_pick[idx][cand])
            take = cand[np.argsort(-key, kind="stable")][:counts[s]]
            out[idx[take]] = s
            left[take] = False
            counts[s] = 0
        # the rest by rank. a stream species short of buffer trees falls here with the wettest optimum
        ranked = [(s, n_) for s, n_ in counts.items() if n_ > 0 and rule_of(s) != "gorge"]
        if not ranked:
            continue
        rest = np.flatnonzero(left)
        lam = N.N2_LAMBDA
        score = (lam * _unit_rank(imi[idx][rest]) + (1 - lam) * _unit_rank(u_rank[idx][rest])
                 + N.N2_JITTER * (u_jit[idx][rest] - 0.5))
        order = rest[np.argsort(score, kind="stable")]

        def optimum(s):
            v = table[T.SPECIES[s]]["optimum_imi"]
            return 1e9 if v is None else v
        ranked.sort(key=lambda p: (optimum(p[0]), p[0]))
        _take_into(out, idx, order, ranked)
    return out


def _take_into(out: np.ndarray, idx: np.ndarray, order: np.ndarray, quotas: list[tuple[int, int]]) -> None:
    pos = 0
    for s, n in quotas:
        out[idx[order[pos:pos + n]]] = s
        pos += n


def stream_mask(lines: list, shape: tuple[int, int], transform) -> np.ndarray:
    """the cells whose centre is within N2_STREAM_BUFFER_M of a mapped flowline."""
    polys = [g.buffer(N.N2_STREAM_BUFFER_M) for g in lines if g is not None and not g.is_empty]
    return polygon_mask(polys, shape, transform)
