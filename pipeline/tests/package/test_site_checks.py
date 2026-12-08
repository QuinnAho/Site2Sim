"""the site package checks on a true package: every one green, and the pure helpers worked by hand."""

import numpy as np
import pytest
from pkg_helpers import small_request, write_raw
from rasterio.transform import Affine

from site2sim.process import run_process
from site2sim.validate import REGISTRY
from site2sim.validate.sampling import bilinear_at, diff_fields, max_3x3
from site2sim.validate.subject import SitePackage


@pytest.fixture
def results(tmp_path):
    req = small_request()
    write_raw(tmp_path, req)
    site = run_process(req, root=tmp_path).site
    return {r.check.id: r for r in REGISTRY.run(SitePackage(site))}


def test_every_check_is_green_on_a_true_package(results):
    # the request names only the elevation slot, so a height-only package is complete. a check whose
    # layer the request never asked for has nothing to check: no result, never a pass and never a fail
    for r in results.values():
        print(r.check.id, r.result, r.measured, r.evidence[:100])
    assert not [r.check.id for r in results.values() if r.result == "fail"]
    assert results["layers.complete"].result == "pass"
    assert results["height.matches_raw"].result == "pass" and results["slope.values"].result == "pass"
    for r in results.values():
        if r.result == "no_result":
            assert r.evidence.startswith("no result") and r.passed is False
    # canopy, imagery, ground, trees and every rung check have nothing here
    assert results["canopy.values"].result == "no_result" and results["trees.placement"].result == "no_result"


def test_the_ids_of_steps_1_to_4(results):
    # the check ids are names in the report, so a rename is a contract change
    assert list(results) == [
        "manifest.schema", "files.hashes", "frame.matches_request",
        # lane g1, the world anchor, beside the frame it checks
        "frame.anchor",
        "layer.grid", "height.values",
        "unreal.height_roundtrip", "unreal.build_matches", "layers.attribution", "raw.belongs_to_request",
        "height.matches_raw",
        # step 2
        "canopy.values", "slope.values", "imagery.values", "classes.codes", "vectors.geometry",
        "attribution.file",
        "registration.canopy_ndvi",
        # step 3
        "ground.weights_sum", "ground.surfaces_present", "unreal.paint_layers", "ground.shares",
        "trees.placement", "trees.heights", "trees.filled_clear", "trees.density", "unreal.trees_csv",
        "trees.seeded", "trees.crowns", "trees.stand", "trees.cliffs", "trees.trunk_offset",
        "trees.understory", "trees.species",
        # step 4, rung v1
        "terrain.v1_bias", "terrain.v1_rmse", "terrain.v1_shift",
        # step 4, rung v2
        "registration.water_terrain", "registration.roads_imagery", "registration.streams_terrain",
        # step 4, a package holds what its request named
        "layers.complete",
        # lane 2a, the points the built level is read back at
        "unreal.checkpoints",
        # lane 2b, the surface each paint layer shows
        "unreal.surfaces",
        # lane 2d, the ground scatter
        "unreal.scatter",
        # lane 2e, where each tree stands and how big
        "unreal.trees",
        # lane gp step 1, the ground score layers
        "scores.light", "scores.wet", "scores.steep", "scores.open_ground", "scores.classes_present",
        # lane gp step 2, the wet image for the ground material
        "unreal.wet",
        # lane gp step 3 part 1, the cover maps
        "unreal.cover", "unreal.cover_bound", "unreal.cover_shows", "unreal.cover_classes",
        "unreal.cover_cap",
        # lane gp step 4 part 1, the two terrain fields
        "scores.cliff_foot", "scores.channel",
    ]


def test_expected_outputs_follow_the_request_by_hand():
    from site2sim.validate.complete_check import expected_outputs, missing, rules

    layers, vectors = rules()
    height_only = expected_outputs({"elevation"}, layers, vectors)
    print(height_only)
    # height is always built and slope is derived from it, then the two engine files. nothing else
    assert height_only == ["layers/height.tif", "layers/slope.tif", "unreal/height.png", "unreal/build.json"]
    slots = {"elevation", "canopy", "imagery", "hydrography", "ref_elevation"}
    full = expected_outputs(slots, layers, vectors)
    print(full)
    # canopy, imagery and slope bring the ground masks: 7 surfaces, the class layer, 7 paint images, then
    # the tree table and its csv. hydrography brings two vector files, the reference its raw record
    assert full[:4] == ["layers/height.tif", "layers/canopy.tif", "layers/imagery.tif", "layers/slope.tif"]
    assert full[4:6] == ["layers/vectors/flowlines.parquet", "layers/vectors/waterbodies.parquet"]
    assert len(full) == 4 + 2 + 2 + 7 + 1 + 7 + 2 + 1 and full[-1] == "raw/ref_elevation/fetch.json"
    assert "layers/biome.tif" not in full
    # a file the manifest lists but the disk lacks is missing, and so is one on disk the manifest forgot
    got = missing(["a", "b", "c"], {"a", "b"}, lambda f: f != "b")
    print(got)
    assert got == ["b", "c"]


def test_a_plane_matches_its_raw_window_exactly(results):
    m = results["height.matches_raw"].measured
    print(m)
    # raw centres sit on whole metres, the layer's vertices on half metres, and bilinear of a plane
    # sampled bilinearly again is still the plane: 0 up to float32 rounding of ~200 m (about 1e-5 m).
    # a half-cell slip would show as 0.5 m * slope 0.5 = 0.25 m
    assert m["max_all_m"] < 1e-3
    # inside +-10.5 m: centres -10 .. 10, 21 x 21 = 441
    assert m["points"] == 441


def test_roundtrip_is_within_half_a_step(results):
    print(results["unreal.height_roundtrip"].measured)
    assert results["unreal.height_roundtrip"].measured <= 0.5 + 1e-6


def test_bilinear_at_on_a_plane():
    # a 3 x 3 grid with corner (0, 3), centres at 0.5, 1.5, 2.5. value = x + 10 y at the centres
    tr = Affine(1, 0, 0, 0, -1, 3)
    xs, ys = np.meshgrid([0.5, 1.5, 2.5], [2.5, 1.5, 0.5])
    data = xs + 10 * ys
    got = bilinear_at(data, tr, [1.0, 2.5, 0.1], [2.0, 0.5, 1.0])
    print(got)
    # (1, 2) -> 1 + 20 = 21. (2.5, 0.5) is a centre -> 7.5. x 0.1 is outside the outer centre -> nan
    assert got[0] == pytest.approx(21.0) and got[1] == pytest.approx(7.5) and np.isnan(got[2])


def test_diff_fields_and_max_3x3():
    want = {"a": 1.0, "b": {"c": [1, 2]}, "e": "x"}
    d = diff_fields(want, {"a": 1.0 + 1e-12, "b": {"c": [1, 3]}, "f": 0}, 1e-9)
    print(d)
    assert d == ["b/c/1: 3, want 2", "e: missing", "f: not expected"]
    a = np.zeros((4, 4))
    a[0, 0] = 5
    m = max_3x3(a)
    # the 5 reaches its own cell and the three around it, nothing further
    assert m[1, 1] == 5 and m[0, 1] == 5 and m[2, 2] == 0
