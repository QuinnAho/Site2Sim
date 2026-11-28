"""the surface table and the rule of unreal.surfaces, on hand-made paint layers."""

from site2sim.package.manifest import ground_materials_block
from site2sim.process import surface_tuning as S
from site2sim.process.ground_tuning import NAMES
from site2sim.validate.surface_checks import surface_problems


def layers():
    return [{"name": n, "surface": S.surface_for(n)} for n in NAMES]


def test_the_table_names_every_paint_layer_once_and_nothing_else():
    print(list(S.SURFACE_ASSETS), NAMES)
    assert list(S.SURFACE_ASSETS) == list(NAMES)


def test_every_surface_has_a_real_size_a_projection_and_a_source():
    for name, s in S.SURFACE_ASSETS.items():
        if s is None:
            continue
        print(name, s["scan_id"], s["scan_size_m"], s["projection"])
        assert 0 < s["scan_size_m"] <= 100
        assert s["projection"] in S.PROJECTIONS
        assert s["listing"].startswith("https://www.fab.com/listings/")
    full = S.surface_for("grass")
    assert (full["source"], full["license"], full["date"]) == (S.SOURCE, S.LICENSE, S.DATE)


def test_a_layer_with_no_pick_says_so(monkeypatch):
    # a layer with no table row keeps its flat colour, so patch one row out
    monkeypatch.setitem(S.SURFACE_ASSETS, "rock", None)
    assert S.surface_for("rock") is None
    block = ground_materials_block(layers())
    print(block[3])
    assert block[3] == {"layer": "rock", "surface": None}
    assert block[1]["scan_id"] == "oilpq0" and block[1]["license"] == S.LICENSE


def test_rock_is_the_cliff_scan_on_world_axes():
    r = S.surface_for("rock")
    assert (r["scan_id"], r["projection"], r["scan_size_m"]) == ("wgoradh", "world_axes", 2.0)


def test_the_true_layers_have_no_problems():
    ls = layers()
    assert surface_problems(ls, S.SURFACE_ASSETS, ground_materials_block(ls)) == []


def test_swapped_surfaces_are_named():
    ls = layers()
    by = {p["name"]: p for p in ls}
    by["grass"]["surface"], by["asphalt"]["surface"] = by["asphalt"]["surface"], by["grass"]["surface"]
    got = surface_problems(ls, S.SURFACE_ASSETS, ground_materials_block(ls))
    print(got)
    assert got == ["grass: surface tkjlddjcw, the table gives oilpq0",
                   "asphalt: surface oilpq0, the table gives tkjlddjcw"]


def test_a_missing_field_a_stray_table_row_and_a_stale_manifest_are_named():
    ls = layers()
    block = ground_materials_block(ls)
    del ls[0]["surface"]
    table = {**S.SURFACE_ASSETS, "snow": None}
    got = surface_problems(ls, table, block)
    print(got)
    assert "the surface table names snow, which is not a paint layer" in got
    assert "forest_floor: no surface field, want a surface or null" in got
    assert "site.json's ground_materials do not match build.json's surfaces" in got
    assert surface_problems(layers(), S.SURFACE_ASSETS, None) == ["site.json has no ground_materials block"]
