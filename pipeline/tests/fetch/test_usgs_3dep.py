"""usgs_3dep: the tile list, the grid rules, a window read through the real code path, the failures."""

import json

import pytest
import rasterio
from fetch_helpers import FIXTURES, make_tif, ramp, reply_for, small_request
from rasterio.transform import Affine

from site2sim.cli import main
from site2sim.fetch import FetchError, run_slot
from site2sim.fetch import usgs_3dep as m
from site2sim.fetch.raster import PixelWindow, grid_offset, overlap, pixel_window
from site2sim.request import parse_request


def saved(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_query_url_has_the_window():
    url = m.query_url((-82.5546134, 39.4186682, -82.5253866, 39.4413309))
    print(url)
    assert url.startswith("https://tnmaccess.nationalmap.gov/api/v1/products?")
    assert "datasets=Digital%20Elevation%20Model%20%28DEM%29%201%20meter" in url
    assert "bbox=-82.554613%2C39.418668%2C-82.525387%2C39.441331" in url
    assert "outputFormat=JSON" in url


def test_tile_list_from_the_saved_reply():
    # the saved reply for hocking hills: one tile, the size the service states
    tiles = m.parse_tiles(saved("tnm_1m_hocking_hills.json"))
    print(tiles)
    assert len(tiles) == 1
    t = tiles[0]
    assert t.title == "USGS 1 Meter 17 x36y437 OH_Statewide_Phase2_2020_B20"
    assert t.url.endswith("/USGS_1M_17_x36y437_OH_Statewide_Phase2_2020_B20.tif")
    assert t.bytes == 362_512_380
    assert t.published == "2023-11-02"


def test_no_cover_fails_loudly():
    with pytest.raises(FetchError, match="no 3dep 1 m tile covers this site") as e:
        m.parse_tiles(saved("tnm_1m_no_cover.json"))
    print(e.value)


def test_tile_without_the_datum_fails():
    reply = saved("tnm_1m_hocking_hills.json")
    for it in reply["items"]:
        it["body"] = it["moreInfo"] = "a dem in some datum"
    with pytest.raises(FetchError, match="vertical datum") as e:
        m.parse_tiles(reply)
    print(e.value)


def test_pixel_window_worked_by_hand():
    # worked by hand on the hocking hills tile grid, origin (359994.0000253, 4370005.9999726), 1 m:
    # x 366177.42 - 359994.00 = 6183.42 -> col 6183, x 368735.54 -> 8741.54 -> ceil 8742, width 2559.
    # y 4366906.46: 4370005.99997 - 4366906.46 = 3099.54 -> row 3099, y 4364348.35 -> 5657.65 -> 5658
    tr = Affine(1.0, 0.0, 359994.0000253246, 0.0, -1.0, 4370005.999972648)
    w = pixel_window(tr, (366177.42, 4364348.35, 368735.54, 4366906.46))
    print(w)
    assert w == PixelWindow(6183, 3099, 2559, 2559)
    # a bound right on a pixel edge takes no extra pixel: x 10..20 on a 0-origin grid is 10 pixels
    w2 = pixel_window(Affine(1, 0, 0, 0, -1, 100), (10.0, 50.0, 20.0, 60.0))
    print(w2)
    assert w2 == PixelWindow(10, 40, 10, 10)


def test_grid_rules():
    ref = Affine(1, 0, -50, 0, -1, 50)
    # worked by hand: a tile starting at x 0 is 50 columns right of one starting at -50
    assert grid_offset(ref, Affine(1, 0, 0, 0, -1, 50)) == (50, 0)
    with pytest.raises(FetchError, match="shifted grids"):
        grid_offset(ref, Affine(1, 0, 0.5, 0, -1, 50))
    with pytest.raises(FetchError, match="pixel sizes"):
        grid_offset(ref, Affine(2, 0, 0, 0, -2, 50))
    # worked by hand: window cols 37..62, a 50-wide tile at col 50 covers cols 50..62, 13 of them
    src, dst = overlap(PixelWindow(37, 37, 26, 26), (50, 0), (100, 50))
    print(src, dst)
    assert (src.col_off, src.row_off, src.width, src.height) == (0, 37, 13, 26)
    assert dst == (slice(0, 26), slice(13, 26))
    assert overlap(PixelWindow(0, 0, 5, 5), (10, 0), (5, 5)) is None


def test_window_read_through_the_real_path(tmp_path):
    # worked by hand: the fetch square is 12.5 m each way (fetch_helpers). the tile starts at
    # x -50, y 50 at 1 m, so the window is cols floor(37.5) = 37 to ceil(62.5) = 63, 26 wide,
    # rows the same. the ramp gives 37 * 1000 + 37 = 37037 at the top left, 62062 bottom right
    tif = make_tif(tmp_path / "t.tif", ramp(100, 100), -50, 50)
    req = parse_request(small_request())
    out = tmp_path / "out"
    out.mkdir()
    rec = m.build(req, m.parse_tiles(reply_for([tif])), out)
    with rasterio.open(out / m.OUT_NAME) as ds:
        a = ds.read(1)
        print(ds.profile, a[0, 0], a[-1, -1])
        assert ds.shape == (26, 26)
        assert ds.dtypes[0] == "float32"
        assert ds.nodata == -999999.0
        assert ds.transform == Affine(1, 0, -13, 0, -1, 13)
        assert ds.profile["compress"] == "deflate"
        assert ds.block_shapes[0] == (512, 512)
    assert a[0, 0] == 37037 and a[-1, -1] == 62062
    print(json.dumps(rec.native)[:300], rec.extra["stats"])
    assert rec.native["pixel_size"] == [1.0, 1.0]
    assert rec.native["bounds"] == [-13.0, -13.0, 13.0, 13.0]
    assert (rec.native["width"], rec.native["height"]) == (26, 26)
    assert rec.extra["stats"]["min_m"] == 37037 and rec.extra["stats"]["max_m"] == 62062
    assert rec.extra["stats"]["empty_cells"] == 0
    assert rec.vertical_datum == "NAVD88"
    assert rec.source.license == "public domain"


def test_rerun_gives_the_same_hashes_and_a_mosaic_the_same_data(tmp_path):
    whole = make_tif(tmp_path / "whole.tif", ramp(100, 100), -50, 50)
    left = make_tif(tmp_path / "left.tif", ramp(100, 50), -50, 50)
    right = make_tif(tmp_path / "right.tif", ramp(100, 50, 0, 50), 0, 50)
    req = parse_request(small_request())
    entries = []
    for i, paths in enumerate([[whole], [whole], [left, right]]):
        out = tmp_path / f"run{i}"
        out.mkdir()
        entries.append(m.build(req, m.parse_tiles(reply_for(paths)), out).files[0])
    for e in entries:
        print(e.sha256[:12], e.data_sha256[:12], e.bytes)
    assert entries[0].sha256 == entries[1].sha256
    # the two halves give the same values, so the data hash matches whatever the file bytes do
    assert entries[0].data_sha256 == entries[1].data_sha256 == entries[2].data_sha256


def test_tiles_on_another_grid_or_projection_fail(tmp_path):
    left = make_tif(tmp_path / "left.tif", ramp(100, 50), -50, 50)
    shifted = make_tif(tmp_path / "shifted.tif", ramp(100, 50), 0.5, 50)
    other = make_tif(tmp_path / "other.tif", ramp(100, 50), 0, 50, crs="EPSG:32632")
    req = parse_request(small_request())
    for bad, words in [(shifted, "shifted grids"), (other, "different projections")]:
        with pytest.raises(FetchError, match=words) as e:
            m.build(req, m.parse_tiles(reply_for([left, bad])), tmp_path)
        print(e.value)


def test_holes_fail_and_leave_nothing(tmp_path, sites, monkeypatch):
    # worked by hand: the left tile covers cols up to 49, the window runs 37..62, so 13 of its
    # 26 columns are empty, 13 * 26 = 338 cells
    left = make_tif(tmp_path / "left.tif", ramp(100, 50), -50, 50)
    req = parse_request(small_request())
    monkeypatch.setattr(m, "get_json", lambda url: reply_for([left]))
    with pytest.raises(FetchError, match="338 of 676 cells") as e:
        run_slot(req, "elevation")
    print(e.value)
    assert not sites.exists() or list(sites.rglob("*")) == []
    # one nodata cell inside the window is a hole too
    data = ramp(100, 100)
    data[40, 40] = -999999.0
    one = make_tif(tmp_path / "one.tif", data, -50, 50)
    monkeypatch.setattr(m, "get_json", lambda url: reply_for([one]))
    with pytest.raises(FetchError, match="1 of 676 cells"):
        run_slot(req, "elevation")
    assert not sites.exists() or list(sites.rglob("*")) == []


def test_command_line(tmp_path, sites, monkeypatch, capsys):
    tif = make_tif(tmp_path / "t.tif", ramp(100, 100), -50, 50)
    req_path = tmp_path / "req.json"
    req_path.write_text(json.dumps(small_request()), encoding="utf-8")

    monkeypatch.setattr(m, "get_json", lambda url: reply_for([tif]))
    code = main(["fetch", str(req_path), "--slot", "elevation"])
    out = capsys.readouterr().out
    assert code == 0
    assert out.startswith("ok   elevation: usgs_3dep v1, elevation.tif")
    raw = sites / "test_site" / "raw" / "elevation"
    assert sorted(p.name for p in raw.iterdir()) == ["elevation.tif", "fetch.json"]
    rec = json.loads((raw / "fetch.json").read_text(encoding="utf-8"))
    assert rec["request_sha256"] == m.request_hash(parse_request(small_request()))
    assert rec["source"]["address"][0].startswith(m.API)

    nocover = saved("tnm_1m_no_cover.json")
    monkeypatch.setattr(m, "get_json", lambda url: nocover)
    req_path.write_text(json.dumps(small_request(site_id="no_cover")), encoding="utf-8")
    code = main(["fetch", str(req_path)])
    out2 = capsys.readouterr().out
    print(out, code, out2)
    out = out2
    assert code == 1
    assert out.startswith("FAIL elevation: no 3dep 1 m tile covers this site")
    assert not (sites / "no_cover").exists()
