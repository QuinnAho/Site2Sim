"""the step 2 raster layers on the site grid: averaged bands, class codes by nearest, canopy, and slope
from height, each worked by hand on a small site."""

import json

import numpy as np
import pytest
import rasterio
from pkg_helpers import json_writer, small_request, tif_writer, write_raw, write_slot
from rasterio.transform import Affine

from site2sim.process import run_process
from site2sim.process.slope import slope_deg

ALL = {"elevation": "usgs_3dep", "canopy": "meta_chm_v2", "imagery": "naip_usgs", "biome": "landfire_evt",
       "forest_type": "usfs_bigmap"}


def imagery_source(n_fine: int = 104, half: float = 13.0) -> np.ndarray:
    # 0.25 m pixels over +-13 m in the site frame. band b holds 10 * (b + 1) on even columns and
    # 10 * (b + 1) + 4 on odd ones, so any 1 m cell (4 x 4 fine pixels, two of each) averages to
    # 10 * (b + 1) + 2: red 12, green 22, blue 32, nir 42
    cols = np.arange(n_fine)
    base = np.stack([np.full((n_fine, n_fine), 10 * (b + 1), np.uint8) for b in range(4)])
    return (base + (cols % 2 == 1)[None, None, :] * 4).astype(np.uint8)


def write_all(tmp_path, req):
    write_raw(tmp_path, req)
    crs = req.frame.crs
    # canopy at 1 m in the site frame, a ramp c = 10 + 0.5 e. bilinear of a ramp is the ramp, so every
    # vertex reads 10 + 0.5 e exactly
    e = -13.0 + 0.5 + np.arange(26)
    canopy = np.broadcast_to(10 + 0.5 * e[None, :], (26, 26)).astype(np.float32)
    write_slot(tmp_path, req, "canopy", "meta_chm_v2",
               {"canopy.tif": tif_writer(canopy, Affine(1, 0, -13, 0, -1, 13), crs)})
    write_slot(tmp_path, req, "imagery", "naip_usgs",
               {"imagery.tif": tif_writer(imagery_source(), Affine(0.25, 0, -13, 0, -0.25, 13), crs)})
    # 10 m class cells: west half 7303, east half 7321
    codes = np.where(np.arange(4)[None, :] < 2, 7303, 7321).repeat(4, 0).astype(np.int16)
    table = {"source": "test", "classes": {"7303": "oak", "7321": "mesic"}}
    write_slot(tmp_path, req, "biome", "landfire_evt", {
        "evt.tif": tif_writer(codes, Affine(10, 0, -20, 0, -10, 20), crs, nodata=-9999),
        "classes.json": json_writer(table),
    })
    ft = np.zeros((4, 4), np.uint16)
    write_slot(tmp_path, req, "forest_type", "usfs_bigmap", {
        "forest_type.tif": tif_writer(ft, Affine(10, 0, -20, 0, -10, 20), crs),
        "classes.json": json_writer({"source": "test", "classes": {"0": None, "500": "oak / hickory"}}),
    })


@pytest.fixture
def built(tmp_path):
    req = small_request(modules=ALL)
    write_all(tmp_path, req)
    return run_process(req, root=tmp_path)


def test_every_layer_is_built_in_order(built):
    ids = [lay.rule.layer for lay in built.layers]
    print(ids)
    assert ids == ["height", "canopy", "imagery", "biome", "forest_type", "slope", "moisture",
                   "light", "wet", "steep", "cliff_foot", "channel", "open_ground"]


def test_imagery_cells_are_the_average_of_the_fine_pixels(built):
    with rasterio.open(built.site / "layers" / "imagery.tif") as ds:
        a = ds.read()
        print(ds.count, ds.dtypes, ds.descriptions, ds.colorinterp, a[:, 0, 0])
        assert ds.descriptions == ("red", "green", "blue", "nir")
        # nir must not be read as alpha
        assert ds.colorinterp[3].name == "undefined"
    assert a.dtype == np.uint8 and a.shape == (4, 22, 22)
    for b, want in enumerate((12, 22, 32, 42)):
        assert np.all(a[b] == want), (b, np.unique(a[b]))


def test_canopy_is_bilinear_in_metres(built):
    c = next(lay for lay in built.layers if lay.rule.layer == "canopy").layer.data
    # vertex 0 is at e = -10.5: 10 + 0.5 * -10.5 = 4.75. the last at 10.5: 15.25
    print(c[0, 0], c[0, -1], c.dtype)
    assert c.dtype == np.float32
    assert c[0, 0] == pytest.approx(4.75, abs=1e-5) and c[0, -1] == pytest.approx(15.25, abs=1e-5)


def test_class_layers_keep_codes_and_their_tables(built):
    b = next(lay for lay in built.layers if lay.rule.layer == "biome")
    d = b.layer.data
    # columns west of e = 0 are 7303, east 7321. vertex col 10 is e = -0.5, col 11 is e = 0.5
    print(d.dtype, np.unique(d), d[0, 10], d[0, 11])
    assert d.dtype == np.int16 and set(np.unique(d)) == {7303, 7321}
    assert d[0, 10] == 7303 and d[0, 11] == 7321
    table = json.loads((built.site / "layers" / "biome.classes.json").read_text(encoding="utf-8"))
    assert table["classes"] == {"7303": "oak", "7321": "mesic"}
    m = json.loads((built.site / "site.json").read_text(encoding="utf-8"))
    entry = next(x for x in m["layers"] if x["id"] == "forest_type")
    print(entry["classes"], entry["stats"])
    assert entry["classes"]["file"] == "layers/forest_type.classes.json"
    assert entry["stats"] == {"min": 0.0, "max": 0.0, "mean": 0.0}


def test_slope_of_a_plane_tilted_10_degrees_is_10_everywhere():
    # h = tan(10 deg) * e: one cell east rises tan(10) = 0.17633 m at 1 m pitch
    n = 9
    e = np.arange(n, dtype=np.float64)
    h = np.tan(np.radians(10.0)) * np.broadcast_to(e[None, :], (n, n))
    s = slope_deg(h, 1.0)
    print(s[4, 4], s[0, 0], s.min(), s.max())
    assert np.allclose(s[1:-1, 1:-1], 10.0, atol=1e-9)
    # the odd reflection extends a plane exactly, so the edge reads 10 too
    assert np.allclose(s, 10.0, atol=1e-9)


def test_slope_of_a_plane_tilted_both_ways():
    # dz/dx = 0.3, dz/dy = 0.4 (rows run south): gradient 0.5, atan(0.5) = 26.565 deg. pitch 2 m doubles
    # the run, so heights rise 0.6 and 0.8 per cell
    rows, cols = np.mgrid[0:7, 0:7].astype(np.float64)
    h = 0.6 * cols + 0.8 * rows
    s = slope_deg(h, 2.0)
    print(s[3, 3])
    assert np.allclose(s, np.degrees(np.arctan(0.5)), atol=1e-9)


def test_slope_layer_is_written_from_the_height_layer(tmp_path):
    req = small_request()
    write_raw(tmp_path, req)
    res = run_process(req, root=tmp_path)
    slope = next(lay for lay in res.layers if lay.rule.layer == "slope")
    # the test plane is 200 + 0.5 e - 0.25 n: gradient hypot(0.5, 0.25) = 0.559, atan -> 29.206 deg
    want = np.degrees(np.arctan(np.hypot(0.5, 0.25)))
    print(slope.layer.data[5, 5], want, slope.derived_from)
    assert slope.derived_from == ("height",)
    assert np.allclose(slope.layer.data, want, atol=1e-3)
    m = json.loads((res.site / "site.json").read_text(encoding="utf-8"))
    entry = next(x for x in m["layers"] if x["id"] == "slope")
    assert entry["resampling"] == "none" and entry["derived_from"] == ["height"] and entry["method"]
