"""the ground tile's layout, pure, no unreal. a 10-part tile on a 100 cm square: k = ceil(sqrt(10)) = 4, so
16 cells of 25 cm, 10 of them used, one part each."""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import gg_tile_make as T  # noqa: E402

R = {"tile_cm": 100.0, "parts": 10, "tilt_max_deg": 4.0, "lift_cm": [0.0, 4.0], "twigs": [2, 4],
     "part_meshes": ["a", "b", "c"]}


def test_counts_and_ranges_hold():
    for seed in range(20):
        p = T.layout(seed, R)
        parts = [q for q in p if q["kind"] == "part"]
        twigs = [q for q in p if q["kind"] == "twig"]
        print(seed, len(parts), len(twigs))
        assert len(parts) == 10 and 2 <= len(twigs) <= 4
        for q in parts:
            assert -50.0 <= q["x"] <= 50.0 and -50.0 <= q["y"] <= 50.0
            assert 0.0 <= q["z"] <= 4.0 and 0 <= q["mesh"] < 3 and q["sz"] == 1.0
            assert math.hypot(q["pitch"], q["roll"]) <= 4.0 + 1e-9
        assert all(q["mesh"] is None and q["z"] == 0.0 and q["pitch"] == 0.0 for q in twigs)


def test_one_part_per_grid_cell():
    p = [q for q in T.layout(7, R) if q["kind"] == "part"]
    cells = {(int((q["x"] + 50) // 25), int((q["y"] + 50) // 25)) for q in p}
    print(sorted(cells))
    assert len(cells) == 10


def test_a_seed_repeats_and_seeds_differ():
    assert T.layout(1, R) == T.layout(1, R)
    assert T.layout(1, R) != T.layout(2, R)


def test_twig_seeds_give_one_twig_to_those_seeds_only():
    r = {**R, "twig_seeds": [1]}
    got = {s: sum(q["kind"] == "twig" for q in T.layout(s, r)) for s in (1, 2, 3)}
    print(got)
    assert got == {1: 1, 2: 0, 3: 0}


def test_weights_pick_the_mesh_mix():
    # weights 5, 5, 5, 1, 1, 1: the last three are 3 / 18 = 1 in 6 of the parts, over many parts
    r = {**R, "parts": 3000, "tile_cm": 1000.0, "twigs": [0, 0], "part_meshes": list("abcdef"),
         "part_weights": [5, 5, 5, 1, 1, 1]}
    p = T.layout(3, r)
    share = sum(q["mesh"] >= 3 for q in p) / len(p)
    print(f"clover share {share:.3f}, want about {1 / 6:.3f}")
    assert abs(share - 1 / 6) < 0.03


def test_height_scale_stands_each_part_inside_the_band():
    # tops 20 and 10 cm, band 6 to 10 cm: scale 0.3 to 0.5 for the first, 0.6 to 1.0 for the second
    r = {**R, "part_meshes": ["clump", "clover"], "height_cm": [6.0, 10.0], "twigs": [0, 0]}
    tops = [20.0, 10.0]
    for seed in range(10):
        for q in T.layout(seed, r, tops):
            h = q["sz"] * tops[q["mesh"]]
            assert 6.0 - 1e-9 <= h <= 10.0 + 1e-9, (q, h)


def test_height_without_tops_and_bad_weights_are_refused():
    for r, tops in (({**R, "height_cm": [6.0, 10.0]}, None), ({**R, "part_weights": [1, 2]}, None)):
        try:
            T.layout(1, r, tops)
        except ValueError as e:
            print("refused:", e)
        else:
            raise AssertionError(f"{r} was not refused")


def test_both_recipe_files_load():
    leaf = T.recipe({"parts": 5})
    lawn = T.recipe(name="gg_lawn.json")
    print(leaf["parts"], len(leaf["part_meshes"]), lawn["parts"], len(lawn["part_meshes"]))
    assert leaf["parts"] == 5 and len(leaf["part_meshes"]) == 9 and leaf["tile_cm"] == 200.0
    assert len(lawn["part_meshes"]) == len(lawn["part_weights"]) == 6
    assert lawn["folder"].startswith(T.FOLDERS[1].rstrip("/"))


def test_turf_recipe_loads_and_keeps_a_mown_height():
    turf = T.recipe(name="gg_turf.json")
    print(turf["parts"], len(turf["part_meshes"]), turf["height_cm"], turf["shape"])
    assert len(turf["part_meshes"]) == len(turf["part_weights"])
    assert turf["folder"].startswith(T.FOLDERS[1].rstrip("/"))
    # the scans all stand over 10 cm, so every part is scaled to a mown height
    lo, hi = turf["height_cm"]
    assert 5.0 <= lo <= hi <= 10.0
    tops = [30.0] * len(turf["part_meshes"])
    for q in T.layout(1, turf, tops):
        assert lo - 1e-9 <= q["sz"] * 30.0 <= hi + 1e-9, q


def test_a_variant_lays_over_the_base_and_the_default_is_picked():
    r = {"parts": 65, "name": "a", "default_variant": "big",
         "variants": {"small": {}, "big": {"parts": 130, "name": "b"}}}
    got, small = T.pick_variant(r), T.pick_variant(r, "small")
    print(got, small)
    assert got == {"parts": 130, "name": "b", "variant": "big"}
    assert small == {"parts": 65, "name": "a", "variant": "small"}


def test_stick_rows_are_the_variants_density_with_the_size_range_and_turn():
    # density 5.0 for the default, 3.5 for open70, worked by hand: 5.0 * 0.70 / 0.993 = 3.52, kept at 3.5
    s = {"meshes": ["/Game/stick"], "scale": [0.6, 1.3], "random_turn": True, "end_cull_m": 20.0,
         "density_per_100m2": {"opaque_130": 5.0, "opaque_open70": 3.5}}
    got = T.stick_rows(s, "opaque_open70")
    print(got)
    assert got == [["/Game/stick", 3.5, 20.0, None, {"scale": [0.6, 1.3], "random_turn": True}]]
    assert T.stick_rows(s, "opaque_130")[0][1] == 5.0
    # two meshes share the density: 3.5 / 2 = 1.75 each
    two = T.stick_rows({**s, "meshes": ["/Game/a", "/Game/b"]}, "opaque_open70")
    assert [r[:2] for r in two] == [["/Game/a", 1.75], ["/Game/b", 1.75]]


def test_stick_rows_refuse_an_unknown_variant_and_a_bad_range():
    s = {"meshes": ["m"], "scale": [1.3, 0.6], "random_turn": True, "end_cull_m": 20.0,
         "density_per_100m2": {"a": 1.0}}
    for variant in ("b", "a"):  # b has no density, a has the range upside down
        with pytest.raises(ValueError) as e:
            T.stick_rows(s, variant)
        print("refused:", e.value)


def test_the_open_variants_have_no_baked_twig_and_the_sticks_thin_with_them():
    raw = T.L.raw()
    sticks = raw["sticks"]
    dens = {v: T.stick_rows(sticks, v)[0][1] for v in ("opaque_130", "opaque_thin", "opaque_open70",
                                                        "opaque_open55")}
    print(dens)
    assert dens["opaque_130"] > dens["opaque_open70"] > dens["opaque_open55"] > 0
    # block 3, D-072: the owner's pick
    assert raw["default_variant"] == "opaque_open70_pulld"
    # the open tiles stay under the 19 part tile (88 percent cover) and 55 under 70
    r70, r55 = T.recipe(variant="opaque_open70"), T.recipe(variant="opaque_open55")
    assert 19 > r70["parts"] > r55["parts"] > 0
    for r in (r70, r55):
        twigs = sum(q["kind"] == "twig" for s in r["seeds"] for q in T.layout(s, r))
        print(r["variant"], r["parts"], twigs)
        assert twigs == 0 and r["lift_cm"] == [0.0, 4.0]


def test_an_unknown_variant_is_refused_and_no_variants_is_as_is():
    with pytest.raises(ValueError):
        T.pick_variant({"variants": {"a": {}}, "default_variant": "a"}, "b")
    assert T.pick_variant({"parts": 3}) == {"parts": 3}


def test_the_tile_maker_loads_only_meshes_the_copy_jobs_make_under_the_shared_root():
    # block 3 run: the tile maker loaded the base recipe's twig mesh for open 70 pulled, which has no twig
    # seed, so under _shared it asked for a twig copy no job makes. worked by hand: open 70 pulled has
    # twig_seeds [] over seeds 1 to 3, so no twig. the base has twig_seeds [1], so it needs one
    root = "/Game/Sites/_shared"
    r = T.recipe(variant="opaque_open70_pulld", root=root)
    made = {j["dest"] for j in T.L.copy_jobs(T.L.raw(), "opaque_open70_pulld", root)}
    loads = set(r["part_meshes"]) | ({r["twig_mesh"]} if T.needs_twig(r) else set())
    print("twig seeds", r["twig_seeds"], "needs twig", T.needs_twig(r), "not made", sorted(loads - made))
    assert not T.needs_twig(r) and loads <= made
    assert T.needs_twig(T.recipe(variant="opaque_130"))
    assert T.needs_twig({"seeds": [1], "twigs": [0, 2]}) and not T.needs_twig({"seeds": [1]})
