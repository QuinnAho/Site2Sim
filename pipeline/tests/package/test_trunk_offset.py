"""the trunk offset (lane tp) on grids made by hand: the rayleigh draw, its caps, the two direction functions,
the per-tree seed, a tree over a road, the landing rules, the floor, the cliff rows left alone, then the
switch off giving the fixture's table to the byte, and the check passing a true table and failing each break.

the grids have a cell centred on each whole metre: cell (r, c) of an N row grid is centred at east c,
north N - 1 - r.
"""

import hashlib
import math
import shutil

import numpy as np
import pytest
from pkg_helpers import GOLDEN, golden_with_vectors
from rasterio.transform import Affine
from scipy import spatial

import site2sim.process  # noqa: F401  (the package's import order: process before validate)
from site2sim.process import nature_cliffs as cliffs
from site2sim.process import run_process
from site2sim.process import trunk_offset as to
from site2sim.process import trunk_offset_tuning as O
from site2sim.process.site_grid import site_grid
from site2sim.process.trees import csv_text
from site2sim.validate import REGISTRY
from site2sim.validate.faults import trunk_offset_on
from site2sim.validate.faults import trunk_offset_on_road as inject_fn
from site2sim.validate.subject import SitePackage
from site2sim.validate.tree_checks import blocked_cells, canopy_trees, rebuild, trunk_offset_problems
from site2sim.validate.tree_checks import trunk_offset as trunk_offset_check

SEED = 20261208


def grid(n):
    return Affine(1.0, 0, -0.5, 0, -1.0, n - 0.5)


def scene(n=120, step=3, crown=2.5, height=20.0):
    """crown spots on a step metre lattice over an n metre square, every cell free and flat."""
    xs = np.arange(2, n - 2, step, dtype=np.float64)
    e, no = (v.ravel() for v in np.meshgrid(xs, xs))
    tr = grid(n)
    r, c = cliffs.cell_of(tr, (n, n), e, no)
    m = len(e)
    return {"east": e, "north": no, "trunk_east": e.copy(), "trunk_north": no.copy(),
            "rule": np.zeros(m, np.int8), "height": np.full(m, height), "crown": np.full(m, crown),
            "scale": np.ones(m), "keys": r * n + c, "slope_at": np.zeros(m), "downslope_deg": np.zeros(m),
            "slope": np.zeros((n, n), np.float32), "tr": tr, "free": np.ones((n, n), bool)}


def run(s, direction="uniform", seed=SEED):
    return to.apply(s["east"], s["north"], s["trunk_east"], s["trunk_north"], s["rule"], s["height"],
                    s["crown"], s["scale"], s["keys"], s["slope_at"], s["downslope_deg"], s["slope"], s["tr"],
                    s["free"], seed, direction)


def test_the_rayleigh_draw_by_hand():
    # mean 1.05 m gives sigma 1.05 / sqrt(pi / 2) = 1.05 / 1.253314 = 0.837779. its inverse cdf is
    # sigma sqrt(-2 ln(1 - u)): u 0.5 gives sigma sqrt(2 ln 2) = 0.837779 x 1.177410 = 0.986409, u 0.999 gives
    # sigma sqrt(2 ln 1000) = 0.837779 x 3.716922 = 3.113959
    sigma = 1.05 / math.sqrt(math.pi / 2)
    want = [sigma * math.sqrt(2 * math.log(2)), sigma * math.sqrt(2 * math.log(1000))]
    got = to.offset_length([0.5, 0.999], 1.05, 99.0)
    print("sigma", sigma, "want", want, "got", got)
    assert abs(to.rayleigh_sigma(1.05) - 0.837779) < 1e-6
    assert np.allclose(got, want, atol=1e-9)
    assert abs(want[0] - 0.986409) < 1e-6 and abs(want[1] - 3.113959) < 1e-6
    # 20,000 draws: the mean's spread is sigma sqrt(2 - pi / 2) / sqrt(20000) = 0.0039 m
    d = to.offset_length(to.uniforms(SEED, np.arange(20_000), 0), 1.05, 99.0)
    print("mean of 20,000", d.mean(), "one in a thousand", np.quantile(d, 0.999))
    assert abs(d.mean() - 1.05) < 0.02


def test_the_two_caps_crown_radius_and_lean():
    # a 2 m tree with a 3 m crown reaches 2 tan 25 = 0.932615 m. a 20 m tree with a 1.5 m crown reaches 1.5 m
    reach = to.reach_of([2.0, 20.0], [3.0, 1.5])
    print("reach", reach, "2 tan 25", 2 * math.tan(math.radians(25)))
    assert np.allclose(reach, [0.932615, 1.5], atol=1e-6)
    # u 0.999 draws 3.11 m, so both are capped
    assert np.allclose(to.offset_length([0.999, 0.999], 1.05, reach), reach)


def test_one_trees_draw_does_not_move_when_another_tree_is_added():
    a = to.uniforms(SEED, [5, 9], 0)
    b = to.uniforms(SEED, [5, 7, 9], 0)
    print(a, b)
    assert np.array_equal(a, b[[0, 2]]) and not np.array_equal(a, to.uniforms(SEED + 1, [5, 9], 0))
    # and through the rule: one tree added in the far corner, 12 m from any other, leaves every base
    s = scene()
    one = run(s)
    k = len(s["east"])
    s2 = {key: (np.append(v, v[0]) if isinstance(v, np.ndarray) and v.shape == (k,) else v)
          for key, v in s.items()}
    s2["east"][-1] = s2["north"][-1] = s2["trunk_east"][-1] = s2["trunk_north"][-1] = 119.0
    s2["keys"][-1] = 0 * 120 + 119
    two = run(s2)
    print("moved", one.counts["offset"], "then", two.counts["offset"])
    assert np.array_equal(one.trunk_east, two.trunk_east[:k]) and np.array_equal(one.trunk_north,
                                                                                 two.trunk_north[:k])


def test_the_concentration_grows_with_the_slope_and_is_capped():
    # 0.6 at 9 degrees, so 0.3 at 4.5, 0 on flat ground, 0.6 x 20 / 9 = 1.33 capped at 0.9
    got = to.kappa_of([9.0, 4.5, 0.0, 20.0])
    print(got)
    assert np.allclose(got, [0.6, 0.3, 0.0, 0.9])


def bessel(x, nu):
    # the series sum of (x/2)^(2k + nu) / (k! (k + nu)!)
    return sum((x / 2) ** (2 * k + nu) / (math.factorial(k) * math.factorial(k + nu)) for k in range(20))


def resultant(bearing):
    b = np.radians(bearing)
    s, c = np.sin(b).mean(), np.cos(b).mean()
    return math.hypot(s, c), math.degrees(math.atan2(s, c)) % 360


def test_downslope_draws_round_the_downslope_bearing_by_the_von_mises_spread():
    keys = np.arange(20_000)
    # at kappa 0.6 the mean resultant length is i1(0.6) / i0(0.6) = 0.313704 / 1.092045 = 0.28727
    want = bessel(0.6, 1) / bessel(0.6, 0)
    r, mean = resultant(to.downslope_bearing(keys, SEED, np.full(20_000, 9.0), np.full(20_000, 90.0)))
    print("want length", want, "got", r, "mean bearing", mean)
    assert abs(want - 0.28727) < 1e-5 and abs(r - want) < 0.02 and abs(mean - 90.0) < 3.0
    # flat ground and the uniform function spread round the whole circle: length about 1 / sqrt(20000)
    flat, _ = resultant(to.downslope_bearing(keys, SEED, np.zeros(20_000), np.full(20_000, 90.0)))
    uni, _ = resultant(to.uniform_bearing(keys, SEED, np.full(20_000, 30.0), np.full(20_000, 90.0)))
    print("flat", flat, "uniform on 30 degrees", uni)
    assert flat < 0.02 and uni < 0.02


def test_the_downslope_bearing_of_a_plane():
    n = 20
    _, c = np.mgrid[0:n, 0:n]
    r = np.mgrid[0:n, 0:n][0]
    tr = grid(n)
    pts = ([5.0, 10.0], [5.0, 10.0])
    # higher to the east, so downhill is west, 270. higher to the north (row 0), so downhill is south, 180
    east_up = to.downslope_of((0.5 * c).astype(np.float32), tr, *pts)
    north_up = to.downslope_of((0.2 * (n - 1 - r)).astype(np.float32), tr, *pts)
    print(east_up, north_up)
    assert np.allclose(east_up, 270.0) and np.allclose(north_up, 180.0)


def test_the_crown_sits_downslope_of_its_base():
    # ground falls to the east at 0.3 m a metre, 16.7 degrees, so kappa 0.9 round bearing 90: the crowns stand
    # east of their bases, and the lean (base to crown) points east
    s = scene()
    n = 120
    c = np.mgrid[0:n, 0:n][1]
    h = (-0.3 * c).astype(np.float32)
    s["downslope_deg"] = to.downslope_of(h, s["tr"], s["east"], s["north"])
    s["slope_at"] = np.full(len(s["east"]), math.degrees(math.atan(0.3)))
    o = run(s, "downslope")
    m = o.rule == to.OFFSET
    _, toward = cliffs.lean_of(o.trunk_east[m], o.trunk_north[m], s["east"][m], s["north"][m], s["height"][m])
    length, mean = resultant(toward)
    dx = (s["east"] - o.trunk_east)[m].mean()
    print("downslope", s["downslope_deg"][:3], "crown east of base by", dx, "lean bearing", mean, length)
    assert np.allclose(s["downslope_deg"], 90.0) and dx > 0.2 and abs(mean - 90.0) < 10.0 and length > 0.3


def test_a_tree_over_a_road_takes_the_nearest_free_cell_in_reach():
    # a road over columns 18 to 22, the tree at east 20 north 20 with a 4 m reach. the nearest free cells are
    # columns 17 and 23 of its row, 3 m off: column 17 first by the tie order. its spot is that centre plus
    # the tree's drawn jitter, up to 0.4 m each way, so at most 3.57 m off, in reach
    n = 40
    s = scene(n=n)
    for k in ("east", "north", "trunk_east", "trunk_north"):
        s[k] = np.array([20.0])
    s.update(rule=np.zeros(1, np.int8), height=np.array([20.0]), crown=np.array([4.0]), scale=np.ones(1),
             keys=np.array([20 * n + 20]), slope_at=np.zeros(1), downslope_deg=np.zeros(1))
    s["free"][:, 18:23] = False
    je = (to.uniforms(SEED, s["keys"], 2)[0] - 0.5) * 0.8
    jn = (to.uniforms(SEED, s["keys"], 3)[0] - 0.5) * 0.8
    o = run(s)
    print("jitter", je, jn, "base", o.trunk_east, o.trunk_north, o.counts)
    assert o.rule[0] == to.OFF_ROAD and abs(o.trunk_east[0] - (17 + je)) < 1e-9
    assert abs(o.trunk_north[0] - (20 + jn)) < 1e-9 and o.counts["off_road"] == 1
    # a road wider than its reach: the tree stays, counted
    s["free"][:, 10:31] = False
    o = run(s)
    print(o.counts)
    assert o.rule[0] == 0 and o.trunk_east[0] == 20.0 and o.counts["left"]["off_road_no_free_cell"] == 1


def test_where_a_base_may_land():
    n = 10
    tr = grid(n)
    free = np.ones((n, n), bool)
    free[n - 1 - 5, 6] = False  # the cell of east 6 north 5
    slope = np.zeros((n, n), np.float32)
    slope[n - 1 - 2, 2] = 50.0  # the cell of east 2 north 2, past the 45 degree footing
    e = np.array([4.3, 4.0, 6.2, 2.0, 3.9])
    no = np.array([4.1, 4.0, 5.0, 2.3, 2.0])
    got = to.lands(e, no, free, slope, tr, np.full(5, 0.4))
    # free and off centre, a cell centre, a blocked cell, a steep cell, and two cells east of the steep one,
    # whose footprint circle (3.5 to 4.3 east) stays off it
    print(got)
    assert got.tolist() == [True, False, False, False, True]


def test_a_drawn_base_halves_until_it_lands_then_stays():
    # every cell blocked but the tree's own: the base lands once the halved offset is inside that cell, off
    # its centre. worked out here from the tree's own draw
    n = 40
    s = scene(n=n)
    for k in ("east", "north", "trunk_east", "trunk_north"):
        s[k] = np.array([20.0])
    s.update(rule=np.zeros(1, np.int8), height=np.array([20.0]), crown=np.array([3.0]), scale=np.ones(1),
             slope_at=np.zeros(1), downslope_deg=np.zeros(1))
    s["free"][:] = False
    s["free"][n - 1 - 20, 20] = True
    key = next(k for k in range(10_000) if to.offset_length(to.uniforms(SEED, [k], 0), 1.05, 3.0)[0] > 0.9)
    s["keys"] = np.array([key])
    length = to.offset_length(to.uniforms(SEED, [key], 0), 1.05, 3.0)[0]
    ue, un = to.unit(to.uniform_bearing([key], SEED, 0, 0))
    want = None
    for k in range(5):
        de, dn = -length / 2**k * ue[0], -length / 2**k * un[0]
        if abs(de) < 0.5 and abs(dn) < 0.5 and math.hypot(de, dn) > 0.01:
            want = (k, 20 + de, 20 + dn)
            break
    o = run(s)
    print("key", key, "length", length, "want halvings, base", want, "got", o.trunk_east, o.trunk_north)
    assert want is not None and want[0] >= 1
    assert o.rule[0] == to.OFFSET
    assert abs(o.trunk_east[0] - want[1]) < 1e-12 and abs(o.trunk_north[0] - want[2]) < 1e-12
    # a footing too steep everywhere: no halving lands, the tree stays as it was and is counted
    s["slope"][:] = 60.0
    o = run(s)
    print(o.counts)
    assert o.rule[0] == 0 and o.trunk_east[0] == 20.0 and o.counts["left"]["no_landing"] == 1


def test_the_floor_halves_then_sends_back():
    n = 20
    tr = grid(n)
    free, slope = np.ones((n, n), bool), np.zeros((n, n), np.float32)
    off = to.OFFSET
    # two moved trees, crowns 2 m apart with bases 0.2 m apart: one pass halves both offsets, 0.9 to 0.45,
    # so the bases are 1.1 m apart
    e, no = np.array([5.0, 7.0]), np.array([5.0, 5.0])
    te, tn, rule = np.array([5.9, 6.1]), np.array([5.0, 5.0]), np.array([off, off], np.int8)
    passes, back = to.floor(e, no, te, tn, rule, free, slope, tr, np.full(2, 0.4))
    print(passes, back, te)
    assert (passes, back) == (1, 0) and np.allclose(te, [5.45, 6.55])
    # a moved tree with its base 0.1 m from a cliff rule's trunk at 5.5: halving 0.6, 0.3, ... never clears
    # 1.0 m, so after 6 passes it goes back to its crown spot, 0.5 m from that trunk, which is no pair of its
    e, no = np.array([5.0, 9.0]), np.array([5.0, 5.0])
    te, tn, rule = np.array([5.6, 5.5]), np.array([5.0, 5.0]), np.array([off, cliffs.MOVED], np.int8)
    passes, back = to.floor(e, no, te, tn, rule, free, slope, tr, np.full(2, 0.4))
    print(passes, back, te, rule)
    assert (passes, back) == (O.FLOOR_PASSES, 1) and te[0] == 5.0 and rule.tolist() == [0, cliffs.MOVED]


def test_cliff_rows_are_never_touched_and_every_moved_base_keeps_the_rules():
    s = scene()
    s["free"][:, 50:54] = False  # a road
    s["slope"][80:90, 80:90] = 50.0  # a steep patch
    s["rule"][:3] = [cliffs.MOVED, cliffs.UNMOVED, cliffs.MOVED]
    s["trunk_east"][0] += 0.7
    o = run(s)
    print(o.counts)
    assert np.array_equal(o.trunk_east[:3], s["trunk_east"][:3]) and o.rule[:3].tolist() == [1, 2, 1]
    m = (o.rule == to.OFFSET) | (o.rule == to.OFF_ROAD)
    r, c = cliffs.cell_of(s["tr"], s["free"].shape, o.trunk_east[m], o.trunk_north[m])
    reach = to.reach_of(s["height"], s["crown"])[m]
    lean, _ = cliffs.lean_of(o.trunk_east, o.trunk_north, s["east"], s["north"], s["height"])
    xy = np.column_stack([o.trunk_east, o.trunk_north])
    d, j = spatial.cKDTree(xy).query(xy, k=2)
    mine_pair = m | m[j[:, 1]]
    print("moved", int(m.sum()), "closest with a moved tree", d[mine_pair, 1].min(), "largest lean",
          lean.max())
    assert m.sum() > 0.9 * len(m) - 3 and s["free"][r, c].all()
    assert (o.move_m[m] <= reach + 1e-12).all() and lean.max() <= 25.0
    assert d[mine_pair, 1].min() >= O.FLOOR_M and o.counts["off_road"] > 0
    assert to.lands(o.trunk_east[m], o.trunk_north[m], s["free"], s["slope"], s["tr"], s["scale"][m]
                    * 0.4).all()


def test_the_switch_and_the_direction_name(monkeypatch):
    monkeypatch.delenv(O.ENV_ON, raising=False)
    monkeypatch.delenv(O.ENV_DIRECTION, raising=False)
    assert not to.enabled() and to.direction_name() == "downslope"
    monkeypatch.setenv(O.ENV_ON, "1")
    monkeypatch.setenv(O.ENV_DIRECTION, "uniform")
    assert to.enabled() and not to.enabled(False) and to.direction_name() == "uniform"
    with pytest.raises(ValueError):
        to.direction_name("upslope")


# -- the package: the switch, the check and its fault --------------------------------------------------------

@pytest.fixture(scope="module")
def golden():
    return SitePackage(GOLDEN / "expected")


def test_the_switch_off_gives_the_fixtures_table_byte_for_byte(golden, monkeypatch):
    # the golden gorge rebuilt with the trunk offset off, by the argument and by the default: main's csv
    monkeypatch.delenv(O.ENV_ON, raising=False)
    want = hashlib.sha256((GOLDEN / "expected" / "unreal" / "trees.csv").read_bytes()).hexdigest()
    off = csv_text(rebuild(golden, golden.request.seed, trunk_offset=False))
    default = csv_text(rebuild(golden, golden.request.seed))
    print(want, len(off.splitlines()), "lines")
    assert hashlib.sha256(off.encode()).hexdigest() == want and default == off


def test_the_switch_on_moves_bases_and_no_crown_spot(golden):
    off = rebuild(golden, golden.request.seed, trunk_offset=False)
    on = rebuild(golden, golden.request.seed, trunk_offset=True, trunk_direction="downslope")
    moved = np.isin(on.rule, [to.OFFSET, to.OFF_ROAD])
    print(len(on), "trees", int(moved.sum()), "moved", on.trunk_offset)
    assert np.array_equal(on.east, off.east) and np.array_equal(on.north, off.north)
    assert np.array_equal(on.height, off.height) and moved.sum() > 0.9 * (off.rule == 0).sum() - 5
    assert np.array_equal(on.trunk_east[~moved], off.trunk_east[~moved])
    assert (on.lean_deg[moved] > 0).all() and np.array_equal(on.lean_deg[~moved], off.lean_deg[~moved])


@pytest.fixture(scope="module")
def processed(tmp_path_factory, monkeypatch_module):
    # the golden gorge processed with the switch off and test_faults' synthetic roads and buildings, a whole
    # package the fault can rehash
    sites, req = golden_with_vectors(tmp_path_factory.mktemp("golden"))
    return run_process(req, root=sites).site


@pytest.fixture(scope="module")
def monkeypatch_module():
    with pytest.MonkeyPatch.context() as mp:
        mp.delenv(O.ENV_ON, raising=False)
        yield mp


def test_the_check_passes_a_true_table_and_fails_each_break(processed, tmp_path):
    shutil.copytree(processed, tmp_path / "pkg")
    trunk_offset_on(tmp_path / "pkg")
    pkg = SitePackage(tmp_path / "pkg")
    good = trunk_offset_check(pkg)
    print("good:", good.passed, good.evidence)
    assert good.passed and not good.no_result
    for cid in ("trees.cliffs", "trees.seeded"):
        res = next(c for c in REGISTRY.checks if c.id == cid).fn(pkg)
        print(cid, res.passed, res.evidence[:160])
        assert res.passed
    # each break, on the pure rule
    t = {k: np.array(v) for k, v in canopy_trees(pkg).items()}
    off_e, off_n = t["east_m"].copy(), t["north_m"].copy()
    blocked = blocked_cells(pkg)
    tr = site_grid(pkg.request).transform
    block = pkg.manifest["trees"]["trunk_offset"]
    i = int(np.flatnonzero(np.isin(t["rule"], to.RULES))[0])

    def check(tt, b=block):
        p, m = trunk_offset_problems(tt, off_e, off_n, blocked, tr, b)
        print(p, m)
        return p
    assert check(t) == []
    bad = {k: v.copy() for k, v in t.items()}
    bad["east_m"][i] += 0.5
    assert any("crown spot is not" in p for p in check(bad))
    bad = {k: v.copy() for k, v in t.items()}
    bad["trunk_east_m"][i] = bad["east_m"][i] + bad["crown_radius_m"][i] + 0.5
    assert any("further off" in p for p in check(bad))
    bad = {k: v.copy() for k, v in t.items()}
    bad["lean_deg"][i] += 1.0
    assert any("atan" in p for p in check(bad))
    j = int(np.flatnonzero(np.isin(t["rule"], to.RULES))[1])
    bad = {k: v.copy() for k, v in t.items()}
    bad["trunk_east_m"][j], bad["trunk_north_m"][j] = bad["trunk_east_m"][i] + 0.3, bad["trunk_north_m"][i]
    assert any("apart" in p for p in check(bad))
    bad = {k: v.copy() for k, v in t.items()}
    m = np.isin(t["rule"], to.RULES)
    bad["trunk_east_m"][m] = bad["east_m"][m] + 0.3 * (bad["trunk_east_m"][m] - bad["east_m"][m])
    assert any("mean offset" in p for p in check(bad))
    assert any("site.json lists" in p for p in check(t, {**block, "offset": block["offset"] + 1}))
    # and the fault, on a fresh copy
    shutil.copytree(processed, tmp_path / "bad")
    inject_fn(tmp_path / "bad")
    res = trunk_offset_check(SitePackage(tmp_path / "bad"))
    print("fault:", res.passed, res.evidence)
    assert not res.passed and not res.no_result and "ribbon" in res.evidence
    # the old cliff check still holds every other row: an offset row with its mark wiped reads as a trunk off
    # its crown top with no move recorded
    from site2sim.validate.faults import _change_trees

    def wipe(d):
        d["rule"][d["rule"].index("trunk_offset")] = ""
    _change_trees(tmp_path / "pkg", wipe)
    cl = next(c for c in REGISTRY.checks if c.id == "trees.cliffs").fn(SitePackage(tmp_path / "pkg"))
    print("cliffs on a wiped mark:", cl.passed, cl.evidence)
    assert not cl.passed and "no move recorded" in cl.evidence
