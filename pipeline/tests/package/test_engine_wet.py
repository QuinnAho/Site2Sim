"""lane gp step 2, piece 1: the wet score as unreal/wet.png. the round trip, the grid, no layer no file,
and the check with a true pass and (in test_faults) true fails."""

import numpy as np
import pytest
from pkg_helpers import GOLDEN, golden_sites

from site2sim.fetch import file_sha256
from site2sim.package.unreal import read_png8
from site2sim.process import engine_wet as E
from site2sim.process import run_process
from site2sim.request import load_request
from site2sim.validate import wet_checks as C


def test_round_trip_is_within_one_step():
    w = np.random.default_rng(3).random((40, 50)).astype(np.float32)
    w[0, 0], w[0, 1] = 0.0, 1.0
    img = E.wet_to_8bit(w)
    err = np.abs(E.wet_from_8bit(img) - w).max()
    print("max err steps", err * 255)
    assert img.dtype == np.uint8 and err <= 1 / 255
    assert img[0, 0] == 0 and img[0, 1] == 255
    assert E.wet_to_8bit(np.array([[0.5, np.nan, 2.0, -1.0]], np.float32)).tolist() == [[128, 0, 255, 0]]


def test_a_north_only_pattern_stays_north(tmp_path):
    w = np.zeros((6, 8), np.float32)
    w[0, :] = 1.0  # row 0 is the north edge
    block = E.write_wet(tmp_path, w)
    got = read_png8(tmp_path / E.WET_PNG)
    assert got.shape == (6, 8)
    assert (got[0] == 255).all() and (got[1:] == 0).all()
    assert block == {"file": "unreal/wet.png", "sha256": file_sha256(tmp_path / E.WET_PNG), "width": 8,
                     "height": 6, "scale": "0 to 255 for wet 0 to 1"}


def test_no_wet_layer_no_file(tmp_path):
    assert E.write_wet(tmp_path, None) is None
    assert not (tmp_path / "unreal").exists()


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    sites = golden_sites(tmp_path_factory.mktemp("g"))
    return run_process(load_request(GOLDEN / "request.json"), root=sites).site


def test_package_wet_matches_the_paint_grid(site):
    import json

    b = json.loads((site / "unreal/build.json").read_text())
    wet = read_png8(site / "unreal/wet.png")
    paint = read_png8(site / b["paint_layers"][0]["file"])
    print("wet", wet.shape, "paint", paint.shape, "mean", wet.mean())
    assert wet.shape == paint.shape
    assert (b["wet"]["width"], b["wet"]["height"]) == (paint.shape[1], paint.shape[0])
    assert b["wet"]["sha256"] == file_sha256(site / "unreal/wet.png")
    assert 1 < wet.mean() < 254


def test_wet_problems_pass_and_fail():
    layer = np.linspace(0, 1, 12, dtype=np.float32).reshape(3, 4)
    img = E.wet_to_8bit(layer)
    assert C.wet_problems(img, layer, (3, 4)) == []
    assert C.wet_problems(np.flipud(img), layer, (3, 4))
    assert C.wet_problems(img[:, :-1], layer, (3, 4))
    assert C.wet_problems(img, layer, (4, 4))
