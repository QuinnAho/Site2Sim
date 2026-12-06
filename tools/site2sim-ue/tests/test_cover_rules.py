"""the cover maps' engine-side rules, with no unreal: groups by route, the textures, the texel-on-vertex
numbers, grass varieties and plant plans. numbers worked by hand."""
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[3] / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"
sys.path.insert(0, str(PLUGIN))
from site2sim_build import cover_rules as C  # noqa: E402

NUM = {"wpo_disable_cm": 2000, "dynamic_shadow": False, "sampler_seed": 4242, "collision_min_cm": 100.0}
PARAMS = {"GrassDensity": 1.0, "ClutterDensity": 0.5, "CullScale": 2.0}


def row(name, group, kind="static", on=True, density=2.0, param="GrassDensity"):
    return {"class": name, "group": group, "kind": kind, "enabled": on, "density_per_m2": density,
            "density_param": param, "cull_m": [50.0, 100.0], "scale": [0.8, 1.2], "sink_cm": 5.0}


def gc():
    return {"groups": [
        {"group": "lawn", "route": "grass_type", "file": "unreal/cover_0.png", "channel": "r"},
        {"group": "fern", "route": "pcg", "file": "unreal/cover_0.png", "channel": "b"},
        {"group": "forb", "route": "grass_type", "file": "unreal/cover_1.png", "channel": "a"},
        {"group": "empty", "route": "grass_type", "file": "unreal/cover_2.png", "channel": "g"}],
        "classes": [row("clumps", "lawn"), row("clover", "lawn", on=False), row("lady", "fern"),
                    row("anemone", "forb", kind="megaplant"), row("sorrel", "forb"),
                    row("nothing", "empty", on=False)]}


def test_groups_by_route_keep_only_enabled_static_rows():
    g = C.groups(gc(), "grass_type")
    print([(x["group"], [c["class"] for c in rows]) for x, rows in g])
    assert [(x["group"], [c["class"] for c in rows]) for x, rows in g] == [("lawn", ["clumps"]),
                                                                          ("forb", ["sorrel"])]
    assert [c["class"] for c in C.stored_classes(gc())] == ["lady"]
    assert [c["class"] for c in C.megaplants(gc())] == ["anemone"]


def test_files_used_once_each_in_order():
    assert C.files_used(C.groups(gc(), "grass_type")) == ["unreal/cover_0.png", "unreal/cover_1.png"]
    assert C.texture_name("unreal/cover_1.png") == "T_s2s_cover_1"


def test_layer_coords_put_a_texel_centre_on_each_vertex():
    scale, pan = C.layer_coords(64)
    # vertex 10 reads u = 10/64 + 0.5/64, the centre of texel 10
    assert scale == 64.0 and abs(10 / scale + pan - 10.5 / 64) < 1e-12


def test_variety_splits_density_over_meshes_in_the_engines_unit():
    v = C.variety(row("clumps", "lawn", density=3.0), 3, PARAMS, NUM)
    print(v)
    # 3 per m2 is 300 per 100 m2, over 3 meshes 100 each. cull 50 and 100 m at a scale of 2
    assert v["density_per_100m2"] == 100.0 and v["cull_cm"] == (10000, 20000)
    assert v["wpo_disable_cm"] == 2000 and v["dynamic_shadow"] is False


def test_texture_transform_centres_texels_on_vertices():
    build = {"landscape": {"vertices": 2017}, "scale_cm": {"x": 100.0, "y": 100.0},
             "location_cm": {"x": -100800.0, "y": -100800.0}}
    centre, scale = C.texture_transform(build, 27000.0)
    # the grid's middle is 1008 quads in, the data spans 2017 quads: texel 0 runs from -0.5 to 0.5 quads
    assert centre == (0.0, 0.0, 27000.0) and scale == (100850.0, 100850.0, 1.0)
    assert centre[0] - scale[0] == -100800.0 - 50.0


def test_plant_plan_bakes_the_knob_and_names_the_map():
    p = C.plant_plan(row("lady", "fern", density=0.4, param="ClutterDensity"), gc()["groups"][1], PARAMS,
                     ["m"], 120.0, NUM)
    print(p)
    assert p["rate"] == 0.2 and p["channel"] == "BLUE" and p["file"] == "unreal/cover_0.png"
    assert p["collision"] is True and p["cull"] == (10000, 20000) and p["tag"] == "s2s.scatter.lady"


def test_grass_groups_add_the_leaf_litter_only_when_its_switch_is_on():
    assert C.grass_groups_wanted(("lawn", "rough_grass"), False, "leaf_litter") == ("lawn", "rough_grass")
    assert C.grass_groups_wanted(("lawn",), True, "leaf_litter") == ("lawn", "leaf_litter")
