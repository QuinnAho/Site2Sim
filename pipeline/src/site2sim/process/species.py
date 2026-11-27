"""species picker 1: a species group per tree, drawn with the seed from its forest group's mix. pure.

open data gives no species per tree at 1 m (docs/03 research, route line 4), so each tree gets a
seeded draw from the mix of its forest type group, or of the biome's group where the forest type
map names none.
"""

from __future__ import annotations

import numpy as np

from site2sim.process import tree_tuning as T

NAME = "class_mix"
VERSION = 1


def forest_group(forest_type: np.ndarray, biome: np.ndarray | None) -> np.ndarray:
    """the forest type group code that sets a cell's mix and target density."""
    ft = forest_type.astype(np.int64)
    if biome is None:
        fallback = np.full(ft.shape, T.DEFAULT_GROUP, np.int64)
    else:
        keys = np.array(sorted(T.BIOME_TO_GROUP), np.int64)
        vals = np.array([T.BIOME_TO_GROUP[k] for k in keys], np.int64)
        b = biome.astype(np.int64)
        pos = np.clip(np.searchsorted(keys, b), 0, len(keys) - 1)
        fallback = np.where(keys[pos] == b, vals[pos], T.DEFAULT_GROUP)
    return np.where(np.isin(ft, list(T.MIX)), ft, fallback)


def draw(groups: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """an index into T.SPECIES per tree. integers, so the draw is the same on every machine."""
    u = rng.integers(0, T.MIX_TOTAL, size=len(groups))
    out = np.zeros(len(groups), np.int64)
    for g, mix in T.MIX.items():
        sel = groups == g
        names = list(mix)
        cum = np.cumsum([mix[n] for n in names])
        out[sel] = np.array([T.SPECIES.index(n) for n in names])[np.searchsorted(cum, u[sel], side="right")]
    return out
