"""the cliff rules n1 and n5, worked by hand on a 20 x 20 grid of 1 m cells, and their check.

the grid's west edge is -10 m and its north edge 10 m, so cell (r, c) has its centre at east -9.5 + c, north
9.5 - r. columns 0 to 9 are flat, 10 to 14 a 50 degree slope, 15 to 19 a 70 degree face.
"""

import numpy as np
from rasterio.transform import Affine

from site2sim.process import nature_cliffs as NC
from site2sim.process import nature_tuning as N
from site2sim.process import tree_tuning as T
from site2sim.process.site_grid import SiteGrid
from site2sim.process.trees import CSV_COLUMNS, csv_text, tree_table
from site2sim.validate.tree_checks import cliff_problems

TR = Affine(1.0, 0, -10.0, 0, -1.0, 10.0)


def cliff():
    slope = np.zeros((20, 20), np.float32)
    slope[:, 10:15] = 50.0
    slope[:, 15:] = 70.0
    return slope


def centre(r, c):
    return -9.5 + c, 9.5 - r


def run(trees, free=None, canopy=None):
    """trees: (origin, (row, col), height, crown) each, scale 1."""
    origin = np.array([t[0] for t in trees])
    e, n = np.array([centre(*t[1]) for t in trees]).T
    h = np.array([t[2] for t in trees], float)
    cr = np.array([t[3] for t in trees], float)
    free = np.ones((20, 20), bool) if free is None else free
    canopy = np.full((20, 20), 20.0, np.float32) if canopy is None else canopy
    out = NC.apply(origin, e, n, h, cr, np.ones(len(trees)), cliff(), TR, free, canopy)
    print("keep", out.keep, "rule", out.rule, "trunk", np.round(out.trunk_east, 3),
          np.round(out.trunk_north, 3), "lean", np.round(out.lean_deg, 4), "toward",
          np.round(out.lean_toward_deg, 3))
    return out


def test_the_footprint_reads_the_steepest_cell_under_the_trunk():
    # a trunk at east -0.5 (column 9) has its circle out to -0.1, still column 9: flat. at east -0.3 the
    # circle reaches 0.1, column 10: 50 degrees
    s = NC.footprint_slope(cliff(), TR, np.array([-0.5, -0.3]), np.array([0.5, 0.5]), 0.4)
    print(s)
    assert s.tolist() == [0.0, 50.0]


def test_a_detected_tree_on_a_slope_leans_from_the_nearest_stable_ground():
    # 20 m tall, crown 5 m, at column 12 (east 2.5). reach min(5, 20 tan 25 = 9.33) = 5. the nearest flat
    # trunk is column 9, 3 m west: lean atan(3 / 20) = 8.5308 degrees, toward the top, due east
    out = run([(0, (10, 12), 20.0, 5.0)])
    assert out.keep.all() and out.rule[0] == NC.MOVED
    assert (out.trunk_east[0], out.trunk_north[0]) == (-0.5, -0.5)
    assert (out.east[0], out.north[0]) == (2.5, -0.5)
    assert abs(out.lean_deg[0] - np.degrees(np.arctan(3 / 20))) < 1e-9
    assert abs(out.lean_deg[0] - 8.5308) < 1e-4
    assert out.lean_toward_deg[0] == 90.0
    assert out.move_m[0] == 3.0


def test_a_trunk_keeps_two_metres_from_every_other_trunk():
    # a flat tree already stands at (-0.5, -0.5). (-0.5, 0.5) is 1 m from it, so the next nearest is
    # (-0.5, 1.5) or (-0.5, -2.5), both sqrt(13) = 3.606 m away. ties go to the lower row: row 8, north 1.5
    out = run([(0, (10, 12), 20.0, 5.0), (0, (10, 9), 20.0, 5.0)])
    assert out.rule.tolist() == [NC.MOVED, NC.NONE]
    assert (out.trunk_east[0], out.trunk_north[0]) == (-0.5, 1.5)
    assert abs(out.move_m[0] - np.sqrt(13)) < 1e-12
    assert np.hypot(out.trunk_east[0] - -0.5, out.trunk_north[0] - -0.5) >= T.MIN_SPACING_M


def test_a_filled_tree_moves_whole_and_one_on_a_face_is_dropped():
    # filled at column 11 (50 degrees), crown 3: column 9 is 2 m west, the whole tree goes there, no lean.
    # filled at column 16 (70 degrees, over 60): dropped by n5 before n1 looks at it
    out = run([(1, (5, 11), 18.0, 3.0), (1, (10, 16), 18.0, 8.0)])
    assert out.keep.tolist() == [True, False]
    assert (out.dropped_n5, out.dropped_n1) == (1, 0)
    assert (out.east[0], out.north[0]) == (out.trunk_east[0], out.trunk_north[0]) == (-0.5, 4.5)
    assert out.lean_deg[0] == 0.0 and out.rule[0] == NC.MOVED


def test_a_detected_tree_on_a_face_is_never_dropped():
    # 70 degrees is over the n5 limit, but a detected tree only moves: column 9 is 7 m from column 16, so with
    # crown 8 and 20 m tall (reach 8) it moves 7 m, lean atan(7 / 20) = 19.29 degrees
    out = run([(0, (10, 16), 20.0, 8.0)])
    assert out.keep.all() and out.rule[0] == NC.MOVED
    assert abs(out.lean_deg[0] - np.degrees(np.arctan(7 / 20))) < 1e-9


def test_no_stable_ground_in_reach_leaves_a_detected_tree_and_drops_a_filled_one():
    # crown 1 m: column 9 is 2 m or more away from column 11. a 4 m detected tree with crown 5 reaches only
    # 4 tan 25 = 1.87 m, under the 3 m to column 9: the lean cap holds it
    out = run([(0, (2, 11), 20.0, 1.0), (1, (6, 11), 18.0, 1.0), (0, (14, 12), 4.0, 5.0)])
    assert out.keep.tolist() == [True, False, True]
    assert out.rule[[0, 2]].tolist() == [NC.UNMOVED, NC.UNMOVED]
    assert (out.dropped_n5, out.dropped_n1) == (0, 1)
    assert (out.trunk_east[[0, 2]] == out.east[[0, 2]]).all() and (out.lean_deg == 0).all()


def test_a_filled_tree_only_moves_where_the_fill_allows_it():
    # column 9 blocked (a road) and column 8 canopy 30 m, so an 18 m tree would be under 30 * 0.85 there.
    # column 7, 4 m away, is past the 3 m crown: dropped. with column 8 at 20 m it goes to column 8, 3 m
    free = np.ones((20, 20), bool)
    free[:, 9] = False
    canopy = np.full((20, 20), 20.0, np.float32)
    canopy[:, 8] = 30.0
    out = run([(1, (5, 11), 18.0, 3.0)], free=free, canopy=canopy)
    assert out.keep.tolist() == [False] and out.dropped_n1 == 1
    canopy[:, 8] = 20.0
    out = run([(1, (5, 11), 18.0, 3.0)], free=free, canopy=canopy)
    assert (out.east[0], out.north[0]) == (-1.5, 4.5)


def cliff_forest():
    """crowns 12 m apart (crown 4 m) on a flat (columns under 30), a 50 degree slope (30 to 39) and a 70
    degree face (40 on), over a 10 m canopy the fill fills. real heights, so the slope is the grid's own: the
    ground rises 1.19 m per metre then 2.75 m per metre. column 30 reads 30.8 degrees, still stable, column
    31 reads 50, so a crown at column 33 roots 3 or 4 m west, as its trunk circle reaches column 31 or not."""
    yy, xx = np.mgrid[0:60, 0:60]
    canopy = np.full((60, 60), 10.0)
    for r in (8, 20, 32, 44, 54):
        for c in (21, 33, 45):
            canopy = np.maximum(canopy, 20.0 * np.exp(-((yy - r) ** 2 + (xx - c) ** 2) / (2 * 2.5**2)))
    canopy = canopy.astype(np.float32)
    x = np.arange(60, dtype=np.float64)
    ground = 200 + np.where(x < 30, 0, np.tan(np.radians(50)) * (x - 30))
    ground = np.where(x < 40, ground, ground[40] + np.tan(np.radians(70)) * (x - 40))
    height = np.tile(ground, (60, 1)).astype(np.float32)
    grid = SiteGrid(60, 60, Affine(1.0, 0, -30.0, 0, -1.0, 30.0), "EPSG:32617")
    return canopy, height, np.zeros((60, 60), bool), grid


def test_the_table_keeps_every_survivors_draws_and_numbers_the_rows_again():
    canopy, height, blocked, grid = cliff_forest()
    # the tops and the fill, so there are filled trees for the rules to drop
    on = tree_table(canopy, height, None, None, blocked, grid, 1, nature=True, crowns=False)
    off = tree_table(canopy, height, None, None, blocked, grid, 1, nature=False, crowns=False)
    print(len(off), "trees with the rules off,", len(on), "on,", on.cliffs)
    assert on.cliffs["moved"] > 0 and on.cliffs["dropped"] > 0
    assert len(off) - len(on) == on.cliffs["dropped"]
    # detected come first and are never dropped, so their rows line up and their tops are the measured ones
    det = int((off.origin == 0).sum())
    assert (on.origin[:det] == 0).all() and (on.origin[det:] == 1).all()
    assert np.array_equal(on.east[:det], off.east[:det]) and np.array_equal(on.north[:det], off.north[:det])
    # every survivor keeps its variant, yaw and scale: each yaw is its own random number, so it finds its row
    row = {float(y): i for i, y in enumerate(off.yaw_deg)}
    idx = np.array([row[float(y)] for y in on.yaw_deg])
    assert np.array_equal(on.scale, off.scale[idx]) and list(on.variant) == list(off.variant[idx])
    assert np.array_equal(on.species, off.species[idx]) and np.array_equal(on.height, off.height[idx])
    # an unmoved row is the rules-off row exactly, base and all
    same = on.rule == NC.NONE
    assert np.array_equal(on.base[same], off.base[idx][same])
    # the csv names the six new columns last, ids are a row count, and the rule column reads back
    lines = csv_text(on).splitlines()
    assert lines[0].split(",") == list(CSV_COLUMNS)
    assert [int(r.split(",")[0]) for r in lines[1:]] == list(range(len(on)))
    assert sum(r.endswith(",n1_moved") for r in lines[1:]) == on.cliffs["moved"]


def test_the_check_passes_the_true_table_and_fails_a_trunk_left_on_the_cliff():
    canopy, height, blocked, grid = cliff_forest()
    on = tree_table(canopy, height, None, None, blocked, grid, 1)
    off = tree_table(canopy, height, None, None, blocked, grid, 1, nature=False)
    from site2sim.process import slope as slope_layer

    slope = slope_layer.derive({"height": height}, 1.0)
    t = {"origin": np.array(["detected" if o == 0 else "filled" for o in on.origin], dtype=object),
         "rule": np.array([NC.RULES[r] for r in on.rule], dtype=object), "east_m": on.east,
         "north_m": on.north, "height_m": on.height, "trunk_east_m": on.trunk_east,
         "trunk_north_m": on.trunk_north, "lean_deg": on.lean_deg}
    off_top = np.column_stack([off.east, off.north])[off.origin == 0]
    problems, m = cliff_problems(t, on.scale, slope, grid.transform, off_top, len(off), on.cliffs)
    print(problems, m)
    assert problems == []
    lean = (t["rule"] == "n1_moved") & (t["origin"] == "detected")
    assert lean.any()
    bad = {**t, "trunk_east_m": np.where(lean, on.east, on.trunk_east),
           "trunk_north_m": np.where(lean, on.north, on.trunk_north),
           "lean_deg": np.where(lean, 0.0, on.lean_deg)}
    problems, _ = cliff_problems(bad, on.scale, slope, grid.transform, off_top, len(off), on.cliffs)
    print(problems)
    assert any("moved trunks stand on ground over 45" in p for p in problems)


def test_the_switch_off_gives_the_old_table():
    canopy, height, blocked, grid = cliff_forest()
    keep = N.NATURE_CLIFFS_ON
    try:
        N.NATURE_CLIFFS_ON = False
        a = tree_table(canopy, height, None, None, blocked, grid, 1)
    finally:
        N.NATURE_CLIFFS_ON = keep
    print(a.cliffs)
    assert a.cliffs["moved"] == a.cliffs["dropped"] == 0 and (a.rule == 0).all()
    assert np.array_equal(a.trunk_east, a.east) and np.array_equal(a.trunk_base, a.base)
