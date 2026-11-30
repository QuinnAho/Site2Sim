"""lane 2e: the placement rules worked by hand, the asset check, the bounds and a 0.5.0 package.

bounds heights are the oak's four variants: A 17.79, B 15.01, C 13.09, D 8.45 m. the single-row picks run
on the band of lane 2e, 0.75 to 1.6. the mix and today's band are in test_tree_mix.py (lane tm).
"""

import copy
from types import SimpleNamespace

import numpy as np
from pkg_helpers import GOLDEN, golden_sites
from rasterio.transform import Affine

from site2sim.package import BUILD_JSON, MANIFEST, read_json, write_json
from site2sim.process import run_process
from site2sim.process import tree_assets as A
from site2sim.process import tree_place as P
from site2sim.process import tree_tuning as T
from site2sim.process.trees import OLD_COLUMNS, TREES_CSV, trees_assets_fields
from site2sim.request import load_request
from site2sim.validate import exit_code, run_validate
from site2sim.validate.faults import rehash
from site2sim.validate.tree_place_checks import asset_problems, row_problems, trees

BOUNDS = np.array([17.79, 15.01, 13.09, 8.45])
BAND = (0.75, 1.6)
GROWN = [11.91, 13.92, 16.22, 17.55, 19.56, 21.59, 24.82, 27.75]


def flat(e, n):
    return np.zeros_like(e)


def test_one_candidate_is_the_variant_and_the_scale_is_exact():
    # 25 m: ratios 1.405, 1.666, 1.910, 2.959, so only A is within 0.75 to 1.6
    got = P.choose_variant(np.array([25.0]), BOUNDS, np.array([0.9]), BAND)
    print(got, 25.0 / BOUNDS[got])
    assert got.tolist() == [0]
    assert abs(25.0 / BOUNDS[0] - 1.4053) < 1e-4


def test_several_candidates_are_drawn_from_by_the_draw():
    # 14 m: ratios 0.787 (A), 0.933 (B), 1.0695 (C), 1.657 (D). three candidates, floor(u * 3)
    got = P.choose_variant(np.array([14.0] * 3), BOUNDS, np.array([0.0, 0.5, 0.99]), BAND)
    print(got)
    assert got.tolist() == [0, 1, 2]


def test_a_tree_taller_than_every_variant_gets_the_nearest_and_a_scale_over_the_band():
    # 40 m under the default mix and band 0.8 to 1.25: no candidate, the tallest grown oak S8b at 1.441 is
    # nearest to 1 by ratio, never clamped
    p = P.place([40.0], [8.0], ["oak"], [0.0], [0.0], 1, flat)
    print(p)
    assert p.variant.tolist() == ["grown_oak_s8b"]
    assert abs(p.scale[0] - 40.0 / 27.75) < 1e-12 and p.scale[0] > A.SCALE_BAND[1]


def test_a_tree_shorter_than_every_variant_gets_the_shortest_and_a_scale_under_the_band():
    # 4 m: ratios 0.144 to 0.473, D is nearest to 1 by ratio (grown V1 is 0.336)
    p = P.place([4.0], [1.0], ["oak"], [0.0], [0.0], 1, flat)
    print(p)
    assert p.variant.tolist() == ["english_oak_d"]
    assert abs(p.scale[0] - 4.0 / 8.45) < 1e-12 and p.scale[0] < A.SCALE_BAND[0]


def test_nearest_is_measured_as_a_ratio_not_a_difference():
    # 2.4 m against 6 m and 1.5 m: ratios 0.4 and 1.6. by difference 6 m is 3.6 away and 1.5 m is 0.9
    # away, so the difference picks 1.5 too. 4 m against 1 m and 9 m: ratios 4 and 0.444. by difference
    # 9 m is 5 away and 1 m is 3 away (picks 1 m), by ratio log(4) = 1.39 and log(.444) = 0.81 picks 9 m
    idx = P.choose_variant(np.array([4.0]), np.array([1.0, 9.0]), np.array([0.0]), BAND)
    assert idx.tolist() == [1]


def test_same_seed_same_table_and_another_seed_another_draw():
    h = np.full(200, 14.0)
    z = np.zeros(200)
    a = P.place(h, 0.2 * h, ["oak"] * 200, z, z, 1, flat)
    b = P.place(h, 0.2 * h, ["oak"] * 200, z, z, 1, flat)
    c = P.place(h, 0.2 * h, ["oak"] * 200, z, z, 2, flat)
    # 14 m in 0.8 to 1.25: pack B 0.933 and C 1.0695, grown V1 1.175, V2 1.006 and S3 0.863. five variants
    print(set(a.variant), a.yaw_deg.min(), a.yaw_deg.max())
    assert (a.variant == b.variant).all() and (a.yaw_deg == b.yaw_deg).all()
    assert not (a.yaw_deg == c.yaw_deg).all()
    assert len(set(a.variant)) == 5 and a.yaw_deg.min() >= 0 and a.yaw_deg.max() < 360


def test_tree_i_keeps_its_draw_when_the_table_grows():
    u5, y5 = P.draws(1, 5)
    u9, y9 = P.draws(1, 9)
    assert (u5 == u9[:5]).all() and (y5 == y9[:5]).all()


def test_the_base_is_the_lowest_ground_on_the_footprint_less_the_sink():
    # a plane rising 0.5 m per metre east, ground 100 m at east 0. a tree at east 10, scale 1: the circle
    # reaches 0.4 m west, 100 + 0.5 * 9.6 = 104.8 m, less 0.1 m = 104.7 m. scale 2 reaches 0.8 m: 104.6 - 0.1
    def plane(e, n):
        return 100.0 + 0.5 * np.asarray(e)

    one = P.base_height_m(plane, np.array([10.0]), np.array([0.0]), np.array([1.0]))
    two = P.base_height_m(plane, np.array([10.0]), np.array([0.0]), np.array([2.0]))
    level = P.base_height_m(lambda e, n: np.full_like(e, 50.0), np.array([3.0]), np.array([3.0]),
                            np.array([1.0]))
    print(one, two, level)
    assert abs(one[0] - 104.7) < 1e-9 and abs(two[0] - 104.5) < 1e-9 and abs(level[0] - 49.9) < 1e-9
    assert T.TRUNK_RADIUS_M == 0.4 and T.SINK_CM == 10.0


def test_a_cliff_edge_never_buries_the_base_more_than_the_clamp():
    # ground 100 m for east >= 10, 90 m under it. a tree at east 10.1 reaches 0.4 m west into the drop: the
    # lowest is 90 m, but the centre is 100 m, so the base stops 2.9 m under it: 97.1 m
    def cliff(e, n):
        return np.where(np.asarray(e) >= 10.0, 100.0, 90.0)

    got = P.base_height_m(cliff, np.array([10.1]), np.array([0.0]), np.array([1.0]))
    print(got)
    assert abs(got[0] - 97.1) < 1e-9


def test_triangles_clamped_reads_the_landscapes_triangles_and_holds_at_the_edge():
    # 2 x 2 cells of 1 m, north row first, origin (0, 2): centres at 0.5 and 1.5. values 0 0 / 0 4, so only
    # the south-east centre is raised. at east 1.25, north 1.25 the point is 0.75 east and 0.25 south of the
    # north-west centre, in the north-east triangle: 0 + 0.75 * (0 - 0) + 0.25 * (4 - 0) = 1.0. bilinear would
    # read 4 * 0.75 * 0.25 = 0.75, the other diagonal 0. at east 1.25, north 0.75 (0.75 south) it is on the
    # diagonal: 0.75 * 4 = 3.0, where bilinear reads 2.25. past the edges: the nearest corner
    d = np.array([[0.0, 0.0], [0.0, 4.0]])
    tr = Affine(1.0, 0, 0.0, 0, -1.0, 2.0)
    got = P.triangles_clamped(d, tr, np.array([1.25, 1.25, 0.0, 5.0]), np.array([1.25, 0.75, 2.0, -3.0]))
    print(got)
    assert np.allclose(got, [1.0, 3.0, 0.0, 4.0])


def test_the_asset_table_maps_every_species_to_both_oaks_and_three_to_their_own_first():
    assert set(A.SPECIES_ROWS) == set(T.SPECIES)
    own = {"maple": "norway_maple", "beech": "european_beech", "pine": "baltic_pine"}
    for s, groups in A.SPECIES_GROUPS.items():
        want = [[own[s]], ["english_oak", "grown_oak"]] if s in own else [["english_oak", "grown_oak"]]
        assert groups == want, s
    assert [h for _, h in A.variants_of("english_oak")] == BOUNDS.tolist()
    assert [h for _, h in A.variants_of("grown_oak")] == GROWN


def test_bounds_come_from_the_patch_table_or_are_null():
    patch = trees_assets_fields("hocking_hills", whole_site=False)
    print(patch["bounds"], T.TREES_WHOLE_SITE)
    assert patch["bounds"] == {"x_min_cm": -15200.0, "x_max_cm": 10400.0, "y_min_cm": -79200.0,
                               "y_max_cm": -53600.0}
    assert trees_assets_fields("hocking_hills_gorge", whole_site=False)["bounds"] is None  # a row with no box
    assert trees_assets_fields("nowhere", whole_site=False)["bounds"] is None  # no row
    # the switch on: the whole site, whatever the patch table says
    assert trees_assets_fields("hocking_hills", whole_site=True)["bounds"] is None
    assert len(patch["assets"]) == 24


def good_assets():
    a = A.assets_block()
    return a, A.packs_block(a)


def test_a_true_asset_block_has_no_problems_and_a_missing_license_is_named():
    a, m = good_assets()
    assert asset_problems(a, None, m) == []
    m2 = copy.deepcopy(m)
    m2[0]["license"] = " "
    got = asset_problems(a, None, m2)
    print(got)
    assert "english_oak: site.json has no license" in got
    assert "site.json has no tree_assets block" in asset_problems(a, None, None)
    box = {"x_min_cm": 5, "x_max_cm": 1, "y_min_cm": 0, "y_max_cm": 1}
    assert any("bounds have a min over a max" in p for p in asset_problems(a, box, m))


def test_a_variant_with_the_wrong_bounds_height_is_named():
    a, m = good_assets()
    a[0] = {**a[0], "bounds_height_m": 18.0}
    got = asset_problems(a, None, m)
    print(got)
    assert any(p.startswith("english_oak_a: build.json gives") for p in got)


def test_rows_pass_true_and_fail_on_each_rule():
    a = A.assets_block()
    v = ["english_oak_a", "english_oak_d"]
    h = np.array([2000.0, 400.0])
    s = np.array([20.0 / 17.79, 4.0 / 8.45])
    ground = np.array([10000.0, 10000.0])
    assert row_problems(v, h, s, ground - 10.0, ground, a) == []
    # base raised 5 m: 4.9 m above the ground
    up = row_problems(v, h, s, ground + 490.0, ground, a)
    print(up)
    assert "2 bases are above the ground" in up[0]
    down = row_problems(v, h, s, ground - 350.0, ground, a)
    assert "2 bases are more than 3 m under" in down[0]
    bad = row_problems(v, h, s * np.array([1.01, 1.0]), ground - 10.0, ground, a)
    assert "1 scales are not height over bounds height, first row 0" in bad[0]
    ghost = row_problems(["ghost", v[1]], h, s, ground - 10.0, ground, a)
    assert "name a variant build.json does not list" in ghost[0]


def test_a_package_before_0_6_0_gives_no_result():
    out = trees(SimpleNamespace(build={"schema_version": "0.5.0", "trees": {}}, manifest={}))
    print(out)
    assert out.no_result and out.evidence.startswith("no result")


def test_a_0_5_0_package_still_validates(tmp_path):
    site = run_process(load_request(GOLDEN / "request.json"), root=golden_sites(tmp_path)).site
    # back to what lane 2d wrote: eight columns, no assets or bounds, no tree_assets, the old versions
    lines = (site / TREES_CSV).read_text(encoding="utf-8").splitlines()
    old = [",".join(line.split(",")[:8]) for line in lines]
    (site / TREES_CSV).write_bytes(("\n".join(old) + "\n").encode("utf-8"))
    b = read_json(site / BUILD_JSON)
    b["schema_version"] = "0.5.0"
    b["trees"].pop("assets")
    b["trees"].pop("bounds")
    b["trees"]["columns"] = list(OLD_COLUMNS)
    write_json(site / BUILD_JSON, b)
    m = read_json(site / MANIFEST)
    m["schema_version"] = "0.6.0"
    m.pop("tree_assets")
    write_json(site / MANIFEST, m)
    rehash(site)
    rep = run_validate(site)
    row = next(r for r in rep["checks"] if r["id"] == "unreal.trees")
    print(rep["summary"]["line"], row["result"], row["evidence"])
    assert exit_code(rep) == 0
    assert row["result"] == "no_result"


def test_the_true_golden_trees_line_passes(tmp_path):
    site = run_process(load_request(GOLDEN / "request.json"), root=golden_sites(tmp_path)).site
    rep = run_validate(site)
    row = next(r for r in rep["checks"] if r["id"] == "unreal.trees")
    print(row["result"], row["evidence"])
    assert row["result"] == "pass" and "variants" in row["evidence"]
