"""the land-use rule file: the default is what the code ran on, a request can name its own copy, a bad
file fails with the file and the key, and a widened road changes the ribbon and nothing past it."""

import copy
import json

import numpy as np
import pytest
import shapely
from pkg_helpers import GOLDEN, golden_sites, small_request
from rasterio.transform import Affine

from site2sim.process import ground_tuning as G
from site2sim.process import run_process
from site2sim.process import scatter_tuning as T
from site2sim.process import surface_tuning as S
from site2sim.process.land_use_rules import (
    DEFAULT_FILE,
    RulesError,
    default_rules,
    load_rules,
    rules_problems,
    rules_sha256,
    use_rules,
)
from site2sim.process.ribbons import ribbon_cover, segment_pieces
from site2sim.request import RequestError, load_request, parse_request, request_hash

# 21 x 21 cells of 1 m, centres at -10 .. 10 east and north
SHAPE = (21, 21)
TR = Affine(1.0, 0, -10.5, 0, -1.0, 10.5)


def user_copy(**edit) -> dict:
    d = copy.deepcopy(default_rules())
    for path, value in edit.items():
        *keys, last = path.split("__")
        node = d
        for k in keys:
            node = node[k]
        node[last] = value
    return d


def test_the_default_file_is_the_tables_the_code_reads():
    d = default_rules()
    print(len(d["surfaces"]["table"]), "layers,", len(d["scatter"]["classes"]), "scatter classes")
    assert [s["name"] for s in G.SURFACES] == [s["name"] for s in d["surfaces"]["table"]]
    assert G.NAMES == [s["name"] for s in G.SURFACES]
    assert G.ROAD_WIDTH_M == d["surfaces"]["road_width_m"] and G.ROAD_WIDTH_M["secondary"] == 7.0
    assert G.PAVED_CLASSES == set(d["surfaces"]["paved_classes"])
    assert list(S.SURFACE_ASSETS) == list(d["ground_material"]["layers"])
    assert list(T.CLASSES) == list(d["scatter"]["classes"]) and len(T.CLASSES) == 13
    # the shipped file is the one checked in the package folder
    assert json.loads(DEFAULT_FILE.read_text(encoding="utf-8")) == d


def test_a_misspelt_layer_fails_naming_the_file_and_the_key(tmp_path):
    bad = user_copy()
    bad["scatter"]["classes"]["lady_fern"]["layers"] = ["forst_floor"]
    f = tmp_path / "mine.json"
    f.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(RulesError) as e:
        load_rules(f)
    print(e.value)
    msg = str(e.value)
    assert "mine.json" in msg and "scatter.classes.lady_fern.layers.0" in msg and "forst_floor" in msg


def test_a_misspelt_ground_material_layer_fails(tmp_path):
    bad = user_copy()
    bad["ground_material"]["layers"]["asfalt"] = bad["ground_material"]["layers"].pop("asphalt")
    problems = rules_problems(bad)
    print(problems)
    assert [k for k, _ in problems] == ["ground_material.layers.asfalt"]


@pytest.mark.parametrize("edit,key", [
    ({"surfaces__road_width_default_m": -1}, "surfaces.road_width_default_m"),
    ({"surfaces__paved_tags": "paved"}, "surfaces.paved_tags"),
])
def test_schema_breaks_name_their_key(edit, key):
    problems = rules_problems(user_copy(**edit))
    print(problems)
    assert problems and problems[0][0] == key


def test_an_unknown_key_and_a_file_that_is_not_json_fail(tmp_path):
    bad = user_copy()
    bad["surfaces"]["road_widths"] = {}
    assert any("road_widths" in m for _, m in rules_problems(bad))
    f = tmp_path / "broken.json"
    f.write_text("{not json", encoding="utf-8")
    with pytest.raises(RulesError, match="broken.json"):
        load_rules(f)
    with pytest.raises(RulesError, match="cannot read"):
        load_rules(tmp_path / "missing.json")


def test_a_widened_road_changes_the_ribbon_and_nothing_past_its_reach():
    line = shapely.LineString([(-10, 0), (10, 0)])
    before = ribbon_cover(segment_pieces("secondary", None, None, None, line), SHAPE, TR, "asphalt")
    widths = {**default_rules()["surfaces"]["road_width_m"], "secondary": 11.0}
    wide = user_copy(surfaces__road_width_m=widths)
    with use_rules(wide):
        assert G.ROAD_WIDTH_M["secondary"] == 11.0
        after = ribbon_cover(segment_pieces("secondary", None, None, None, line), SHAPE, TR, "asphalt")
    assert G.ROAD_WIDTH_M["secondary"] == 7.0  # the default is back
    changed = np.abs(after - before) > 0
    rows = np.where(changed.any(axis=1))[0]
    north = 10 - rows  # row 10 is north 0
    print("rows that changed, as north metres:", sorted(north.tolist()))
    # half 3.5 -> 5.5, the fade is clip(reach - d + 0.5): 4 m out goes 0 -> 1, 5 m out goes 0 -> 1, 3 m
    # stays 1 and 6 m stays 0
    assert sorted(set(north.tolist())) == [-5, -4, 4, 5]
    assert after.sum() > before.sum()
    # the rows within 5 m are 1, the rows past 6 m stay 0
    assert (after[5:16] == 1.0).all() and (after[:4] == 0.0).all() and (after[17:] == 0.0).all()


def test_use_rules_puts_the_default_back_even_when_the_block_fails():
    edited = user_copy(surfaces__road_width_default_m=9.0)
    with pytest.raises(ZeroDivisionError), use_rules(edited):
        assert G.ROAD_WIDTH_DEFAULT_M == 9.0
        raise ZeroDivisionError
    assert G.ROAD_WIDTH_DEFAULT_M == 3.0


def test_a_request_rules_key_is_optional_relative_and_part_of_the_hash(tmp_path):
    base = small_request()
    d = base.to_dict()
    assert "rules" not in d
    with_rules = parse_request({**d, "rules": "mine.json"}, tmp_path)
    print(with_rules.to_dict()["rules"], with_rules.rules_path)
    assert with_rules.rules_path == tmp_path / "mine.json"
    assert request_hash(with_rules) != request_hash(base)
    assert parse_request(d).rules_path is None
    with pytest.raises(RequestError, match="rules"):
        parse_request({**d, "rules": 3})


def test_load_request_reads_the_rules_path_beside_the_request(tmp_path):
    d = json.loads((GOLDEN / "request.json").read_text(encoding="utf-8"))
    (tmp_path / "request.json").write_text(json.dumps({**d, "rules": "my/rules.json"}), encoding="utf-8")
    assert load_request(tmp_path / "request.json").rules_path == tmp_path / "my" / "rules.json"


def test_a_copy_of_the_default_gives_the_same_package_and_records_the_file(tmp_path):
    d = json.loads((GOLDEN / "request.json").read_text(encoding="utf-8"))
    one = run_process(load_request(GOLDEN / "request.json"), root=golden_sites(tmp_path / "a")).site
    (tmp_path / "rules.json").write_bytes(DEFAULT_FILE.read_bytes())
    (tmp_path / "request.json").write_text(json.dumps({**d, "rules": "rules.json"}), encoding="utf-8")
    two = run_process(load_request(tmp_path / "request.json"), root=golden_sites(tmp_path / "b")).site
    m1 = json.loads((one / "site.json").read_text(encoding="utf-8"))
    m2 = json.loads((two / "site.json").read_text(encoding="utf-8"))
    print(m2["land_use_rules"])
    assert m2["land_use_rules"] == {"path": "rules.json", "sha256": rules_sha256(DEFAULT_FILE)}
    assert "land_use_rules" not in m1
    # the manifest differs by the record, the request and its hash. every other file is the same bytes
    for name in ("layers/surface_class.tif", "unreal/layer_asphalt.png", "layers/trees.parquet"):
        assert (one / name).read_bytes() == (two / name).read_bytes(), name
    assert G.ROAD_WIDTH_M["secondary"] == 7.0
