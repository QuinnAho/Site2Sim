"""the fixture's ground surface, found as the build finds it. no unreal."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import gg_ground as G  # noqa: E402

ROOT = "/Game/Fab/Megascans/Surfaces"
RULES = {"ground_material": {"layers": {
    "forest_floor": {"scan_id": "ulzoadon", "scan_size_m": 4.0},
    "grass": {"scan_id": "oilpq0", "scan_size_m": 1.0}}}}


def installed(folder, sid, tier="High", tier_dir="tier_1", size="4K", suffixes=("B", "N", "ORM", "H")):
    return [f"{ROOT}/{folder}/{tier}/{sid}_{tier_dir}/Textures/T_{sid}_{size}_{s}" for s in suffixes]


def test_the_forest_floor_tiles_at_four_metres():
    # 4 m scan: one tile per 400 cm, so uv per cm is 1 / 400 = 0.0025
    paths = installed("forest_floor_a_ulzoadon", "ulzoadon") + installed("grass_b_oilpq0", "oilpq0")
    got = G.surface("ulzoadon", paths, RULES)
    print(got)
    assert got["layer"] == "forest_floor" and got["uv_per_cm"] == 0.0025
    base = f"{ROOT}/forest_floor_a_ulzoadon/High/ulzoadon_tier_1/Textures/T_ulzoadon_4K_B"
    assert got["textures"]["base_colour"] == f"{base}.T_ulzoadon_4K_B"
    assert set(got["textures"]) == {"base_colour", "normal", "orm"}


def test_the_grass_tiles_at_one_metre():
    got = G.surface("oilpq0", installed("grass_b_oilpq0", "oilpq0"), RULES)
    print(got)
    assert got["layer"] == "grass" and got["uv_per_cm"] == 0.01


def test_a_missing_tier_or_an_unknown_scan_says_so():
    with pytest.raises(LookupError, match="not installed"):
        G.surface("oilpq0", installed("grass_b_oilpq0", "oilpq0", "Medium", "tier_2", "2K"), RULES)
    with pytest.raises(LookupError, match="no ground layer"):
        G.surface("nope", [], RULES)


def test_the_real_rules_name_both_surfaces():
    # the build's own land use file: the two surfaces part e draws
    for sid, size in (("ulzoadon", 4.0), ("oilpq0", 1.0)):
        got = G.surface(sid, installed(f"x_{sid}", sid))
        print(sid, got["scan_size_m"])
        assert got["scan_size_m"] == size


def test_asset_paths_reads_the_folder(tmp_path):
    f = tmp_path / "Fab" / "Megascans" / "Surfaces" / "grass_b_oilpq0" / "High" / "oilpq0_tier_1" / "Textures"
    f.mkdir(parents=True)
    (f / "T_oilpq0_4K_B.uasset").write_bytes(b"")
    got = G.asset_paths(tmp_path)
    print(got)
    assert got == [f"{ROOT}/grass_b_oilpq0/High/oilpq0_tier_1/Textures/T_oilpq0_4K_B"]


def test_the_lift_gain_is_the_builds_rule_target_over_measured():
    # hand worked: the table's forest floor is the measured 0.154 since block 3 (was 0.09, 4.737),
    # 0.154 / 0.019 = 8.105, grass 0.12 / 0.102 = 1.176
    paths = installed("forest_floor_a_ulzoadon", "ulzoadon") + installed("grass_b_oilpq0", "oilpq0")
    table = G.surface("ulzoadon", paths, RULES, albedo_target="table")
    assert table["albedo_gain"] == pytest.approx(8.105, abs=1e-3) and table["albedo_target"] == 0.154
    assert table["albedo_measured"] == 0.019
    oak = G.surface("ulzoadon", paths, RULES, albedo_target="oak_litter_measured")
    assert oak["albedo_gain"] == pytest.approx(8.105, abs=1e-3) and "Kothari" in oak["albedo_source"]
    grass = G.surface("oilpq0", paths, RULES, albedo_target="table")
    assert grass["albedo_gain"] == pytest.approx(1.176, abs=1e-3)
    by_number = G.surface("ulzoadon", paths, RULES, albedo_target=0.1)
    assert by_number["albedo_gain"] == pytest.approx(5.263, abs=1e-3)


def test_no_target_leaves_the_surface_as_it_was():
    got = G.surface("ulzoadon", installed("forest_floor_a_ulzoadon", "ulzoadon"), RULES)
    assert set(got) == {"scan_id", "layer", "scan_size_m", "uv_per_cm", "textures"}


def test_a_lift_with_nothing_to_lift_from_says_so():
    with pytest.raises(LookupError, match="no lift target named"):
        G.lift_gain("oilpq0", "oak_litter_measured", RULES)
    rules = {"ground_material": {"layers": {"x": {"scan_id": "nomeasure", "scan_size_m": 1.0}}}}
    with pytest.raises(LookupError, match="no measured albedo"):
        G.lift_gain("nomeasure", "table", rules)
