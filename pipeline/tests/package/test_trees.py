"""the tree table, worked by hand: tops, flats, thinning, the fill, crowns, species and the seed."""

import numpy as np
from rasterio.transform import Affine

from site2sim.process import species as sp
from site2sim.process import tree_fill as fill
from site2sim.process import tree_tops as tops
from site2sim.process import tree_tuning as T
from site2sim.process.site_grid import SiteGrid
from site2sim.process.trees import csv_text, tree_table


def bump(shape, r, c, h, width=3.0):
    y, x = np.mgrid[0 : shape[0], 0 : shape[1]]
    return h * np.exp(-((y - r) ** 2 + (x - c) ** 2) / (2 * width**2))


def test_two_bumps_give_two_tops_at_their_peaks():
    # two crowns 20 m and 15 m tall, 12 cells apart: each is the highest in its 2 m window
    a = (bump((40, 40), 10, 10, 20.0) + bump((40, 40), 22, 22, 15.0)).astype(np.float32)
    idx = tops.find_tops(a, 1.0)
    got = [tuple(map(int, divmod(i, 40))) for i in idx]
    print(got, a.ravel()[idx])
    assert got == [(10, 10), (22, 22)]


def test_a_flat_top_is_one_tree_at_its_middle():
    # a 3 x 5 flat of 22 m (whole metres, as the source gives) on 10 m ground: one top, the flat's
    # middle cell (6, 7). the 10 m ground is a flat too, but it is 10 m and the window sees the crown
    a = np.full((14, 14), 10.0, np.float32)
    a[5:8, 5:10] = 22.0
    T_sigma = T.SMOOTH_SIGMA_CELLS
    try:
        T.SMOOTH_SIGMA_CELLS = 0.0  # no smoothing, so the flat stays flat
        idx = tops.find_tops(a, 1.0)
    finally:
        T.SMOOTH_SIGMA_CELLS = T_sigma
    got = [tuple(map(int, divmod(i, 14))) for i in idx]
    print(got)
    # the ground flat beyond the crown's 2 m window is one connected ring, so it gives one more top
    assert len(got) == 2 and (6, 7) in got


def test_collapse_keeps_the_cell_nearest_the_middle():
    cand = np.zeros((5, 7), bool)
    cand[2, 1:6] = True  # a run of 5: the middle is (2, 3)
    cand[0, 0] = True  # a lone cell stays
    got = [tuple(map(int, divmod(i, 7))) for i in tops.collapse_flats(cand)]
    print(got)
    assert got == [(0, 0), (2, 3)]


def test_thin_drops_the_lower_of_a_close_pair():
    # points 1 cell apart with spacing 2: the lower (5 m) goes. the far one stays
    rc = np.array([[0, 0], [0, 1], [5, 5]])
    keep = tops.thin(rc, np.array([10.0, 5.0, 7.0]), 2.0)
    print(keep)
    assert keep.tolist() == [True, False, True]


def test_crowns_are_capped_by_the_neighbour():
    # 20 m tall: 0.2 x 20 = 4 m. a neighbour 5 m away caps it at 0.6 x 5 = 3 m. alone, 4 m
    xy = np.array([[0.0, 0.0], [5.0, 0.0]])
    print(tops.crowns(xy, np.array([20.0, 20.0]), xy), tops.crowns(xy[:1], np.array([20.0]), xy[:1]))
    assert tops.crowns(xy, np.array([20.0, 20.0]), xy).tolist() == [3.0, 3.0]
    assert tops.crowns(xy[:1], np.array([20.0]), xy[:1]).tolist() == [4.0]


def test_quotas_from_canopy_area():
    # 100 x 100 cells at 1 m = 1 ha, all group 500, 130 per ha, 10 detected -> need 120
    group = np.full((100, 100), 500)
    q = fill.quotas(group, np.ones((100, 100), bool), np.arange(10), 1.0)
    print(q)
    assert q[500]["target"] == 130 and q[500]["need"] == 120 and q[500]["canopy_ha"] == 1.0


def test_fill_keeps_its_spacing_and_stays_off_blocked_cells():
    allowed = np.ones((60, 60), bool)
    allowed[:, 30:] = False  # the east half is a lake
    group = np.full((60, 60), 500)
    got = fill.place(allowed, group, np.array([], np.int64), {500: 500}, 1.0, np.random.default_rng(1))
    rc = np.column_stack(np.divmod(got, 60))
    d = np.hypot(*(rc[:, None, :] - rc[None, :, :]).transpose(2, 0, 1))
    np.fill_diagonal(d, np.inf)
    print(len(got), "placed, closest", d.min(), "max col", rc[:, 1].max())
    # 1800 open cells cannot hold 500 trees 4 m apart, so it stops when no cell is left
    assert 0 < len(got) < 500
    assert d.min() > T.FILL_SPACING_M
    assert rc[:, 1].max() < 30


def test_filled_heights_never_rise_above_the_canopy():
    c = np.full(1000, 20.0)
    h = fill.heights(c, np.random.default_rng(2))
    print(h.min(), h.max())
    # 20 x (1 - 0.15) = 17 at the lowest
    assert (h <= 20.0).all() and (h >= 17.0).all()


def test_forest_group_falls_back_to_the_biome():
    # 500 stays. 0 with a mesophytic biome (7321) -> 800. 0 with an unknown biome -> the default 500
    g = sp.forest_group(np.array([500, 0, 0]), np.array([7303, 7321, 1]))
    print(g)
    assert g.tolist() == [500, 800, T.DEFAULT_GROUP]


def test_every_mix_sums_to_the_total_and_names_known_species():
    for g, mix in T.MIX.items():
        print(g, sum(mix.values()))
        assert sum(mix.values()) == T.MIX_TOTAL and set(mix) <= set(T.SPECIES)
    assert set(T.BIOME_TO_GROUP.values()) | {T.DEFAULT_GROUP} <= set(T.MIX)


def test_species_draw_follows_the_mix():
    # 20000 trees of group 100: pine is 700 of 1000, so about 70 percent
    s = sp.draw(np.full(20000, 100), np.random.default_rng(5))
    share = float(np.mean(s == T.SPECIES.index("pine")))
    print("pine share", share)
    assert abs(share - 0.7) < 0.02


def small_forest():
    rng = np.random.default_rng(0)
    canopy = np.zeros((80, 80), np.float32)
    for _ in range(25):
        r, c = rng.integers(5, 75, 2)
        canopy = np.maximum(canopy, bump((80, 80), r, c, float(rng.uniform(15, 25)), 3.0).astype(np.float32))
    canopy[canopy < 3] = 0
    grid = SiteGrid(80, 80, Affine(1.0, 0, -40.0, 0, -1.0, 40.0), "EPSG:32617")
    blocked = np.zeros((80, 80), bool)
    blocked[38:42, :] = True  # a road east-west through the middle
    height = np.full((80, 80), 250.0, np.float32)
    return canopy, height, blocked, grid


def test_same_seed_same_table_other_seed_moves_only_the_fill_and_species():
    canopy, height, blocked, grid = small_forest()
    # the tops and the fill: the crown module has no fill (test_tree_crowns.py)
    a = tree_table(canopy, height, None, None, blocked, grid, 1, crowns=False)
    b = tree_table(canopy, height, None, None, blocked, grid, 1, crowns=False)
    c = tree_table(canopy, height, None, None, blocked, grid, 2, crowns=False)
    det_a, det_c = a.origin == 0, c.origin == 0
    print(len(a), "trees,", int(det_a.sum()), "detected;", len(c), "with seed 2")
    assert csv_text(a) == csv_text(b)
    for col in ("east", "north", "height", "crown", "cell"):
        assert np.array_equal(getattr(a, col)[det_a], getattr(c, col)[det_c]), col
    assert not np.array_equal(a.east[~det_a][:10], c.east[~det_c][:10])
    assert not np.array_equal(a.species[det_a], c.species[det_c])


def test_filled_trees_avoid_the_road_and_keep_the_spacing():
    canopy, height, blocked, grid = small_forest()
    t = tree_table(canopy, height, None, None, blocked, grid, 3, crowns=False)
    filled = t.origin == 1
    xy = np.column_stack([t.east, t.north])
    d = np.hypot(*(xy[:, None, :] - xy[None, :, :]).transpose(2, 0, 1))
    np.fill_diagonal(d, np.inf)
    print(int(filled.sum()), "filled, closest pair", round(float(d.min()), 3), "m")
    assert filled.any()
    assert not blocked.ravel()[t.cell[filled]].any()
    assert d.min() >= T.MIN_SPACING_M


def test_csv_is_in_engine_units():
    canopy, height, blocked, grid = small_forest()
    t = tree_table(canopy, height, None, None, blocked, grid, 1)
    line = csv_text(t).splitlines()[1].split(",")
    print(line, t.east[0], t.north[0])
    # x = east * 100, y = -north * 100, z = 250 m ground -> 25000 cm
    assert float(line[2]) == round(t.east[0] * 100, 1)
    assert float(line[3]) == round(-t.north[0] * 100, 1)
    assert float(line[4]) == 25000.0
