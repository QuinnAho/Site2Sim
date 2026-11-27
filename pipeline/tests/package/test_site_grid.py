"""raw raster to site grid: the grid, the datum record, the warp and the loud failures."""

import numpy as np
import pytest
import rasterio
from pkg_helpers import plane, small_request, write_raw

from site2sim.process import ProcessError, load_raw, run_process
from site2sim.process.height import RULE
from site2sim.process.site_grid import datum_operation, site_grid, warp_to_site_grid
from site2sim.request import site_hash


def test_site_grid_puts_pixel_centres_on_vertices():
    g = site_grid(small_request())
    print(g)
    # 22 vertices at 1 m: first vertex at -10.5, so the pixel corner is at -11 and the top at +11
    assert (g.cols, g.rows) == (22, 22)
    assert tuple(g.transform)[:6] == (1.0, 0.0, -11.0, 0.0, -1.0, 11.0)
    assert g.crs.startswith("+proj=tmerc +lat_0=45.000000 +lon_0=6.000000")


def test_datum_operation_names_the_nad83_shift():
    req = small_request(centre={"lat": 39.43, "lon": -82.54})
    op = datum_operation("EPSG:26917", req.frame.crs)
    print(op["description"], op["accuracy_m"], op["better_but_unavailable"][:2])
    # proj's default for nad83 to wgs84 is epsg 1188, a zero shift good to 4 m
    assert "NAD83 to WGS 84 (1)" in op["description"]
    assert op["accuracy_m"] == 4.0
    assert op["pipeline"].startswith("+proj=pipeline")
    assert op["better_but_unavailable"], "grid-based shifts exist, proj only lacks the files"


def test_warp_of_a_plane_is_the_plane(tmp_path):
    req = small_request()
    raw = write_raw(tmp_path, req) / "elevation.tif"
    lay = warp_to_site_grid(raw, req, RULE)
    # bilinear of a plane on the same grid spacing is the plane itself
    e = -10.5 + np.arange(22)
    n = 10.5 - np.arange(22)
    want = plane(e[None, :], n[:, None])
    diff = float(np.max(np.abs(lay.data - want)))
    print("nw vertex", lay.data[0, 0], "want 192.125, max diff", diff)
    assert lay.data.dtype == np.float32
    assert lay.empty_cells == 0
    assert diff < 1e-4


def test_process_writes_a_cog_height_layer(tmp_path):
    req = small_request()
    write_raw(tmp_path, req)
    res = run_process(req, root=tmp_path)
    site, layers = res.site, res.layers
    p = site / "layers" / "height.tif"
    with rasterio.open(p) as ds:
        print(ds.profile, ds.tags(ns="IMAGE_STRUCTURE"))
        assert ds.tags(ns="IMAGE_STRUCTURE")["LAYOUT"] == "COG"
        assert ds.nodata is None
        assert tuple(ds.transform)[:6] == (1.0, 0.0, -11.0, 0.0, -1.0, 11.0)
        assert float(ds.read(1)[0, 0]) == pytest.approx(192.125, abs=1e-4)
    assert layers[0].file == "layers/height.tif"
    assert not (site / ".package.partial").exists() and not (site / ".package.old").exists()


def test_a_raw_window_too_small_fails_and_writes_nothing(tmp_path):
    req = small_request()
    # 9.5 m half side does not reach the outer vertices at 10.5 m
    write_raw(tmp_path, req, half_m=9.5)
    with pytest.raises(ProcessError, match="cells have no value") as e:
        run_process(req, root=tmp_path)
    print(e.value)
    site = tmp_path / req.site_id
    assert sorted(p.name for p in site.iterdir()) == ["raw"]


def test_a_hole_fails(tmp_path):
    req = small_request()
    # a 3 x 3 hole: the centre cell's four bilinear neighbours all sit inside it
    write_raw(tmp_path, req, hole=(slice(12, 15), slice(12, 15)))
    with pytest.raises(ProcessError, match="cells have no value") as e:
        run_process(req, root=tmp_path)
    print(e.value)


def test_raw_from_another_site_geometry_fails(tmp_path):
    req = small_request()
    write_raw(tmp_path, req)
    other = small_request(fetch_margin_m=4)
    with pytest.raises(ProcessError, match="another site geometry") as e:
        run_process(other, root=tmp_path)
    print(e.value)


def test_record_survives_a_request_with_more_slots(tmp_path):
    # the case that started this: fetched under one slot, read under seven
    req = small_request()
    write_raw(tmp_path, req)
    site = tmp_path / req.site_id
    more = small_request(modules={
        "elevation": "usgs_3dep", "canopy": "meta_chm_v2", "imagery": "naip_usgs", "vectors": "overture",
        "biome": "landfire_evt", "forest_type": "usfs_bigmap", "hydrography": "usgs_3dhp",
    }, seed=99)
    rec, raw = load_raw(site, RULE, more)
    print(rec["site_sha256"][:12], raw)
    assert rec["site_sha256"] == site_hash(more)
    with pytest.raises(ProcessError, match="another site geometry"):
        load_raw(site, RULE, small_request(fetch_margin_m=4, modules=more.modules))
    with pytest.raises(ProcessError, match="came from module usgs_3dep"):
        load_raw(site, RULE, small_request(modules={"elevation": "other_dem"}))


def test_a_failed_rerun_keeps_the_old_package(tmp_path):
    req = small_request()
    write_raw(tmp_path, req)
    site = run_process(req, root=tmp_path).site
    before = (site / "layers" / "height.tif").read_bytes()
    # break the raw file so the second run fails on its hash
    (site / "raw" / "elevation" / "elevation.tif").write_bytes(b"not a tif")
    with pytest.raises(ProcessError, match="does not match its record"):
        run_process(req, root=tmp_path)
    assert (site / "layers" / "height.tif").read_bytes() == before
