"""copernicus_glo30: tile names, a float32 window read through the real path, the geoid sample, the record."""

import json

import numpy as np
import pytest
import rasterio
from fetch_helpers import LAT, LON, small_request
from rasterio.transform import Affine

from site2sim.fetch import FetchError, run_slot
from site2sim.fetch import copernicus_glo30 as m
from site2sim.request import parse_request

ARCSEC = 1 / 3600


def make_ll(path, data, lon0, lat0, px, dtype="float32"):
    """a small tiled lon/lat geotiff with no nodata tag, like the real tiles."""
    with rasterio.open(
        path, "w", driver="GTiff", width=data.shape[1], height=data.shape[0], count=1, dtype=dtype,
        crs="EPSG:4326", transform=Affine(px, 0, lon0, 0, -px, lat0), tiled=True, blockxsize=16,
        blockysize=16,
    ) as ds:
        ds.write(data.astype(dtype), 1)
    return path


def plane_grid(lon0, lat0, px, rows, cols):
    # value = 10 * lon + lat at each pixel centre, so a bilinear sample anywhere is exact
    lon = lon0 + (np.arange(cols) + 0.5) * px
    lat = lat0 - (np.arange(rows) + 0.5) * px
    return 10 * lon[None, :] + lat[:, None]


def geoid_grids(tmp_path):
    # egm: 0.25 deg grid around the test point. navd: a 0..360 grid that does not reach lon 6
    egm = make_ll(tmp_path / "egm.tif", plane_grid(5.0, 46.0, 0.25, 8, 8), 5.0, 46.0, 0.25)
    navd = make_ll(tmp_path / "navd.tif", plane_grid(230.0, 50.0, 0.25, 8, 8), 230.0, 50.0, 0.25)
    return {"EGM2008": str(egm), "NAVD88": str(navd)}


def test_tile_names_match_the_researched_tile():
    # the yosemite tile from the research note is the cell with its south-west corner at 37 n, 120 w
    assert m.tile_name(37, -120) == "Copernicus_DSM_COG_10_N37_00_W120_00_DEM"
    # worked by hand: -0.5 floors to -1, which is S01 and W001
    assert m.tile_name(-1, -1) == "Copernicus_DSM_COG_10_S01_00_W001_00_DEM"
    # the hocking hills window sits in the cell 39..40 n, 83..82 w
    names = m.tiles_for_bounds((-82.555, 39.418, -82.525, 39.442))
    print(names, m.tile_url(names[0]))
    assert names == ["Copernicus_DSM_COG_10_N39_00_W083_00_DEM"]
    assert m.tile_url(names[0]) == (
        "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N39_00_W083_00_DEM/"
        "Copernicus_DSM_COG_10_N39_00_W083_00_DEM.tif"
    )


def test_a_window_on_a_degree_line_takes_two_tiles_and_a_huge_one_fails():
    two = m.tiles_for_bounds((5.999, 44.99, 6.001, 44.999))
    print(two)
    assert two == ["Copernicus_DSM_COG_10_N44_00_E005_00_DEM", "Copernicus_DSM_COG_10_N44_00_E006_00_DEM"]
    # a box that ends exactly on 45 n does not reach the 45 cell
    assert m.tiles_for_bounds((6.1, 44.5, 6.2, 45.0)) == ["Copernicus_DSM_COG_10_N44_00_E006_00_DEM"]
    with pytest.raises(FetchError, match="9 tiles"):
        m.tiles_for_bounds((5.5, 44.5, 7.5, 46.5))


def test_bilinear_and_the_geoid_sample(tmp_path):
    # values 0, 1 on the top row and 2, 3 below: at (0.25, 0.5) the top is 0.25, the bottom 2.25,
    # and halfway down 1.25
    assert m.bilinear(np.array([[0.0, 1.0], [2.0, 3.0]]), 0.25, 0.5) == pytest.approx(1.25)
    grids = geoid_grids(tmp_path)
    g = m.geoid_heights(LAT, LON, grids)
    print(json.dumps(g, indent=1))
    # worked by hand: 10 * 6.0 + 45.0 = 105.0
    assert g["EGM2008"]["geoid_m"] == pytest.approx(105.0, abs=1e-4)
    assert g["NAVD88"]["geoid_m"] is None and "does not cover" in g["NAVD88"]["reason"]
    # a 0..360 grid takes lon + 360: -0.5 is 359.5, so 10 * 359.5 + 45.1 = 3640.1
    wrap = make_ll(tmp_path / "wrap.tif", plane_grid(359.0, 46.0, 0.25, 8, 8), 359.0, 46.0, 0.25)
    assert m.grid_value(str(wrap), -0.5, 45.1)["geoid_m"] == pytest.approx(3640.1, abs=1e-3)


def test_window_read_keeps_float32_and_records_the_datum_gap(tmp_path):
    # a 1 arc second tile from 5.99 to 6.01 e and 44.99 to 45.01 n: 72 x 72 cells
    data = plane_grid(5.99, 45.01, ARCSEC, 72, 72).astype(np.float32)
    tif = make_ll(tmp_path / "t.tif", data, 5.99, 45.01, ARCSEC)
    req = parse_request(small_request(modules={"ref_elevation": "copernicus_glo30"}))
    out = tmp_path / "out"
    out.mkdir()
    rec = m.build(req, [str(tif)], out, geoid_grids(tmp_path))
    with rasterio.open(out / m.OUT_NAME) as ds:
        a = ds.read(1)
        print(ds.shape, ds.transform, a.min(), a.max())
        assert ds.dtypes[0] == "float32" and ds.crs.to_epsg() == 4326
    # worked by hand: the 12.5 m fetch square is 12.5 / 30.9 = 0.40 cells north and 12.5 / 21.9 = 0.57
    # cells east of the centre, which sits on a cell edge (45.0 is 36 cells below 45.01), so the window
    # is 2 rows and 2 or 3 columns
    assert a.shape[0] == 2 and a.shape[1] in (2, 3)
    assert rec.slot == "ref_elevation" and rec.module == "copernicus_glo30"
    assert rec.vertical_datum == "EGM2008"
    assert "Copernicus WorldDEM-30" in rec.source.credit and rec.source.license_url == m.LICENSE_URL
    assert rec.extra["geoid_at_centre"]["EGM2008"]["geoid_m"] == pytest.approx(105.0, abs=1e-4)
    assert "reference" in rec.extra["role"]


def test_loud_failures(tmp_path):
    req = parse_request(small_request(modules={"ref_elevation": "copernicus_glo30"}))
    with pytest.raises(FetchError, match="tile read failed") as e:
        m.build(req, [str(tmp_path / "missing.tif")], tmp_path, {})
    print(e.value)
    ints = make_ll(tmp_path / "i.tif", np.ones((72, 72)), 5.99, 45.01, ARCSEC, dtype="int16")
    with pytest.raises(FetchError, match="expected float32"):
        m.build(req, [str(ints)], tmp_path, {})


def test_fetch_through_the_slot_leaves_two_files(tmp_path, sites, monkeypatch):
    tif = make_ll(tmp_path / "t.tif", plane_grid(5.99, 45.01, ARCSEC, 72, 72), 5.99, 45.01, ARCSEC)
    monkeypatch.setattr(m, "tile_url", lambda name: str(tif))
    monkeypatch.setattr(m, "GEOID_GRIDS", geoid_grids(tmp_path))
    req = parse_request(small_request(modules={"ref_elevation": "copernicus_glo30"}))
    rec, target = run_slot(req, "ref_elevation")
    print(sorted(p.name for p in target.iterdir()))
    assert sorted(p.name for p in target.iterdir()) == ["fetch.json", "ref_elevation.tif"]
    saved = json.loads((target / "fetch.json").read_text(encoding="utf-8"))
    assert saved["source"]["license"] == m.LICENSE
    assert saved["extra"]["geoid_at_centre"]["EGM2008"]["geoid_m"] == pytest.approx(105.0, abs=1e-4)
