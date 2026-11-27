"""meta_chm_v2: the tile maths, a uint8 window read through the real path, the record, the failures."""

import json

import numpy as np
import pytest
import rasterio
from fetch_helpers import FRAME, small_request
from rasterio.transform import Affine

from site2sim.fetch import FetchError, run_slot
from site2sim.fetch import meta_chm_v2 as m
from site2sim.request import parse_request


def make_u8(path, data, x0, y0, px=1.0):
    """a small tiled uint8 geotiff with no nodata tag, like the real tiles."""
    with rasterio.open(
        path, "w", driver="GTiff", width=data.shape[1], height=data.shape[0], count=1, dtype="uint8",
        crs=FRAME.crs, transform=Affine(px, 0, x0, 0, -px, y0), tiled=True, blockxsize=16, blockysize=16,
    ) as ds:
        ds.write(data, 1)
    return path


def ramp8(rows, cols, r0=0, c0=0):
    # value = (row * 7 + col) mod 200, so a cell says roughly where it came from and never hits 255
    r, c = np.mgrid[r0 : r0 + rows, c0 : c0 + cols]
    return ((r * 7 + c) % 200).astype(np.uint8)


def test_quadkey_matches_the_researched_tile():
    # worked by hand for 37.74, -119.59 at zoom 10 (1024 tiles a side):
    # x = floor((-119.59 + 180) / 360 * 1024) = floor(171.83) = 171 = 0010101011
    # y = floor((1 - asinh(tan(37.74 deg)) / pi) / 2 * 1024) = floor(395.97) = 395 = 0110001011
    # digit = x bit + 2 * y bit, top bit first: 0 2 3 0 1 0 3 0 3 3
    x, y = m.tile_xy(37.74, -119.59)
    print(x, y, m.quadkey(x, y))
    assert (x, y) == (171, 395)
    assert m.quadkey(x, y) == "0230103033"


def test_hocking_hills_is_one_tile():
    # worked by hand, same way: x = floor(97.46 / 360 * 1024) = 277 = 0100010101,
    # y = 389 = 0110000101, digits 0 3 2 0 0 1 0 3 0 3
    tiles = m.tiles_for_bounds((-82.5546133, 39.4186682, -82.5253867, 39.4413309))
    print(tiles)
    assert [t.key for t in tiles] == ["0320010303"]
    assert m.tile_url("0320010303").endswith("/chm/0320010303.tif")


def test_a_window_on_a_tile_edge_takes_two_or_four():
    # worked by hand: the edge between columns 276 and 277 is lon 277 / 1024 * 360 - 180 = -82.6171875
    two = m.tiles_for_bounds((-82.62, 39.43, -82.61, 39.431))
    print([t.key for t in two])
    assert [(t.x, t.y) for t in two] == [(276, 389), (277, 389)]
    # worked by hand: lon 0 and lat 0 are the middle corner, columns 511 and 512, rows 511 and 512.
    # 511 = 0111111111, 512 = 1000000000, so the keys are 0 then nine 3s, 1 and nine 2s,
    # 2 and nine 1s, 3 and nine 0s
    four = m.tiles_for_bounds((-0.001, -0.001, 0.001, 0.001))
    print([t.key for t in four])
    assert [t.key for t in four] == ["0333333333", "1222222222", "2111111111", "3000000000"]


def test_no_tile_beyond_mercator():
    with pytest.raises(FetchError, match="outside web mercator"):
        m.tile_xy(86.0, 0.0)


def test_window_read_keeps_uint8(tmp_path):
    # worked by hand: as the elevation test, the 12.5 m fetch square on a 1 m tile at x -50, y 50 is
    # cols and rows 37 to 63, 26 wide. top left cell (37, 37): (37 * 7 + 37) % 200 = 296 % 200 = 96,
    # bottom right (62, 62): (62 * 7 + 62) % 200 = 496 % 200 = 96
    tif = make_u8(tmp_path / "t.tif", ramp8(100, 100), -50, 50)
    req = parse_request(small_request(modules={"canopy": "meta_chm_v2"}))
    out = tmp_path / "out"
    out.mkdir()
    rec = m.build(req, [str(tif)], out)
    with rasterio.open(out / m.OUT_NAME) as ds:
        a = ds.read(1)
        print(ds.profile, a[0, 0], a[-1, -1])
        assert ds.shape == (26, 26)
        assert ds.dtypes[0] == "uint8"
        assert ds.nodata is None
        assert ds.transform == Affine(1, 0, -13, 0, -1, 13)
    assert a[0, 0] == 96 and a[-1, -1] == 96
    assert np.array_equal(a, ramp8(100, 100)[37:63, 37:63])
    print(json.dumps(rec.native)[:200], rec.extra["stats"])
    assert rec.slot == "canopy" and rec.module == "meta_chm_v2"
    assert rec.native["nodata"] is None and rec.native["units"] == m.UNITS
    assert rec.native["bounds"] == [-13.0, -13.0, 13.0, 13.0]
    assert rec.vertical_datum is None
    assert rec.source.license == "CC BY 4.0"
    assert "Vantor" in rec.source.credit and "Meta" in rec.source.credit
    st = rec.extra["stats"]
    assert st["min_m"] == int(a.min()) and st["max_m"] == int(a.max())
    assert st["share_above_tall"] == pytest.approx(float((a > m.CANOPY_TALL_M).mean()))
    assert st["cells_at_255"] == 0


def test_window_across_two_tiles_matches_one(tmp_path):
    whole = make_u8(tmp_path / "whole.tif", ramp8(100, 100), -50, 50)
    left = make_u8(tmp_path / "left.tif", ramp8(100, 50), -50, 50)
    right = make_u8(tmp_path / "right.tif", ramp8(100, 50, 0, 50), 0, 50)
    req = parse_request(small_request(modules={"canopy": "meta_chm_v2"}))
    ents = []
    for i, paths in enumerate([[whole], [whole], [left, right]]):
        out = tmp_path / f"run{i}"
        out.mkdir()
        ents.append(m.build(req, [str(p) for p in paths], out).files[0])
    for e in ents:
        print(e.sha256[:12], e.data_sha256[:12])
    assert ents[0].sha256 == ents[1].sha256
    assert ents[0].data_sha256 == ents[1].data_sha256 == ents[2].data_sha256


def test_loud_failures(tmp_path):
    req = parse_request(small_request(modules={"canopy": "meta_chm_v2"}))
    left = make_u8(tmp_path / "left.tif", ramp8(100, 50), -50, 50)
    shifted = make_u8(tmp_path / "shifted.tif", ramp8(100, 50), 0.5, 50)
    with pytest.raises(FetchError, match="shifted grids") as e:
        m.build(req, [str(left), str(shifted)], tmp_path)
    print(e.value)
    with pytest.raises(FetchError, match="tile read failed") as e:
        m.build(req, [str(tmp_path / "missing.tif")], tmp_path)
    print(e.value)
    # worked by hand: the left tile ends at col 49, the window runs 37..62, so 13 of 26 columns are
    # empty, 13 * 26 = 338 cells
    with pytest.raises(FetchError, match="338 of 676 cells") as e:
        m.build(req, [str(left)], tmp_path)
    print(e.value)
    flt = tmp_path / "flt.tif"
    with rasterio.open(
        flt, "w", driver="GTiff", width=100, height=100, count=1, dtype="float32",
        crs=FRAME.crs, transform=Affine(1, 0, -50, 0, -1, 50),
    ) as ds:
        ds.write(np.ones((100, 100), dtype="float32"), 1)
    with pytest.raises(FetchError, match="expected uint8"):
        m.build(req, [str(flt)], tmp_path)


def test_fetch_through_the_slot_leaves_two_files(tmp_path, sites, monkeypatch):
    tif = make_u8(tmp_path / "t.tif", ramp8(100, 100), -50, 50)
    monkeypatch.setattr(m, "tile_url", lambda key: str(tif))
    req = parse_request(small_request(modules={"canopy": "meta_chm_v2"}))
    rec, target = run_slot(req, "canopy")
    print(sorted(p.name for p in target.iterdir()))
    assert sorted(p.name for p in target.iterdir()) == ["canopy.tif", "fetch.json"]
    saved = json.loads((target / "fetch.json").read_text(encoding="utf-8"))
    assert saved["source"]["license_url"] == m.LICENSE_URL
    assert saved["files"][0]["data_sha256"] == rec.files[0].data_sha256
    # a missing tile leaves no folder behind
    monkeypatch.setattr(m, "tile_url", lambda key: str(tmp_path / "nope.tif"))
    req2 = parse_request(small_request(site_id="gone", modules={"canopy": "meta_chm_v2"}))
    with pytest.raises(FetchError):
        run_slot(req2, "canopy")
    assert not (sites / "gone").exists()
