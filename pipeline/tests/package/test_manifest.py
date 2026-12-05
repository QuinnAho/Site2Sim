"""the manifest: its blocks, its schema, and the build file's schema."""

import json

import pytest
from pkg_helpers import small_request, write_raw

from site2sim.fetch import file_sha256
from site2sim.package.manifest import lock_sha256
from site2sim.package.schema import BUILD_SCHEMA, SITE_SCHEMA, schema_errors
from site2sim.process import run_process


@pytest.fixture
def package(tmp_path):
    req = small_request()
    write_raw(tmp_path, req)
    return run_process(req, root=tmp_path).site


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def test_site_json_fits_its_schema(package):
    m = load(package / "site.json")
    errs = schema_errors(m, SITE_SCHEMA)
    print(list(m), errs)
    assert m["schema_version"] == "0.10.0"
    # 0.2.0 adds vectors and attribution after layers. every 0.1.0 field keeps its name and place.
    # 0.3.0 adds ground and trees after classes, only when the package has canopy and imagery.
    # 0.4.0 adds references, only when the request names a reference slot
    # 0.5.0 adds ground_materials after ground, so only beside it
    # 0.8.0 adds frame.anchor and request.anchor, only when the request names an anchor
    # 0.9.0 adds request.rules and the land_use_rules block, only when the request names a rules file
    assert list(m) == ["schema_version", "site_id", "request_sha256", "request", "frame", "layers", "vectors",
                       "attribution", "classes", "provenance", "determinism", "checks"]
    assert errs == []


def test_build_json_fits_its_schema(package):
    errs = schema_errors(load(package / "unreal" / "build.json"), BUILD_SCHEMA)
    print(errs)
    assert errs == []


def test_schema_fails_a_missing_block_and_a_bad_hash(package):
    m = load(package / "site.json")
    del m["frame"]
    m["layers"][0]["sha256"] = "xyz"
    errs = schema_errors(m, SITE_SCHEMA)
    print(errs)
    assert any("'frame' is a required property" in e for e in errs)
    assert any(e.startswith("layers/0/sha256") for e in errs)


def test_layer_entry_carries_file_hash_module_and_source(package):
    m = load(package / "site.json")
    lay = m["layers"][0]
    rec = load(package / "raw" / "elevation" / "fetch.json")
    print(json.dumps(lay, indent=1)[:1500])
    assert lay["file"] == "layers/height.tif"
    assert lay["sha256"] == file_sha256(package / "layers" / "height.tif")
    assert (lay["module"], lay["module_version"]) == ("height", 1)
    assert lay["raw"]["module"] == "usgs_3dep"
    assert lay["source"] == rec["source"]
    # the plane runs 192.125 .. 207.875 over the grid
    # mean of a plane over a centred grid is its centre value, 200
    assert lay["stats"] == pytest.approx({"min": 192.125, "max": 207.875, "mean": 200.0}, abs=1e-4)


def test_frame_and_provenance(package):
    m = load(package / "site.json")
    f = m["frame"]
    print(f, m["provenance"]["outputs"])
    assert f["vertical_datum"] == "NAVD88"
    assert f["geoid_offset_m"] is None and f["geoid_offset_reason"]
    assert f["grid"]["transform"] == [1.0, 0.0, -11.0, 0.0, -1.0, 11.0]
    outs = {o["file"]: o["sha256"] for o in m["provenance"]["outputs"]}
    assert sorted(outs) == ["ATTRIBUTION.md", "layers/channel.tif", "layers/cliff_foot.tif",
                            "layers/height.tif", "layers/moisture.tif", "layers/slope.tif",
                            "layers/steep.tif", "layers/wet.tif", "unreal/build.json",
                            "unreal/checkpoints.json", "unreal/height.png"]
    for rel, h in outs.items():
        assert file_sha256(package / rel) == h
    assert m["checks"] == "validation/report.json"


def test_lock_hash_ignores_line_endings():
    assert lock_sha256("a\r\nb\r\n") == lock_sha256("a\nb\n")


def test_a_0_1_0_manifest_still_fits_the_schema(package):
    # 0.2.0 only adds optional fields, so a step 1 manifest without them is still valid
    m = load(package / "site.json")
    m["schema_version"] = "0.1.0"
    for k in ("vectors", "attribution"):
        m.pop(k)
    m["provenance"]["outputs"] = [o for o in m["provenance"]["outputs"] if o["file"] != "ATTRIBUTION.md"]
    for lay in m["layers"]:
        for k in ("derived_from", "method", "bands", "classes"):
            lay.pop(k, None)
    errs = schema_errors(m, SITE_SCHEMA)
    print(errs)
    assert errs == []
