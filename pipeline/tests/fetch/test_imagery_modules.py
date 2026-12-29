"""naip_usgs, landfire_evt, usfs_bigmap: parsers from saved replies, the record, reruns, each loud failure."""

import json
import urllib.parse

import numpy as np
import pytest
import rasterio
from fetch_helpers import small_request
from imagery_helpers import FakeService, fake_grid, fixture, install, item_info, service_reply
from rasterio.transform import Affine

from site2sim.fetch import MODULES, FetchError, run_slot
from site2sim.fetch import landfire_evt as lf
from site2sim.fetch import naip_usgs as naip
from site2sim.fetch import usfs_bigmap as bm
from site2sim.request import parse_request

LF_CODES = [7292, 7303, 7317]  # open water and two oak forests, all in the saved table excerpt
BM_CODES = [0, 100, 500]


def req(slot, module):
    return parse_request(small_request(modules={slot: module}))


def table_text():
    from imagery_helpers import FIXTURES

    return (FIXTURES / "landfire_evt_2024_table_excerpt.csv").read_bytes()


def class_src(codes, dtype):
    grid, w, h = fake_grid()
    r, c = np.mgrid[0:h, 0:w]
    vals = np.array(codes, dtype=dtype)
    # blocks 7 rows by 5 columns, so a window holds several classes
    return grid, w, h, vals[(r // 7 + c // 5) % len(codes)][None]


def lf_fake(src, grid, w, h, **over):
    svc = service_reply("arcgis_landfire_evt_service.json", grid, w, h)
    svc.update(over)
    routes = {
        lf.SERVICE + "?f=json": svc,
        lf.TABLE_URL: table_text(),
        lf.SERVICE + "/legend": fixture("arcgis_landfire_evt_legend_excerpt.json"),
    }
    return FakeService(src, grid, routes, lf.SERVICE, [])


def test_registry_has_the_modules():
    assert MODULES["imagery"] == {
        "naip_usgs": "site2sim.fetch.naip_usgs",
        "naip_mirror": "site2sim.fetch.naip_mirror",
    }
    assert MODULES["biome"] == {"landfire_evt": "site2sim.fetch.landfire_evt"}
    assert MODULES["forest_type"] == {"usfs_bigmap": "site2sim.fetch.usfs_bigmap"}
    for mod in (naip, lf, bm):
        assert mod.SLOT in MODULES and MODULES[mod.SLOT][mod.NAME] == mod.__name__


# --- landfire


def test_landfire_table_and_names():
    table = lf.parse_table(table_text().decode())
    print(table)
    assert table[7292] == "Open Water" and table[-9999] == "Fill-NoData" and len(table) == 7
    legend = lf.parse_legend(fixture("arcgis_landfire_evt_legend_excerpt.json"))
    assert lf.names_for([7292, 7317], table, legend) == {
        7292: "Open Water",
        7317: "Allegheny-Cumberland Dry Oak Forest and Woodland",
    }
    with pytest.raises(FetchError, match="not in the attribute table"):
        lf.names_for([1234], table, legend)
    with pytest.raises(FetchError, match="legend does not list"):
        lf.names_for([7292], table, {"Something Else"})
    with pytest.raises(FetchError, match="no VALUE"):
        lf.parse_table("a,b\n1,2\n")
    with pytest.raises(FetchError, match="no labels"):
        lf.parse_legend({"layers": []})


def test_landfire_record_and_rerun(monkeypatch, sites):
    grid, w, h, src = class_src(LF_CODES, "int16")
    fake = lf_fake(src, grid, w, h)
    install(monkeypatch, fake)
    r = req("biome", "landfire_evt")
    rec, path = run_slot(r, "biome")
    print(json.dumps(rec.native, indent=1)[:600], rec.extra["class_counts"])
    assert [f.name for f in rec.files] == ["evt.tif", "classes.json"]
    assert rec.source.license and rec.source.license_url and rec.source.credit
    assert rec.native["crs"] == "EPSG:32631" and rec.native["pixel_size"] == [1.0, 1.0]
    assert rec.native["nodata"] == -9999.0 and rec.native["dtype"] == "int16"
    # the window is whole pixels, so its size is its bounds divided by the 1 m pixel
    x0, y0, x1, y1 = rec.native["bounds"]
    assert rec.native["width"] == round(x1 - x0) and rec.native["height"] == round(y1 - y0)
    assert (x0 - grid.c) % 1 == 0 and (grid.f - y1) % 1 == 0, "window is on the service lattice"
    asked = rec.extra["asked"]
    assert asked["interpolation"] == "RSP_NearestNeighbor" and asked["service_resampled"] is True
    assert asked["projection"] == "EPSG:32631" and asked["pixel_size"] == [1.0, 1.0]
    with rasterio.open(path / "evt.tif") as ds:
        a = ds.read(1)
        assert ds.dtypes[0] == "int16" and ds.crs.to_epsg() == 32631
    c0, r0 = round(x0 - grid.c), round(grid.f - y1)
    assert (a == src[0, r0 : r0 + a.shape[0], c0 : c0 + a.shape[1]]).all()
    classes = json.loads((path / "classes.json").read_text())["classes"]
    assert set(classes) == {str(c) for c in rec.extra["class_counts"]} and classes["7292"] == "Open Water"
    assert sum(rec.extra["class_counts"].values()) == a.size
    rec2, _ = run_slot(r, "biome")
    assert [(f.sha256, f.data_sha256) for f in rec2.files] == [(f.sha256, f.data_sha256) for f in rec.files]


def test_landfire_failures(monkeypatch, sites):
    grid, w, h, src = class_src(LF_CODES, "int16")
    r = req("biome", "landfire_evt")
    # the window runs off the service extent
    svc = service_reply("arcgis_landfire_evt_service.json", grid, w, h)
    svc["extent"]["xmin"] = grid.c + w - 3  # a sliver of the raster is left
    fake = lf_fake(src, grid, w, h)
    fake.routes[lf.SERVICE + "?f=json"] = svc
    install(monkeypatch, fake)
    with pytest.raises(FetchError, match="not inside the service's extent"):
        run_slot(r, "biome")
    # a window of nothing but nodata
    install(monkeypatch, lf_fake(np.full_like(src, -9999), grid, w, h))
    with pytest.raises(FetchError, match="no value"):
        run_slot(r, "biome")
    # a code the table does not know
    install(monkeypatch, lf_fake(np.full_like(src, 7000), grid, w, h))
    with pytest.raises(FetchError, match="not in the attribute table"):
        run_slot(r, "biome")
    # the service is not what the module expects
    install(monkeypatch, lf_fake(src, grid, w, h, bandCount=3))
    with pytest.raises(FetchError, match="expected 1 of S16"):
        run_slot(r, "biome")
    # an error reply with status 200 for the export
    fake = lf_fake(src, grid, w, h)
    fake.export = lambda url: b'{"error":{"code":400,"message":"bad"}}'
    install(monkeypatch, fake)
    with pytest.raises(FetchError, match="export error reply"):
        run_slot(r, "biome")
    assert not (sites / "test_site" / "raw" / "biome").exists(), "nothing is left behind"


# --- bigmap


def test_bigmap_names_from_the_service_description():
    names = bm.parse_names(fixture("arcgis_bigmap_ftg_service.json"))
    print(len(names), names[100], names[950], names[999])
    # the description lists 34 codes, counted by hand from 100 to 999. 950 has a non breaking space after it
    assert len(names) == 34
    assert names[100] == "White / red / jack pine group" and names[500] == "Oak / hickory group"
    assert names[950] == "Other western hardwoods group" and names[999] == "Nonstocked"
    assert bm.names_for([0, 100], names) == {0: None, 100: "White / red / jack pine group"}
    with pytest.raises(FetchError, match="does not name it"):
        bm.names_for([101], names)
    with pytest.raises(FetchError, match="no code and name list"):
        bm.parse_names({"serviceDescription": "<p>nothing</p>"})


def test_bigmap_record_and_failures(monkeypatch, sites):
    grid, w, h, src = class_src(BM_CODES, "uint16")
    svc = service_reply("arcgis_bigmap_ftg_service.json", grid, w, h)
    fake = FakeService(src, grid, {bm.SERVICE + "?f=json": svc}, bm.SERVICE, [])
    install(monkeypatch, fake)
    r = req("forest_type", "usfs_bigmap")
    rec, path = run_slot(r, "forest_type")
    print(rec.extra["class_counts"], rec.extra["unnamed_codes"])
    assert rec.native["dtype"] == "uint16" and rec.native["nodata"] is None
    assert rec.extra["unnamed_codes"] == [0]
    classes = json.loads((path / "classes.json").read_text())["classes"]
    assert classes == {"0": None, "100": "White / red / jack pine group", "500": "Oak / hickory group"}
    assert "CC0" in rec.source.license and rec.source.license_url.endswith("/metadata")
    rec2, _ = run_slot(r, "forest_type")
    assert (
        rec2.files[0].data_sha256 == rec.files[0].data_sha256 and rec2.files[0].sha256 == rec.files[0].sha256
    )
    # a code the service does not name
    fake.src = np.full_like(src, 123)
    with pytest.raises(FetchError, match="does not name it"):
        run_slot(r, "forest_type")


# --- naip


def naip_fake(src, grid, w, h, catalog=None):
    routes = {
        naip.SERVICE + "?f=json": fixture("arcgis_naip_service.json"),
        naip.SERVICE + "/query?": catalog or fixture("arcgis_naip_catalog_hocking_hills.json"),
        naip.SERVICE + "/146334/info": item_info("arcgis_naip_item_146334_info.json", grid, w, h),
        naip.SERVICE + "/146336/info": item_info("arcgis_naip_item_146336_info.json", grid, w, h),
    }
    return FakeService(src, grid, routes, naip.SERVICE, [])


def naip_src():
    grid, w, h = fake_grid()
    rng = np.random.default_rng(3)
    return grid, w, h, rng.integers(1, 255, size=(4, h, w), dtype=np.uint8)


def test_naip_items_from_the_saved_catalog():
    items = naip.parse_items(fixture("arcgis_naip_catalog_hocking_hills.json"))
    print(items)
    assert [i.oid for i in items] == [146334, 146336]
    # 1684972800000 ms is 19502 days after 1970-01-01, which is 2023-05-25
    assert {(i.year, i.acquired, i.resolution_m, i.bands) for i in items} == {(2023, "2023-05-25", 0.3, 4)}
    assert items[1].projection == "UTM 17N" and items[1].datum == "NAD83"
    with pytest.raises(FetchError, match="no naip imagery"):
        naip.parse_items({"features": []})
    with pytest.raises(FetchError, match="too many"):
        naip.parse_items({"features": [], "exceededTransferLimit": True})
    url = naip.catalog_url((-82.55, 39.41, -82.52, 39.44))
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
    assert q["where"] == "Category=1" and q["inSR"] == "4326" and json.loads(q["geometry"])["xmin"] == -82.55


def test_naip_record_and_rerun(monkeypatch, sites):
    grid, w, h, src = naip_src()
    fake = naip_fake(src, grid, w, h)
    install(monkeypatch, fake)
    r = req("imagery", "naip_usgs")
    rec, path = run_slot(r, "imagery")
    print(rec.extra["year"], rec.extra["native_pixel_size_m"], rec.extra["band_means"], rec.native["bounds"])
    assert rec.extra["year"] == 2023 and rec.extra["native_pixel_size_m"] == 0.3
    assert rec.extra["bands"] == ["red", "green", "blue", "nir"]
    assert rec.native["bands"] == 4 and rec.native["dtype"] == "uint8" and rec.native["crs"] == "EPSG:32631"
    assert rec.source.release == "2023-05-25" and rec.source.license and rec.source.credit
    exports = [u for u in fake.calls if "/exportImage?" in u]
    assert exports, "the module exported"
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(exports[0]).query))
    assert (
        q["bandIds"] == "0,1,2,3" and q["interpolation"] == "RSP_NearestNeighbor" and q["imageSR"] == "32631"
    )
    assert json.loads(q["mosaicRule"])["lockRasterIds"] == [146334, 146336]
    x0, y0, x1, y1 = rec.native["bounds"]
    c0, r0 = round(x0 - grid.c), round(grid.f - y1)
    with rasterio.open(path / "imagery.tif") as ds:
        a = ds.read()
    assert (a == src[:, r0 : r0 + a.shape[1], c0 : c0 + a.shape[2]]).all(), "lossless and in place"
    assert rec.extra["band_means"] == [float(b.mean()) for b in a]
    assert rec.extra["asked"]["service_limit_px"] == [4000, 4000]
    rec2, _ = run_slot(r, "imagery")
    assert (
        rec2.files[0].data_sha256 == rec.files[0].data_sha256 and rec2.files[0].sha256 == rec.files[0].sha256
    )


def test_naip_failures(monkeypatch, sites):
    grid, w, h, src = naip_src()
    r = req("imagery", "naip_usgs")
    # no cover
    install(monkeypatch, naip_fake(src, grid, w, h, catalog={"features": []}))
    with pytest.raises(FetchError, match="no naip imagery"):
        run_slot(r, "imagery")
    # blank cells, all four bands 0
    blank = src.copy()
    blank[:, h // 2 - 12 : h // 2 + 12, w // 2 - 12 : w // 2 + 12] = 0  # the middle, where the window is
    install(monkeypatch, naip_fake(blank, grid, w, h))
    with pytest.raises(FetchError, match="blank cells"):
        run_slot(r, "imagery")
    # two items on shifted grids
    fake = naip_fake(src, grid, w, h)
    other = Affine(grid.a, 0, grid.c + 0.4, 0, grid.e, grid.f)
    fake.routes[naip.SERVICE + "/146334/info"] = item_info("arcgis_naip_item_146334_info.json", other, w, h)
    install(monkeypatch, fake)
    with pytest.raises(FetchError, match="shifted pixel grids"):
        run_slot(r, "imagery")
    # an item with three bands
    fake = naip_fake(src, grid, w, h)
    bad = item_info("arcgis_naip_item_146336_info.json", grid, w, h)
    bad["bandCount"] = 3
    fake.routes[naip.SERVICE + "/146336/info"] = bad
    install(monkeypatch, fake)
    with pytest.raises(FetchError, match="expected 4 of U8"):
        run_slot(r, "imagery")
    # items that do not reach the window
    fake = naip_fake(src, grid, w, h)
    far = Affine(grid.a, 0, grid.c + 5000, 0, grid.e, grid.f)
    for oid in (146334, 146336):
        fake.routes[f"{naip.SERVICE}/{oid}/info"] = item_info(f"arcgis_naip_item_{oid}_info.json", far, w, h)
    install(monkeypatch, fake)
    with pytest.raises(FetchError, match="not inside the service's extent"):
        run_slot(r, "imagery")
    assert not (sites / "test_site" / "raw" / "imagery").exists()
