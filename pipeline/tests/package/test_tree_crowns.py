"""the crown module on canopies made by hand: one tree per crown, its height and crown radius, a split, a
merge by the saddle rule, a flat-topped crown kept whole, and the switch back to the old table."""

import hashlib

import numpy as np
import pytest
from pkg_helpers import GOLDEN
from rasterio.transform import Affine

import site2sim.process  # noqa: F401  (the package's import order: process before validate)
from site2sim.process import tree_crowns as tc
from site2sim.process.site_grid import SiteGrid
from site2sim.process.trees import csv_text, tree_table
from site2sim.validate.subject import SitePackage
from site2sim.validate.tree_checks import crown_problems, disc_cover_grid, rebuild

# unreal/trees.csv of the golden gorge as main built it at 08842dd (the tops and the fill), 202 rows
MAIN_GOLDEN_CSV_SHA256 = "e33a8899df1473a8523c73366f1a6f5344b1cfd5dfc59a4ce96d5c79dafdaf63"


def dome(shape, r0, c0, radius, h, rim=0.7):
    """a crown: h at the middle, falling to rim x h at its edge (a sphere's cap), 0 outside, in whole metres
    as the canopy source gives."""
    y, x = np.mgrid[0 : shape[0], 0 : shape[1]]
    d = np.hypot(y - r0, x - c0)
    z = np.where(d <= radius, h * (rim + (1 - rim) * np.sqrt(np.clip(1 - (d / radius) ** 2, 0, 1))), 0)
    return np.round(z).astype(np.float32)


def run(canopy):
    cr = tc.delineate(canopy, np.zeros(canopy.shape, bool), 1.0)
    rc = [tuple(map(int, divmod(int(i), canopy.shape[1]))) for i in cr.tops]
    h = canopy.ravel()[cr.tops]
    print("counts", cr.counts)
    print("tops", rc, "heights", h.tolist(), "radius", np.round(cr.radius, 2).tolist())
    return cr, rc, h


@pytest.mark.parametrize("radius,h", [(3.0, 16.0), (5.0, 24.0), (6.5, 30.0)])
def test_a_lone_crown_is_one_tree_of_its_height_and_radius(radius, h):
    # a crown under its cap (0.25 h: 4, 6 and 7.5 m) on bare ground: one tree at its middle, the canopy's
    # height there (within 0.5 m) and a radius of sqrt(area / pi) within 15 percent of the drawn one
    a = dome((40, 40), 20, 20, radius, h)
    cr, rc, got_h = run(a)
    assert len(rc) == 1
    assert abs(rc[0][0] - 20) <= 1 and abs(rc[0][1] - 20) <= 1
    assert abs(float(got_h[0]) - h) <= 0.5
    assert abs(cr.radius[0] - radius) / radius <= 0.15
    assert not cr.gap.any()


def test_two_touching_crowns_of_different_heights_split():
    # a 25 m crown of radius 5 and an 18 m one of radius 4.5 (its cap), falling to 0.3 of their height at the
    # edge, 9 m apart: they touch over 0.5 m, and the valley between (about 8 m) is far under 90 percent of
    # the lower top, so two trees, each its own height
    hi, lo = dome((40, 50), 20, 18, 5.0, 25.0, rim=0.3), dome((40, 50), 20, 27, 4.5, 18.0, rim=0.3)
    a = np.maximum(hi, lo)
    cr, rc, h = run(a)
    assert len(rc) == 2
    assert sorted(h.tolist()) == [18.0, 25.0]
    assert cr.counts["merged"] == 0
    # each crown is near the part of it seen from above that the cap keeps (cells at least 0.45 of its
    # height): the taller keeps its disc, the lower one loses the overlap. sqrt(that area / pi), within 15%
    seen = {25.0: float(((hi >= 0.45 * 25) & (hi >= lo)).sum()),
            18.0: float(((lo >= 0.45 * 18) & (lo > hi)).sum())}
    want = [np.sqrt(seen[float(x)] / np.pi) for x in h]
    print("seen radius", np.round(want, 2))
    assert all(abs(r - w) / w <= 0.15 for r, w in zip(cr.radius, want, strict=True))


def test_a_low_lobe_on_a_crown_merges_by_the_saddle_rule():
    # a 32 m crown of radius 5 with a 28 m lobe of radius 3 on its flank, 7.75 m out. the lobe is a top of
    # its own, but the dip between is 26 m in whole metres, over 90 percent of the lobe's top once smoothed,
    # so the two segments merge into one tree at the main top
    a = np.maximum(dome((40, 40), 20, 14, 5.0, 32.0, rim=0.8), dome((40, 40), 20, 21.75, 3.0, 28.0, rim=0.9))
    print("profile", a[20, 14:26].tolist())
    cr, rc, h = run(a)
    assert cr.counts["tops"] == 2 and cr.counts["merged"] == 1
    assert len(rc) == 1 and rc[0] == (20, 14) and float(h[0]) == 32.0


def test_a_big_flat_topped_crown_is_not_split_into_many():
    # a 28 m crown of radius 6.5 whose middle is one 28 m flat of radius 4, whole metres: one tree
    a = dome((40, 40), 20, 20, 6.5, 28.0, rim=0.8)
    y, x = np.mgrid[0:40, 0:40]
    a[np.hypot(y - 20, x - 20) <= 4] = 28.0
    cr, rc, h = run(a)
    assert len(rc) == 1 and float(h[0]) == 28.0
    assert abs(cr.radius[0] - 6.5) / 6.5 <= 0.15


def test_a_wide_crown_is_capped_and_the_rest_gets_trees():
    # a 12 m flat-topped stand 30 m across, one top: the first crown is capped at 0.25 x 12 = 3 m, and the
    # leftover canopy around it gets trees of its own, none past its cap, together covering most of it
    a = np.zeros((50, 50), np.float32)
    y, x = np.mgrid[0:50, 0:50]
    a[np.hypot(y - 25, x - 25) <= 15] = 12.0
    a[25, 25] = 13.0
    cr, rc, h = run(a)
    cap = tc.cap_radius(h.astype(np.float64))
    cover = cr.counts["cover"]
    print("trees", len(rc), "gap", int(cr.gap.sum()), "cover", round(cover, 3))
    # the flat middle is a top of its own beside the 13 m cell, so one or two tops, the rest leftover trees
    assert len(rc) > 2 and cr.gap.sum() >= len(rc) - 2
    assert (cr.radius <= cap + 1e-9).all()
    # a flat disc tiles badly into round crowns: its rim is slivers. 90 percent here, the check's 95 on sites
    assert cover >= 0.9


def test_trees_keep_the_spacing_and_stand_on_canopy():
    rng = np.random.default_rng(3)
    a = np.zeros((90, 90), np.float32)
    for _ in range(40):
        r, c = rng.integers(6, 84, 2)
        a = np.maximum(a, dome((90, 90), r, c, float(rng.uniform(3, 6)), float(rng.uniform(14, 28))))
    cr = tc.delineate(a, np.zeros(a.shape, bool), 1.0)
    rc = np.column_stack(np.divmod(cr.tops, 90)).astype(float)
    d = np.hypot(*(rc[:, None, :] - rc[None, :, :]).transpose(2, 0, 1))
    np.fill_diagonal(d, np.inf)
    print(len(rc), "trees, closest", d.min(), "cover", round(cr.counts["cover"], 3))
    assert d.min() >= 2.0
    assert (a.ravel()[cr.tops] >= 3.0).all()
    # every crown is its own label, holding its own top
    assert (cr.labels.ravel()[cr.tops] == np.arange(1, len(rc) + 1)).all()


def test_a_leftover_tree_never_stands_on_a_blocked_cell():
    a = np.zeros((50, 50), np.float32)
    y, x = np.mgrid[0:50, 0:50]
    a[np.hypot(y - 25, x - 25) <= 15] = 12.0
    a[25, 25] = 13.0
    blocked = np.zeros(a.shape, bool)
    blocked[:, 30:34] = True  # a road under the stand's east side
    cr = tc.delineate(a, blocked, 1.0)
    print("gap trees", int(cr.gap.sum()), "on the road", int(blocked.ravel()[cr.tops[cr.gap]].sum()))
    assert cr.gap.any() and not blocked.ravel()[cr.tops[cr.gap]].any()


def test_crown_problems_pass_a_true_table_and_fail_a_doubled_radius():
    h = np.array([20.0, 12.0])
    r = np.array([4.0, 2.5])
    ok, m = crown_problems(h, r, 0.97)
    bad, _ = crown_problems(h, 2 * r, 0.97)
    low, _ = crown_problems(h, r, 0.5)
    print(ok, m, bad, low)
    assert ok == [] and len(bad) == 2 and len(low) == 1


def test_disc_cover_counts_cell_centres_inside_a_disc():
    # one disc of radius 1.5 m at the middle of a 5 x 5 metre grid: the 9 cells within 1.5 of it, of 25
    tr = Affine(1.0, 0, 0.0, 0, -1.0, 5.0)
    ok = np.ones((5, 5), bool)
    got = disc_cover_grid(np.array([2.5]), np.array([2.5]), np.array([1.5]), ok, tr)
    print(got)
    assert got == 9 / 25


def test_the_switch_off_gives_mains_table_byte_for_byte():
    # the golden gorge's layers, rebuilt with the crown module off: the csv main wrote, to the byte
    pkg = SitePackage(GOLDEN / "expected")
    t = rebuild(pkg, pkg.request.seed, crowns=False)
    got = hashlib.sha256(csv_text(t).encode("utf-8")).hexdigest()
    print(len(t), "rows", got)
    assert len(t) == 202 and got == MAIN_GOLDEN_CSV_SHA256


def test_the_switch_picks_the_module():
    # a 12 m stand 50 m across with one top: the crown module gives crowns only, the old one fills it to
    # 130 per hectare
    y, x = np.mgrid[0:60, 0:60]
    a = np.where(np.hypot(y - 30, x - 30) <= 25, 12.0, 0.0).astype(np.float32)
    a[30, 30] = 13.0
    grid = SiteGrid(60, 60, Affine(1.0, 0, -30.0, 0, -1.0, 30.0), "EPSG:32617")
    args = (a, np.full(a.shape, 250.0, np.float32), None, None, np.zeros(a.shape, bool), grid, 1)
    on = tree_table(*args, crowns=True)
    off = tree_table(*args, crowns=False)
    print("on", len(on), on.crowns, "off", len(off), int((off.origin == 1).sum()), "filled")
    # the leftover-round trees are deduced, so they are marked filled, and the top finder's are detected
    assert on.crowns is not None and on.crowns["trees"] == len(on)
    assert int((on.origin == 1).sum()) == on.crowns["gap_tops"] and (on.origin == 0).any()
    assert off.crowns is None and (off.origin == 1).any()


def test_a_leftover_tree_on_a_70_degree_face_is_dropped_and_a_top_finder_tree_is_not():
    # the same stand on a ground that rises 2.75 m a metre (70 degrees) everywhere: no stable ground is
    # in reach, so the cliff rules drop every leftover tree and leave the top finder's tree where it is
    y, x = np.mgrid[0:60, 0:60]
    a = np.where(np.hypot(y - 30, x - 30) <= 25, 12.0, 0.0).astype(np.float32)
    a[30, 30] = 13.0
    ground = (250.0 + x * np.tan(np.radians(70.0))).astype(np.float32)
    grid = SiteGrid(60, 60, Affine(1.0, 0, -30.0, 0, -1.0, 30.0), "EPSG:32617")
    args = (a, ground, None, None, np.zeros(a.shape, bool), grid, 1)
    flat = tree_table(*args, crowns=True, nature=False)
    cliff = tree_table(*args, crowns=True, nature=True)
    print("rules off", len(flat), int((flat.origin == 1).sum()), "leftover; rules on", len(cliff))
    assert (flat.origin == 1).sum() > 5 and (flat.origin == 0).any()
    assert len(cliff) == int((flat.origin == 0).sum()) and (cliff.origin == 0).all()
    assert cliff.cliffs["dropped"] == int((flat.origin == 1).sum())
    assert (cliff.rule == 2).all()  # the top finder's trees stay put, marked unmoved
