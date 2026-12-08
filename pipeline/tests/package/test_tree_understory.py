"""the understory (lane us) on a canopy made by hand: the count against the target, the spacing, the height
cap, the trunk distance, the clump share, no stem on a blocked cell, the seed, the density scale, the switch
off giving the fixture's table to the byte, and its check failing on a broken table."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
from pkg_helpers import GOLDEN
from rasterio.transform import Affine
from scipy import ndimage, spatial

import site2sim.process  # noqa: F401  (the package's import order: process before validate)
from site2sim.process import tree_understory as tu
from site2sim.process import understory_tuning as U
from site2sim.process.trees import csv_text
from site2sim.validate.subject import SitePackage
from site2sim.validate.tree_checks import rebuild, understory_problems

N = 120
TR = Affine(1.0, 0, 0.0, 0, -1.0, float(N))
PROBS = [0.0, 0.05, 0.25, 0.5, 0.75, 0.95, 1.0]
# 1000 thin and 200 thick stems a hectare, every one at 2 m or more, so the floor cuts nothing
STAND = {"probs": PROBS, "groups": {"other": {"classes": {
    "thin": {"per_ha": 1000.0, "height_m": [2, 3, 4, 5, 6, 7, 8],
             "species": {"maple": 0.5, "beech": 0.3, "other": 0.2}},
    "thick": {"per_ha": 200.0, "height_m": [4, 5, 6, 7, 8, 9, 10], "species": {"oak": 1.0}},
}}}}
# three variants that serve 1.75 to 12.6 m between them in the 0.7 to 1.4 band
VARIANTS = tu.Variants(["a", "b", "c"], np.array([2.5, 5.0, 9.0]), np.array([1.0, 2.0, 3.0]),
                       np.array([0, 0, 1]), ["european_beech", "norway_maple"])
GAPS = [(r, c) for r in (15, 45, 75, 105) for c in (15, 45, 75, 105)]


def scene():
    """a 20 m canopy 120 m square with 16 gaps of radius 5 m, a 6 m low stand in the south-west, a 4 row
    road across the middle (blocked) and canopy trunks every 6 m with crown radius 3 m off the gaps."""
    y, x = np.mgrid[0:N, 0:N]
    canopy = np.full((N, N), 20.0, np.float32)
    canopy[80:111, 0:41] = 6.0
    for r, c in GAPS:
        canopy[np.hypot(y - r, x - c) <= 5] = 0.0
    blocked = np.zeros((N, N), bool)
    blocked[58:62] = True
    tr_r, tr_c = np.mgrid[3:N:6, 3:N:6]
    on = canopy[tr_r, tr_c] >= 3
    te, tn = tr_c[on] + 0.5, N - (tr_r[on] + 0.5)
    group = np.full((N, N), 500, np.int64)
    return canopy, blocked, group, te.astype(float), tn.astype(float), np.full(on.sum(), 3.0)


def run(seed=7, scale=1.0, variants=VARIANTS):
    canopy, blocked, group, te, tn, tr_ = scene()
    u = tu.place_stems(canopy, blocked, group, TR, te, tn, tr_, STAND, variants, seed, scale, 2.0)
    print("counts", u.counts)
    return u, (canopy, blocked, te, tn, tr_)


def cells(u):
    return np.floor(N - u.north).astype(int), np.floor(u.east).astype(int)


def test_the_count_is_the_target_worked_by_hand():
    # forest ground is every cell but the 480 road cells: 13,920 m2, 1.392 ha. thin 1000 x 1.392 = 1392,
    # thick 200 x 1.392 = 278.4, so 1670. the module keeps its target exactly, no stem lacks a variant
    u, _ = run()
    assert u.counts["forest_ha"] == 1.392
    assert u.counts["target"] == 1670
    assert len(u) + u.counts["no_variant"] == 1670 and u.counts["no_variant"] == 0
    assert int((~u.thick).sum()) == 1392 and int(u.thick.sum()) == 278


def test_stems_keep_one_metre_apart():
    u, _ = run()
    xy = np.column_stack([u.east, u.north])
    nn = spatial.cKDTree(xy).query(xy, k=2)[0][:, 1]
    print("nearest neighbour min", nn.min(), "mean", nn.mean())
    assert nn.min() >= U.SPACING_M


def test_heights_stay_under_the_cap_and_over_the_floor():
    # the low stand is 6 m, so its stems stay at or under 0.7 x 6 = 4.2 m. under the 20 m canopy the cap is
    # 14 m, over every height the stand table gives
    u, (canopy, *_rest) = run()
    r, c = cells(u)
    top = ndimage.maximum_filter(canopy, 11, mode="nearest")[r, c]
    low = (r >= 86) & (r <= 104) & (c <= 34)
    print("low stand stems", int(low.sum()), "tallest there", u.height[low].max(), "floor", u.height.min())
    assert (u.height <= 0.7 * top + 1e-9).all() and u.height.min() >= 2.0
    assert low.sum() > 20 and u.height[low].max() <= 4.2 + 1e-9


def test_no_stem_stands_near_a_canopy_trunk():
    # crown radius 3, so no stem within 0.4 x 3 = 1.2 m of a trunk
    u, (_, _, te, tn, _) = run()
    d = spatial.cKDTree(np.column_stack([te, tn])).query(np.column_stack([u.east, u.north]))[0]
    print("closest stem to a trunk", d.min())
    assert d.min() >= 1.2


def test_sixty_percent_of_thin_stems_are_clumped_round_gaps():
    # at half density the gaps have room: round(0.6 x 696) = 418 of the 696 thin stems in clumps, each within
    # 4 m of a gap cell's centre (a gap's radius is 5 m, so 9 m from a gap's middle, plus half a cell)
    u, _ = run(scale=0.5)
    thin = ~u.thick
    share = float(u.clumped[thin].mean())
    d = spatial.cKDTree(np.array([(c + 0.5, N - r - 0.5) for r, c in GAPS])).query(
        np.column_stack([u.east, u.north])[u.clumped])[0]
    print("clumped share of thin", share, "farthest clumped from a gap middle", d.max())
    assert u.counts["clump_short"] == 0
    assert int(u.clumped.sum()) == 418 and abs(share - 418 / 696) < 1e-9
    assert d.max() <= 9.0 + 0.71 and not u.clumped[u.thick].any()


def test_full_gaps_hand_their_shortfall_to_the_scattered_stems():
    # at full density the 16 gaps cannot hold 835 clumped stems 1 m apart: the shortfall is counted and the
    # scattered thin stems make it up, so the thin count is still 1392
    u, _ = run()
    print("clump short", u.counts["clump_short"], "clumped", int(u.clumped.sum()))
    assert u.counts["clump_short"] > 0 and int(u.clumped.sum()) == 835 - u.counts["clump_short"]
    assert int((~u.thick).sum()) == 1392


def test_no_stem_on_a_blocked_cell():
    u, (_, blocked, *_r) = run()
    r, c = cells(u)
    print("stems on the road", int(blocked[r, c].sum()))
    assert not blocked[r, c].any()


def test_the_same_seed_gives_the_same_stems_and_another_does_not():
    a, _ = run(7)
    b, _ = run(7)
    c, _ = run(8)
    for f in ("east", "north", "height", "species", "variant", "scale", "yaw_deg"):
        assert np.array_equal(getattr(a, f), getattr(b, f))
    assert not np.array_equal(a.east[:50], c.east[:50])


def test_the_density_scale_scales_the_target():
    # 0.5: round(696) + round(139.2) = 835
    u, _ = run(scale=0.5)
    assert u.counts["target"] == 835 and len(u) == 835


def test_a_stem_no_variant_serves_is_dropped_and_counted():
    # one variant of 5 m serves 3.5 to 7 m: the rest go, counted, and every kept stem's scale is in the band
    one = tu.Variants(["b"], np.array([5.0]), np.array([2.0]), np.array([0]), ["norway_maple"])
    u, _ = run(variants=one)
    print("kept", len(u), "no variant", u.counts["no_variant"])
    assert len(u) + u.counts["no_variant"] == 1670 and u.counts["no_variant"] > 100
    assert ((u.scale >= 0.7) & (u.scale <= 1.4)).all() and np.allclose(u.height / 5.0, u.scale)


def real_variants():
    rule = Path(tu.__file__).resolve().parents[1] / "rules" / "land_use.json"
    return tu.variants_from(json.loads(rule.read_text(encoding="utf-8"))["trees"]["assets"])


def test_every_height_the_stand_table_can_give_gets_a_variant_but_one_hole():
    # heights run from the 2 m floor up. with the real 24 variants in the 0.7 to 1.4 band the
    # only unserved heights are the hole between maple d's top (2.58 x 1.4 = 3.61 m) and beech d's bottom
    # (5.76 x 0.7 = 4.03 m). the stems in it, by the stand table's quantiles, stay under
    # the share the module's check allows. the old four beech and maple variants left holes above 11.1 m too
    v = real_variants()
    probs = np.asarray(tu.stand_table()["probs"], np.float64)
    top = max(c["height_m"][-1] for g in tu.stand_table()["groups"].values() for c in g["classes"].values())

    def served(h):
        ratio = h[:, None] / v.bounds_m[None, :]
        return ((ratio >= U.SCALE_BAND[0]) & (ratio <= U.SCALE_BAND[1])).any(axis=1)

    h = np.arange(U.UNDERSTORY_MIN_HEIGHT_M, top + 0.005, 0.01)
    gap = h[~served(h)]
    print("variants", len(v.names), "heights", h[0], "to", h[-1], "unserved", gap.min(), "to", gap.max())
    assert len(v.names) == 24 and gap.min() > 3.61 and gap.max() < 4.03
    for key, g in tu.stand_table()["groups"].items():
        for cls in g["classes"]:
            q = tu.quantiles(tu.stand_table(), key, cls)
            u = np.linspace(np.interp(U.UNDERSTORY_MIN_HEIGHT_M, q, probs), 1.0, 20001)[:-1]
            share = float((~served(np.interp(u, probs, q))).mean())
            print(key, cls, "share with no variant", round(share, 4))
            assert share < U.NO_VARIANT_MAX_SHARE


def test_beech_draws_its_own_row_first():
    # beech's own row (a 2.5 m, b 5 m) serves 1.75 to 7 m, so a beech stem in that range takes a or b. over
    # 7 m only c (9 m, the maple row) serves, and it takes that
    u, _ = run()
    from site2sim.process.tree_tuning import SPECIES
    beech = u.species == SPECIES.index("beech")
    own = beech & (u.height <= 7.0)
    print("beech variants up to 7 m", set(u.variant[own]), "over", set(u.variant[beech & ~own]))
    assert own.sum() > 50 and set(u.variant[own]) <= {"a", "b"}
    assert set(u.variant[beech & ~own]) <= {"c"}


def test_the_check_passes_the_module_and_fails_each_break():
    u, (canopy, blocked, te, tn, tr_) = run()
    args = (canopy, blocked, TR, te, tn, tr_)

    def check(e, n, h, target=1670, nv=0):
        p, m = understory_problems(e, n, h, *args[:3], *args[3:], target, nv, 2.0)
        print(p, m)
        return p
    assert check(u.east, u.north, u.height) == []
    # a stem on the road, two stems 0.5 m apart, a stem over its cap, a stem on a trunk, the count 10% short
    e, n, h = u.east.copy(), u.north.copy(), u.height.copy()
    e[0], n[0] = 30.5, N - 59.5
    assert any("blocked" in p for p in check(e, n, h))
    e, n = u.east.copy(), u.north.copy()
    e[1], n[1] = e[2] + 0.5, n[2]
    assert any("apart" in p for p in check(e, n, h))
    h = u.height.copy()
    h[3] = 15.0
    assert any("canopy over them" in p for p in check(u.east, u.north, h))
    e, n = u.east.copy(), u.north.copy()
    e[4], n[4] = te[0] + 0.3, tn[0]
    assert any("trunk" in p for p in check(e, n, u.height))
    assert any("off the target" in p for p in check(u.east, u.north, u.height, target=1860))


def test_fast_enough_for_the_real_site_size():
    # 400,000 stems on a 2017 x 2017 grid must not take minutes: a quarter of the grid at the full density
    # stands in, timed, and only the scale of the loop matters
    import time
    rng = np.random.default_rng(0)
    m = 1009
    canopy = np.full((m, m), 22.0, np.float32)
    canopy[rng.random((m, m)) < 0.05] = 0.0
    stand = {"probs": PROBS, "groups": {"other": {"classes": {
        k: {**v, "per_ha": v["per_ha"] * 1.0} for k, v in STAND["groups"]["other"]["classes"].items()}}}}
    t0 = time.perf_counter()
    u = tu.place_stems(canopy, np.zeros((m, m), bool), np.full((m, m), 500), Affine(1.0, 0, 0, 0, -1.0, m),
                       np.zeros(0), np.zeros(0), np.zeros(0), stand, VARIANTS, 1, 1.0, 2.0)
    s = time.perf_counter() - t0
    print(len(u), "stems in", round(s, 2), "s")
    assert len(u) > 100_000 and s < 60


@pytest.fixture(scope="module")
def golden():
    return SitePackage(GOLDEN / "expected")


def test_the_switch_off_gives_the_fixtures_table_byte_for_byte(golden, monkeypatch):
    # the golden gorge rebuilt with the understory off (by the argument and by the default): main's csv
    monkeypatch.delenv(U.ENV_ON, raising=False)
    want = hashlib.sha256((GOLDEN / "expected" / "unreal" / "trees.csv").read_bytes()).hexdigest()
    off = csv_text(rebuild(golden, golden.request.seed, understory=False))
    default = csv_text(rebuild(golden, golden.request.seed))
    print(want, len(off.splitlines()), "lines")
    assert hashlib.sha256(off.encode()).hexdigest() == want
    assert default == off


def test_the_switch_on_adds_rows_after_the_canopy_and_moves_none(golden):
    off = csv_text(rebuild(golden, golden.request.seed, understory=False)).splitlines()
    t = rebuild(golden, golden.request.seed, understory=True, understory_scale=0.2)
    on = csv_text(t).splitlines()
    under = (t.origin == 2).sum()
    print(len(off), "canopy lines", under, "understory rows", t.understory)
    assert under > 0 and on[: len(off)] == off and len(on) == len(off) + under
    assert all(line.split(",")[1] == "understory" for line in on[len(off):])
