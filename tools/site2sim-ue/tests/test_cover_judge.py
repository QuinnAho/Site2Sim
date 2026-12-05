"""the cover judge, with no unreal: small grids made by hand, worked numbers.

a 10 x 10 vertex grid, 1 m a quad, origin (0, 0), cover 1 on the one vertex at row 4, column 6 (x 600 cm,
y 400 cm). read bilinearly: 1 on the vertex, 0.25 half a quad off it on both axes, 0 a full quad away.
summed cover 1, so 4 per m2 wants 4 instances.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cover_judge as C  # noqa: E402

ORG, Q = (0.0, 0.0), 100.0


def grid():
    g = np.zeros((10, 10))
    g[4, 6] = 1.0
    return g


def test_cover_reads_bilinear_from_the_vertex():
    c = C.cover_at(grid(), [[600, 400, 0], [650, 450, 0], [750, 400, 0]], ORG, Q)
    print("cover at the vertex, half a quad off, a quad and a half off:", c)
    assert np.allclose(c, [1.0, 0.25, 0.0])


def test_zero_hits_count_cover_0_and_off_the_map():
    pts = [[600, 400, 0], [650, 450, 0], [750, 400, 0], [-50, 400, 0]]
    print("4 points: on, near, a quad and a half off, off the map")
    assert C.zero_hits(grid(), pts, ORG, Q) == 2


def test_a_flipped_map_puts_the_point_on_cover_0():
    # flipped top to bottom the vertex moves to row 5, and the point at row 4 is a full quad from it
    assert C.zero_hits(grid()[::-1], [[600, 400, 0]], ORG, Q) == 1


def test_expected_count_is_density_times_summed_cover():
    assert C.expected_count(grid(), 4.0, ORG, Q) == 4.0
    # a 2 m quad holds 4 m2 per vertex
    assert C.expected_count(grid(), 4.0, ORG, 200.0) == 16.0


def test_summed_cover_inside_a_box():
    assert C.summed_cover(grid(), ORG, Q, (500, 700, 300, 500)) == 1.0
    assert C.summed_cover(grid(), ORG, Q, (0, 500, 0, 300)) == 0.0


def test_count_rule_uses_the_larger_of_share_and_slack():
    # want 4, a share of 0.3 is 1.2, the slack of 3 wins: 7 passes, 8 fails
    assert C.count_fail("g", 7, 4.0, 0.3, 3) is None
    assert C.count_fail("g", 8, 4.0, 0.3, 3) is not None
    # want 100: the share's 30 wins over 3
    assert C.count_fail("g", 129, 100.0, 0.3, 3) is None
    assert C.count_fail("g", 131, 100.0, 0.3, 3) is not None


def test_group_fails_names_both_rules():
    fails, facts = C.group_fails("fern", [[600, 400, 0]] * 4 + [[900, 900, 0]], grid(), 4.0, ORG, Q, 0.1, 0)
    print(fails, facts)
    assert facts == {"instances": 5, "want": 4.0, "zero_hits": 1}
    assert len(fails) == 2


def test_near_counts_within_one_quad():
    assert C.near([[650, 450, 0], [700, 400, 0], [500, 300, 0]], ORG, Q, 4, 6) == 1


def fixture_case():
    """an 8 x 8 fixture. red: cover 1 on rows 1 and 2, columns 5 and 6, summed 4, so 16 at 4 per m2. map b
    adds row 6, column 1: 20. green: 0.5 on rows 4 and 5, columns 3 and 4, summed 2, 8 at 4 per m2."""
    a = np.zeros((8, 8, 4))
    a[1:3, 5:7, 0] = 1.0
    a[4:6, 3:5, 1] = 0.5
    b = a.copy()
    b[6, 1, 0] = 1.0
    fx = {"origin_cm": [0, 0, 0], "quad_cm": 100.0, "grass_channel": "r", "pcg_channel": "g",
          "grass_density_per_100m2": 400.0, "pcg_rate_per_m2": 4.0, "added": [6, 1]}
    red = [[550 + 5 * i, 150, 0] for i in range(16)]
    dump = {"grass_a": red, "grass_a_stale": red, "grass_b": red + [[100, 600, 0]] * 4,
            "pcg": [[350, 450, 0]] * 8, "pcg_again": [[350, 450, 0]] * 8}
    return fx, {"a": a, "b": b}, dump


def test_fixture_all_proofs_pass_on_a_right_dump():
    fx, maps, dump = fixture_case()
    lines = C.fixture(fx, maps, dump)
    for _, line in lines:
        print(line)
    assert all(ok for ok, _ in lines)
    assert len(lines) == 8


def test_fixture_fails_a_dump_read_flipped():
    fx, maps, dump = fixture_case()
    # a build that read the map upside down: the red block lands on rows 5 and 6
    dump["grass_a"] = [[550 + 5 * i, 550, 0] for i in range(16)]
    lines = C.fixture(fx, maps, dump)
    bad = [line for ok, line in lines if not ok]
    print(bad)
    assert len(bad) == 2 and "grass map a" in bad[0]


def test_fixture_fails_when_the_flush_missed_the_new_texel():
    fx, maps, dump = fixture_case()
    dump["grass_b"] = dump["grass_a"]
    bad = [line for ok, line in C.fixture(fx, maps, dump) if not ok]
    print(bad)
    assert any("added texel" in b for b in bad)


def test_plant_classes_take_the_pcg_rows_and_bake_the_knob():
    import scatter_judge as S

    build = {"scatter": {"parameters": {"RockDensity": 0.5}},
             "ground_cover": {"groups": [{"group": "talus", "route": "pcg"},
                                         {"group": "lawn", "route": "grass_type"}],
                              "classes": [
                                  {"class": "boulder", "group": "talus", "enabled": True, "kind": "static",
                                   "density_per_m2": 0.2, "density_param": "RockDensity"},
                                  {"class": "off", "group": "talus", "enabled": False, "kind": "static",
                                   "density_per_m2": 1.0, "density_param": "RockDensity"},
                                  {"class": "clumps", "group": "lawn", "enabled": True, "kind": "static",
                                   "density_per_m2": 3.0, "density_param": "GrassDensity"}]}}
    rows = S.plant_classes(build)
    assert [(r["class"], r["rate"]) for r in rows] == [("boulder", 0.1)]


def test_cover_fails_hold_each_class_to_its_map():
    import scatter_judge as S

    # a 10 x 10 map of 1 on 25 vertices (rows and columns 2 to 6): 25 x 4 per m2 = 100 wanted
    g = np.zeros((10, 10))
    g[2:7, 2:7] = 1.0
    plants = [{"class": "fern", "group": "floor", "rate": 4.0}]
    inside = np.array([[300 + i % 10 * 30, 300 + i // 10 * 30, 0] for i in range(100)], float)
    ok = S.cover_fails({"fern": inside}, plants, {"floor": g}, ORG, Q, None, 0.15, 3)
    print(ok)
    assert ok == {"zero": [], "counts": []}
    # the same places shifted 5 m east land on cover 0, and 60 instances is under 100 less 30 (3 spreads)
    off = S.cover_fails({"fern": inside[:60] + [500, 0, 0]}, plants, {"floor": g}, ORG, Q, None, 0.15, 3)
    print(off)
    assert len(off["zero"]) == 1 and len(off["counts"]) == 1


def test_blobs_in_a_straight_down_frame_land_on_their_world_places():
    # a 100 x 100 frame on grey 120, two white 3 x 3 squares. the camera stands 1000 cm over the ground at
    # (5000, 5000) with a 90 degree fov, so half the frame is 1000 cm: a pixel is 20 cm. pixel i's centre is
    # at i + 0.5 and the middle at 50, so a square centred on column 74, row 24 is 24.5 px right and 25.5 px
    # up: x 5000 + 510, y 5000 + 490. the one on 49, 49 is half a pixel up and left: x 5010, y 4990
    img = np.full((100, 100, 3), 120, np.uint8)
    img[23:26, 73:76] = 255
    img[48:51, 48:51] = 255
    c = C.blob_centres(img)
    assert sorted(c) == [(49.0, 49.0), (74.0, 24.0)]
    pose = {"location": {"x": 5000.0, "y": 5000.0, "z": 1000.0}, "fov": 90.0, "width": 100, "height": 100}
    w = C.pixels_to_world([(74.0, 24.0), (49.0, 49.0)], pose, 0.0)
    print(w)
    assert np.allclose(w, [[5510.0, 5490.0, 0.0], [5010.0, 4990.0, 0.0]], atol=1e-6)


def test_no_blobs_on_an_even_ground():
    assert C.blob_centres(np.full((20, 20, 3), 120, np.uint8)) == []
