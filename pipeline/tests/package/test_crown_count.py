"""lane tc step 7: the tile pick of the DeepForest cross check, worked by hand. DeepForest itself is not
needed here: it lives in the `crowns` group, out of the gate."""

import numpy as np
from rasterio.transform import Affine

from site2sim.checks.crown_count import pick_tiles, tile_bounds, tile_stats


def test_four_different_tiles_by_their_rule():
    # six tiles: f1..f4 forest, e an edge (cover 0.52), o open. gentle forest is slope at or under the
    # median of the forest's (10, 12, 30, 40 -> index 2 of the sorted list, 30)
    s = [
        {"r0": 0, "c0": 0, "cover": 0.95, "slope_deg": 10, "canopy_m": 25, "ground_m": 300},  # f1, high
        {"r0": 0, "c0": 1, "cover": 0.99, "slope_deg": 12, "canopy_m": 28, "ground_m": 250},  # f2, full, tall
        {"r0": 0, "c0": 2, "cover": 0.90, "slope_deg": 30, "canopy_m": 20, "ground_m": 260},  # f3
        {"r0": 1, "c0": 0, "cover": 0.88, "slope_deg": 40, "canopy_m": 22, "ground_m": 240},  # f4, steepest
        {"r0": 1, "c0": 1, "cover": 0.52, "slope_deg": 15, "canopy_m": 18, "ground_m": 270},  # e
        {"r0": 1, "c0": 2, "cover": 0.10, "slope_deg": 5, "canopy_m": 8, "ground_m": 280},  # o
    ]
    p = pick_tiles(s)
    got = {k: (v["r0"], v["c0"]) for k, v in p.items()}
    print(got)
    assert got == {"gorge_slope": (1, 0), "ridge": (0, 0), "mixed_edge": (1, 1), "dense_canopy": (0, 1)}


def test_tile_stats_and_bounds_on_a_small_grid():
    # a 400 x 400 m grid at 1 m: four 200 m tiles. canopy 20 m on the west half, slope 10 everywhere
    canopy = np.zeros((400, 400), np.float32)
    canopy[:, :200] = 20.0
    st = tile_stats(canopy, np.full((400, 400), 10.0), np.zeros((400, 400)), 1.0)
    print([(x["r0"], x["c0"], x["cover"]) for x in st])
    assert [(x["r0"], x["c0"], x["cover"]) for x in st] == [(0, 0, 1.0), (0, 200, 0.0), (200, 0, 1.0),
                                                            (200, 200, 0.0)]
    tr = Affine(1.0, 0, -200.0, 0, -1.0, 200.0)
    assert tile_bounds(st[3], tr) == (0.0, -200.0, 200.0, 0.0)
