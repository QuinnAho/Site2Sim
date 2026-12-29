"""the golden site: build the gorge package offline from the stored raw window and compare it with
the stored results by tolerance. a rerun on the same machine must be bit-identical."""

import json

import numpy as np
import pytest
import rasterio
from pkg_helpers import GOLDEN, golden_sites

from site2sim.fetch import file_sha256
from site2sim.package.unreal import read_png8, read_png16
from site2sim.process import run_process
from site2sim.process.ground_tuning import NAMES
from site2sim.process.vector_grid import read_site_vector
from site2sim.request import load_request
from site2sim.validate import exit_code, run_validate
from site2sim.validate import tuning as T
from site2sim.validate.sampling import diff_fields

FLOAT_LAYERS = ["height", "canopy", "slope", "moisture", "wet", "cliff_foot", "channel"]
CODE_LAYERS = ["imagery", "biome", "forest_type", "light", "steep", "open_ground"]
OUTPUTS = [
    *[f"layers/{lid}.tif" for lid in FLOAT_LAYERS + CODE_LAYERS],
    "layers/biome.classes.json", "layers/forest_type.classes.json",
    "layers/vectors/flowlines.parquet", "layers/vectors/waterbodies.parquet",
    "unreal/height.png", "unreal/build.json", "unreal/checkpoints.json", "unreal/wet.png",
    "unreal/cover_0.png", "unreal/cover_1.png", "unreal/cover_2.png", "ATTRIBUTION.md",
    "site.json",
    *[f"layers/surface_{n}.tif" for n in NAMES], "layers/surface_class.tif",
    *[f"unreal/layer_{n}.png" for n in NAMES], "layers/trees.parquet", "unreal/trees.csv",
]
EXPECTED = GOLDEN / "expected"


def build(tmp):
    return run_process(load_request(GOLDEN / "request.json"), root=golden_sites(tmp)).site


def strip(d, drop=("sha256", "data_sha256", "tools")):
    """the json without hashes and tool versions, which differ across machines by design."""
    if isinstance(d, dict):
        return {k: strip(v, drop) for k, v in d.items() if k not in drop}
    if isinstance(d, list):
        return [strip(v, drop) for v in d]
    return d


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def golden(tmp_path_factory):
    return build(tmp_path_factory.mktemp("golden"))


def test_fixture_stays_small():
    total = sum(p.stat().st_size for p in GOLDEN.rglob("*") if p.is_file())
    print("fixture bytes", total)
    assert total < 1_300_000


def test_height_layer_matches_the_stored_one_within_1_mm(golden):
    with rasterio.open(golden / "layers/height.tif") as a, rasterio.open(EXPECTED / "layers/height.tif") as b:
        got, want = a.read(1), b.read(1)
        assert a.transform == b.transform and a.crs == b.crs
    diff = float(np.max(np.abs(got.astype(np.float64) - want)))
    # the gorge: 127 x 127, about 221.87 .. 296.89 m, read off the first real run
    print("shape", got.shape, "range", got.min(), got.max(), "max diff m", diff)
    assert got.shape == (127, 127)
    assert diff <= T.GOLDEN_FLOAT_TOL_M


@pytest.mark.parametrize("lid", FLOAT_LAYERS[1:])
def test_float_layers_match_within_the_tolerance(golden, lid):
    with rasterio.open(golden / f"layers/{lid}.tif") as a, rasterio.open(EXPECTED / f"layers/{lid}.tif") as b:
        got, want = a.read(), b.read()
        assert a.transform == b.transform and a.crs == b.crs
    diff = float(np.max(np.abs(got.astype(np.float64) - want)))
    print(lid, got.shape, got.min(), got.max(), "max diff", diff)
    assert got.shape == (1, 127, 127)
    # canopy and slope share the height tolerance: metres for canopy, and a slope from 1 mm heights
    assert diff <= T.GOLDEN_FLOAT_TOL_M


@pytest.mark.parametrize("lid", CODE_LAYERS)
def test_code_layers_match_exactly(golden, lid):
    # whole numbers: averaged imagery rounds, classes are picked, so a last-bit float difference before the
    # rounding could move an imagery value by 1 at most
    with rasterio.open(golden / f"layers/{lid}.tif") as a, rasterio.open(EXPECTED / f"layers/{lid}.tif") as b:
        got, want = a.read().astype(np.int32), b.read().astype(np.int32)
    diff = int(np.max(np.abs(got - want)))
    print(lid, got.shape, np.unique(got)[:8], "max diff", diff)
    assert diff <= (T.GOLDEN_IMAGE_TOL_STEPS if lid == "imagery" else 0)


@pytest.mark.parametrize("name", NAMES)
def test_surface_weights_match_within_1_step(golden, name):
    # 8-bit weights from float rules: a last-bit difference on another machine may move one by 1
    rel = f"layers/surface_{name}.tif"
    with rasterio.open(golden / rel) as a, rasterio.open(EXPECTED / rel) as b:
        got, want = a.read(1).astype(np.int32), b.read(1).astype(np.int32)
    png = read_png8(golden / f"unreal/layer_{name}.png").astype(np.int32)
    diff = int(np.max(np.abs(got - want)))
    print(name, "share", round(float(got.mean() / 255), 4), "max diff", diff)
    assert diff <= T.GOLDEN_IMAGE_TOL_STEPS
    assert np.array_equal(png, got)


def test_tree_table_matches(golden):
    got, _, _ = read_site_vector(golden / "layers/trees.parquet")
    want, _, _ = read_site_vector(EXPECTED / "layers/trees.parquet")
    print("trees", got.num_rows, "stored", want.num_rows)
    assert got.num_rows == want.num_rows
    for col in ("east_m", "north_m", "height_m", "crown_radius_m"):
        d = float(np.max(np.abs(np.asarray(got.column(col)) - np.asarray(want.column(col))), initial=0.0))
        print(col, "max diff", d)
        assert d <= T.GOLDEN_FLOAT_TOL_M
    assert got.column("species").to_pylist() == want.column("species").to_pylist()
    assert got.column("origin").to_pylist() == want.column("origin").to_pylist()


def test_attribution_matches(golden):
    assert (golden / "ATTRIBUTION.md").read_bytes() == (EXPECTED / "ATTRIBUTION.md").read_bytes()


def test_height_image_matches_within_1_step(golden):
    got, want = read_png16(golden / "unreal/height.png"), read_png16(EXPECTED / "unreal/height.png")
    diff = int(np.max(np.abs(got.astype(np.int32) - want)))
    print("max diff steps", diff)
    assert diff <= T.GOLDEN_IMAGE_TOL_STEPS


def test_build_and_manifest_match_the_stored_ones(golden):
    for rel in ("unreal/build.json", "site.json"):
        d = diff_fields(strip(load(EXPECTED / rel)), strip(load(golden / rel)), T.GOLDEN_FIELD_REL_TOL)
        print(rel, d)
        assert d == []
    b = load(golden / "unreal/build.json")
    # relief 296.89 - 221.87 = 75.02 m -> 7502 / 512 * 1.1 = 16.1 units -> up to a multiple of 5 = 20.
    # one step 20 / 128 = 0.15625 cm. 127 vertices at 1 m: vertex 0 at (-63, 63) m -> (-6300, -6300) cm
    print(b["scale_cm"], b["location_cm"], b["height_encoding"]["step_cm"])
    assert b["scale_cm"] == {"x": 100.0, "y": 100.0, "z": 20.0}
    assert b["height_encoding"]["step_cm"] == 0.15625
    assert (b["location_cm"]["x"], b["location_cm"]["y"]) == (-6300.0, -6300.0)
    assert b["landscape"] == {"components": 1, "sections": 2, "quads_per_section": 63, "vertices": 127}


def test_older_manifests_and_build_files_still_fit(golden):
    # site 0.3.0 to 0.10.0 and build 0.2.0 to 0.6.0 only add optional blocks, so a 0.2.0 manifest and a 0.1.0
    # build file without them still fit, with every older field in its place
    from site2sim.package.schema import BUILD_SCHEMA, SITE_SCHEMA, schema_errors

    m = load(golden / "site.json")
    print(list(m))
    old = ["schema_version", "site_id", "request_sha256", "request", "frame", "layers", "vectors",
           "attribution", "classes"]
    assert list(m)[:9] == old
    assert [c["name"] for c in m["classes"]] == list(NAMES)
    m["schema_version"], m["classes"] = "0.2.0", []
    for k in ("ground", "ground_materials", "scatter_assets", "tree_assets", "trees", "references",
              "ground_cover"):
        m.pop(k, None)
    b = load(golden / "unreal/build.json")
    b["schema_version"] = "0.1.0"
    for k in ("paint_layers", "trees", "checkpoints", "start", "scatter", "wet", "ground_cover"):
        b.pop(k)
    errs = schema_errors(m, SITE_SCHEMA) + schema_errors(b, BUILD_SCHEMA)
    print(errs)
    assert errs == []


def test_golden_package_validates(golden):
    rep = run_validate(golden)
    print(rep["summary"]["line"])
    assert exit_code(rep) == 0
    raw = next(r for r in rep["checks"] if r["id"] == "height.matches_raw")
    print(raw["measured"])
    assert raw["passed"]
    # the gorge has no water, no stream inside the square and a canopy too even to place against the
    # imagery, so those pairs are weak: no result with its reason, never a pass. it maps no road, so the
    # roads pair has nothing to compare: no result too, never a pass
    reg = {r["id"]: r for r in rep["checks"] if r["id"].startswith("registration.")}
    for cid, r in reg.items():
        print(cid, r["result"], r["evidence"][:120])
    weak = ["registration.canopy_ndvi", "registration.water_terrain", "registration.streams_terrain"]
    assert all(reg[c]["result"] == "no_result" and "no result" in reg[c]["evidence"] for c in weak)
    assert reg["registration.roads_imagery"]["result"] == "no_result"
    assert reg["registration.roads_imagery"]["evidence"].startswith("no result: nothing to compare")
    # and the gorge is all forest, so rung v1 has no open ground to compare: no result, the count and the
    # smallest count it needs in its measure
    v1 = {r["id"]: r for r in rep["checks"] if r["id"].startswith("terrain.v1")}
    for cid, r in v1.items():
        print(cid, r["result"], r["measured"], r["evidence"][:120])
    assert all(r["result"] == "no_result" for r in v1.values()) and len(v1) == 3
    assert v1["terrain.v1_bias"]["measured"]["cells"] < v1["terrain.v1_bias"]["measured"]["min_cells"]
    # trees.species says no result while rule n2 is off, which it is by default, trees.understory while the
    # understory is off and trees.trunk_offset while the trunk offset is
    assert set(rep["summary"]["no_result"]) == {*weak, "registration.roads_imagery", "trees.species",
                                                "trees.understory", "trees.trunk_offset", *v1}
    done = next(r for r in rep["checks"] if r["id"] == "layers.complete")
    print(done["result"], done["evidence"])
    assert done["result"] == "pass" and done["measured"] == 0
    # the report's rung sections: v1 says it catches gross errors only, and both carry their results
    rungs = {b["id"]: b for b in rep["rungs"]}
    print({k: [(c["id"], c["result"]) for c in b["checks"]] for k, b in rungs.items()})
    assert list(rungs) == ["V1", "V2"]
    assert "gross errors only" in rungs["V1"]["cannot_claim"]
    assert [c["result"] for c in rungs["V1"]["checks"]] == ["no_result"] * 3
    assert rungs["V1"]["checks"][0]["cells"] < rungs["V1"]["checks"][0]["min_cells"]


def test_rerun_is_bit_identical(tmp_path):
    a = build(tmp_path / "a")
    first = {rel: file_sha256(a / rel) for rel in OUTPUTS}
    # a second run in the same folder replaces the package, a third in a fresh folder starts clean
    run_process(load_request(GOLDEN / "request.json"), root=a.parent)
    again = {rel: file_sha256(a / rel) for rel in OUTPUTS}
    c = build(tmp_path / "c")
    fresh = {rel: file_sha256(c / rel) for rel in OUTPUTS}
    for rel in OUTPUTS:
        print(rel, first[rel][:12], again[rel][:12], fresh[rel][:12])
    assert first == again == fresh


def test_checkpoints_match_the_stored_ones(golden):
    got, want = load(golden / "unreal/checkpoints.json"), load(EXPECTED / "unreal/checkpoints.json")
    d = diff_fields(want, got, T.GOLDEN_FIELD_REL_TOL)
    print("heights", len(got["heights"]), "weights", len(got["weights"]), d[:3])
    assert d == []
