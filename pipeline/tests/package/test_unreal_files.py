"""the engine's files: build.json's numbers worked by hand, and the 16-bit image round trip."""

import json

import numpy as np
import pytest
from pkg_helpers import small_request, write_raw

from site2sim.frames.height_encoding import HeightEncoding
from site2sim.frames.landscape_layout import Layout
from site2sim.package.unreal import build_json, landscape_location_cm, read_png16, write_png16
from site2sim.process import run_process


def test_location_of_the_example_layout():
    # 2017 vertices at 1 m: vertex 0 is 1008 m west and 1008 m north of the centre.
    # engine X east, Y south, cm: (-100800, -100800). z0 274.38 m -> 27438 cm
    loc = landscape_location_cm(Layout(16, 2, 63), 1.0, HeightEncoding(274.38, 25))
    print(loc)
    assert loc == pytest.approx({"x": -100800.0, "y": -100800.0, "z": 27438.0})


def test_build_json_fields():
    b = build_json("s", "abc", Layout(16, 2, 63), 1.0, HeightEncoding(274.38, 25), "unreal/height.png", "f00",
                   "NAVD88")
    print(json.dumps(b, indent=1))
    assert b["landscape"] == {"components": 16, "sections": 2, "quads_per_section": 63, "vertices": 2017}
    assert b["scale_cm"] == {"x": 100.0, "y": 100.0, "z": 25.0}
    # z scale 25: one step is 25 / 128 = 0.1953125 cm, the range is z0 +- 256 * 25 cm = +- 64 m
    enc = b["height_encoding"]
    assert enc["step_cm"] == 0.1953125
    assert enc["min_m"] == pytest.approx(274.38 - 64.0)
    assert enc["max_m"] == pytest.approx(274.38 + 64.0 - 0.001953125)
    assert b["heightmap"]["row0"] == "north" and not b["heightmap"]["flip_y"]


def test_png16_round_trip_is_exact(tmp_path):
    a = np.array([[0, 1, 32768], [65535, 256, 4097]], dtype=np.uint16)
    p = tmp_path / "h.png"
    write_png16(p, a)
    back = read_png16(p)
    print(back)
    assert back.dtype == np.uint16 and np.array_equal(back, a)


def test_process_writes_engine_files_that_decode_to_the_layer(tmp_path):
    req = small_request()
    write_raw(tmp_path, req)
    res = run_process(req, root=tmp_path)
    b = json.loads((res.site / "unreal" / "build.json").read_text(encoding="utf-8"))
    # plane 200 + 0.5 e - 0.25 n over +-10.5 m: min 200 - 5.25 - 2.625 = 192.125, max 207.875.
    # relief 15.75 m -> 1575 / 512 * 1.1 = 3.38 units, up to the floor of 5. z0 is mid relief, 200 m
    print(b["scale_cm"], b["location_cm"], b["height_encoding"]["z0_m"])
    assert b["scale_cm"]["z"] == 5.0
    assert b["height_encoding"]["z0_m"] == pytest.approx(200.0)
    # 22 vertices: vertex 0 at (-10.5, 10.5) m -> (-1050, -1050) cm
    assert b["location_cm"] == pytest.approx({"x": -1050.0, "y": -1050.0, "z": 20000.0})
    v = read_png16(res.site / "unreal" / "height.png")
    h = HeightEncoding(b["height_encoding"]["z0_m"], b["height_encoding"]["scale_z"]).decode(v)
    err = float(np.max(np.abs(h - res.layers[0].layer.data)))
    # half a step is 5 / 128 / 2 cm = 0.195 mm
    print("max decode error m", err)
    assert err <= 5 / 128 / 2 / 100 + 1e-9
    # north is row 0: the north-west vertex is 192.125, the south-west one 192.125 + 0.25 * 21 = 197.375
    assert h[0, 0] < h[-1, 0]
