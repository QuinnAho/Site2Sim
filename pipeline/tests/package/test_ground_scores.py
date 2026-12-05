"""lane gp step 1, the four score layers: each module on small arrays worked out by hand, the checks with a
true pass and true fails, and the switch (scores off gives the package as it was, the tree table the same
with them on)."""

import numpy as np
import pytest
import shapely
from pkg_helpers import GOLDEN, golden_sites
from rasterio.transform import Affine

from site2sim.checks.registry import Outcome
from site2sim.fetch import file_sha256
from site2sim.process import run_process
from site2sim.process import score_light as L
from site2sim.process import score_open as O
from site2sim.process import score_steep as ST
from site2sim.process import score_tuning as S
from site2sim.process import score_wet as W
from site2sim.request import load_request
from site2sim.validate import score_checks as C


def test_light_a_gap_has_an_edge_ring_then_closed():
    # 1 m cells, a 1 cell gap at the middle of a 41 x 41 canopy of 20 m. the edge is closed cells within
    # 10 m of it: a cell 10 cells along a row is exactly 10 m, an 11th is 11 m, the diagonal 8,8 is 11.3 m
    c = np.full((41, 41), 20.0)
    c[20, 20] = 1.0
    out = L.light_classes(c, 1.0)
    print(np.unique(out, return_counts=True))
    assert out[20, 20] == L.GAP
    assert out[20, 30] == L.EDGE and out[20, 31] == L.CLOSED
    assert out[28, 28] == L.CLOSED and out[27, 27] == L.EDGE
    assert out[0, 0] == L.CLOSED
    # a canopy of exactly the minimum is not a gap
    assert L.light_classes(np.full((3, 3), 3.0), 1.0).max() == L.CLOSED


def test_light_no_gap_is_all_closed_and_pitch_scales_the_edge():
    assert (L.light_classes(np.full((5, 5), 9.0), 1.0) == L.CLOSED).all()
    c = np.full((41, 41), 20.0)
    c[20, 20] = 0.0
    # at 2 m cells the 10 m edge reaches 5 cells
    out = L.light_classes(c, 2.0)
    assert out[20, 25] == L.EDGE and out[20, 26] == L.CLOSED


def test_steep_a_30_degree_plane_is_talus():
    from site2sim.process.slope import slope_deg

    x = np.arange(30) * 1.0
    plane = np.tile(x * np.tan(np.radians(30)), (30, 1))
    s = slope_deg(plane, 1.0)
    out = ST.steep_classes(s)
    print(float(s.mean()), np.unique(out))
    assert (out == ST.TALUS).all()


def test_steep_class_edges():
    s = np.array([0.0, 9.9, 10.0, 24.9, 25.0, 40.0, 40.1, 89.0])
    # flat under 10, slope to 25, talus 25 to 40 inclusive, cliff over 40
    assert ST.steep_classes(s).tolist() == [0, 0, 1, 1, 2, 2, 3, 3]


def test_open_ndvi_by_hand_and_nodata_off_gaps():
    # ndvi = (nir - red) / (nir + red): (200, 100) gives 0.333 grass, (100, 110) 0.048 rock edge case,
    # (100, 120) 0.0909 bare, (100, 100) 0 rock, (0, 0) is 0 not a divide error
    red = np.array([[100, 100, 100, 0, 100]], np.uint8)
    nir = np.array([[200, 110, 120, 0, 100]], np.uint8)
    img = np.stack([red, red, red, nir])
    can = np.array([[0.0, 0.0, 0.0, 0.0, 30.0]])
    out = O.open_classes(img, can)
    print(out)
    assert out.tolist() == [[O.GRASS, O.ROCK, O.BARE, O.ROCK, S.OPEN_NODATA]]


def test_wet_index_scaled_and_boosted_inside_the_zone():
    imi = np.array([[0.0, 50.0, 100.0, 80.0]])
    zone = np.array([[False, False, True, True]])
    w = W.wet_score(imi, zone)
    print(w)
    # 0, 0.5, then 1.0 capped, then 0.8 + 0.3 capped at 1
    assert np.allclose(w, [[0.0, 0.5, 1.0, 1.0]])
    assert W.wet_score(imi, None).tolist() == [[0.0, 0.5, 1.0, np.float32(0.8)]]
    low = W.wet_score(np.array([[20.0]]), np.array([[True]]))
    assert np.allclose(low, 0.2 + S.WET_STREAM_BOOST)
    assert low.dtype == np.float32


def test_lake_cells_are_exactly_wet_and_the_zone_around_is_only_boosted():
    tr = Affine(1.0, 0, 0.0, 0, -1.0, 40.0)  # 40 x 40 cells, north up
    pond = shapely.box(0, 0, 10, 40)  # the left 10 columns
    lake = W.lake_mask([pond, shapely.LineString([(0, 0), (40, 40)])], (40, 40), tr)
    zone = W.stream_zone([pond], (40, 40), tr, buffer_m=5.0)
    imi = np.full((40, 40), 20.0)  # index 20 everywhere, so 0.2 unboosted
    w = W.derive({"moisture": imi}, 1.0, zone=zone, lake=lake)
    print(w[20, [0, 9, 10, 14, 15, 30]])
    # inside the pond: 1. cell centre 14.5 is 4.5 m out: 0.2 + boost, not forced. 15.5 is 5.5 m out: 0.2
    assert lake.sum() == 400 and w[20, 0] == 1.0 and w[20, 9] == 1.0
    assert np.isclose(w[20, 14], 0.2 + S.WET_STREAM_BOOST) and w[20, 14] < 1.0
    assert np.isclose(w[20, 15], 0.2) and np.isclose(w[20, 30], 0.2)
    assert np.isclose(W.derive({"moisture": imi}, 1.0, zone=zone)[20, 0], 0.2 + S.WET_STREAM_BOOST)


def test_stream_zone_is_the_buffer_around_a_line():
    tr = Affine(1.0, 0, 0.0, 0, -1.0, 40.0)  # 40 x 40 cells, north up
    line = shapely.LineString([(0, 20), (40, 20)])
    z = W.stream_zone([line], (40, 40), tr, buffer_m=5.0)
    rows = np.flatnonzero(z[:, 20])
    print(rows)
    # cell centres at 20.5 - k: within 5 m of y = 20 for centres 15.5 .. 24.5, ten rows
    assert len(rows) == 10 and z.sum() == 400
    assert not W.stream_zone([], (40, 40), tr).any()


def test_wet_bins_and_shares():
    w = np.array([0.0, 0.33, 0.34, 0.66, 0.67, 1.0])
    assert C.wet_bins(w).tolist() == [0, 0, 1, 1, 2, 2]
    a = np.array([0, 0, 1, 2])
    sh = C.shares(a, {0: "a", 1: "b", 2: "c", 3: "d"})
    assert sh == {"a": 0.5, "b": 0.25, "c": 0.25, "d": 0.0}
    assert C.missing_classes(sh) == ["d"]
    assert C.class_problems("x", np.array([0, 7]), {0: "a"}, None)
    assert not C.class_problems("x", np.array([0, 9]), {0: "a"}, 9)


# the switch and the tree table. the gorge is built three ways
def build(tmp, scores: bool, monkeypatch):
    monkeypatch.setenv(S.ENV, "1" if scores else "0")
    return run_process(load_request(GOLDEN / "request.json"), root=golden_sites(tmp)).site


@pytest.fixture(scope="module")
def sites(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    try:
        on = build(tmp_path_factory.mktemp("on"), True, mp)
        off = build(tmp_path_factory.mktemp("off"), False, mp)
        yield on, off
    finally:
        mp.undo()


def test_scores_on_leave_the_tree_table_byte_for_byte(sites):
    on, off = sites
    for rel in ("layers/trees.parquet", "unreal/trees.csv", "unreal/height.png"):
        print(rel, file_sha256(on / rel)[:12], file_sha256(off / rel)[:12])
        assert file_sha256(on / rel) == file_sha256(off / rel)
    # and the stored table is main's
    assert file_sha256(on / "layers/trees.parquet") == file_sha256(
        GOLDEN / "expected/layers/trees.parquet")


def test_the_one_switch_brings_the_old_package_back(sites):
    on, off = sites
    names = lambda p: sorted(f.name for f in (p / "layers").glob("*.tif"))  # noqa: E731
    print(names(on), names(off))
    assert {"light.tif", "wet.tif", "steep.tif", "open_ground.tif", "moisture.tif"} <= set(names(on))
    assert not {"light.tif", "wet.tif", "steep.tif", "open_ground.tif", "moisture.tif"} & set(names(off))


def test_score_checks_pass_and_fail_on_the_built_package(sites):
    from site2sim.validate.subject import SitePackage

    on, off = sites
    pkg = SitePackage(on)
    for fn in (C.light, C.wet, C.steep, C.open_ground):
        r = fn(pkg)
        print(r.evidence)
        assert isinstance(r, Outcome) and r.passed
    # the gorge is all forest, so some class has no cell: the presence check fails with its name
    r = C.classes_present(pkg)
    print(r.evidence)
    assert not r.passed and "open_ground.bare" in r.evidence
    # a package without scores has nothing to check
    assert C.light(SitePackage(off)).no_result


def test_open_water_over_low_ndvi_is_water_not_rock():
    # a gap of 4 cells with the same low NDVI (100, 100 gives 0). the two on the left are mapped water, so
    # they read water (4), the two on the right read rock (3). a water cell under canopy stays no data
    red = np.full((1, 5), 100, np.uint8)
    img = np.stack([red, red, red, red])
    can = np.array([[0.0, 0.0, 0.0, 0.0, 30.0]])
    water = np.array([[True, True, False, False, True]])
    out = O.open_classes(img, can, water)
    print(out)
    assert out.tolist() == [[O.WATER, O.WATER, O.ROCK, O.ROCK, S.OPEN_NODATA]]
    assert O.open_classes(img, can).tolist() == [[O.ROCK] * 4 + [S.OPEN_NODATA]]
