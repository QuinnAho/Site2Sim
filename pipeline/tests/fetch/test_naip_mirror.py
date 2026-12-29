"""naip_mirror: the tile list and the pick of a year, a window over two tiles, the key, the failures."""

import json
import math

import numpy as np
import pytest
import rasterio
from fetch_helpers import small_request
from imagery_helpers import fixture
from rasterio.transform import Affine
from rasterio.windows import Window

from site2sim.fetch import FetchError, run_slot
from site2sim.fetch import naip_mirror as m
from site2sim.fetch.raster import native_bounds
from site2sim.request import parse_request

REPLY = "stac_naip_hocking_hills.json"
UTM = 32632


def request():
    return parse_request(small_request(modules={"imagery": "naip_mirror"}))


def window():
    """(left, top, columns, rows) of the whole-metre window the module must read, in utm."""
    req = request()
    x0, y0, x1, y1 = native_bounds(req.frame, req.fetch_half_m, UTM, centre=req.centre_m)
    left, top = math.floor(x0), math.ceil(y1)
    return left, top, math.ceil(x1) - left, top - math.floor(y0)


def tile(path, col, rows, cols, base, bands=4):
    """a 1 m tile whose left edge sits col columns into the window and whose top is 5 m above it.
    every pixel of band b is base + b."""
    left, top, _, _ = window()
    a = np.stack([np.full((rows, cols), base + b, "uint8") for b in range(bands)])
    with rasterio.open(path, "w", driver="GTiff", width=cols, height=rows, count=bands, dtype="uint8",
                       crs=UTM, transform=Affine(1, 0, left + col, 0, -1, top + 5)) as ds:
        ds.write(a)
    return m.Tile(path.stem, str(path), 2023, "2023-05-25", 1.0)


def test_the_pick_from_the_saved_reply():
    tiles = m.parse_tiles(fixture(REPLY))
    pick = m.pick_flight(tiles)
    print(len(tiles), "tiles,", [(t.name, t.acquired, t.pixel_m) for t in pick])
    # eight years of two tiles. 2025 is newer at 0.6 m, 2023 is finer at 0.3 m, and the finer one wins
    assert len(tiles) == 16
    assert [t.name for t in pick] == [
        "oh_m_3908236_ne_17_030_20230525_20231018", "oh_m_3908236_se_17_030_20230525_20231018"]
    assert {(t.year, t.acquired, t.pixel_m) for t in pick} == {(2023, "2023-05-25", 0.3)}


def test_the_newest_wins_at_one_pixel_size():
    old, new = (m.Tile(str(y), "u", y, f"{y}-06-01", 0.6) for y in (2019, 2021))
    assert m.pick_flight([old, new]) == [new]


def test_replies_that_cannot_be_used_fail():
    good = fixture(REPLY)
    for reply, words in [
        ({"error": "x"}, "no features"),
        ({**good, "features": []}, "no naip imagery"),
        ({**good, "links": [{"rel": "next"}]}, "more than one page"),
        ({**good, "features": [{"id": "a", "assets": {}, "properties": {}}]}, "missing"),
    ]:
        with pytest.raises(FetchError, match=words) as e:
            m.parse_tiles(reply)
        print(e.value)


def test_a_window_over_two_tiles(tmp_path):
    # the west tile starts 5 columns before the window and is 20 wide, so it holds window columns 0 to 14.
    # the east one starts at column 13, so 13 and 14 are in both and the west one, first, keeps them
    left, top, w, h = window()
    west = tile(tmp_path / "a.tif", -5, h + 10, 20, base=10)
    east = tile(tmp_path / "b.tif", 13, h + 10, w, base=50)
    out = tmp_path / "out"
    out.mkdir()
    rec = m.build(request(), [west, east], out)
    with rasterio.open(out / m.OUT_NAME) as ds:
        a = ds.read()
        print(a.shape, a[:, 0, 0], a[0, 0], ds.transform)
        assert (ds.transform.c, ds.transform.f, ds.crs.to_epsg()) == (left, top, UTM)
    assert a.shape == (4, h, w)
    assert (a[0, :, :15] == 10).all() and (a[0, :, 15:] == 50).all()
    assert (a[3, :, :15] == 13).all() and (a[3, :, 15:] == 53).all()
    assert rec.native["pixel_size"] == [1.0, 1.0] and rec.extra["year"] == 2023


def test_a_blank_border_is_filled_by_the_next_tile_and_a_hole_fails(tmp_path):
    _, _, w, h = window()
    blank = tile(tmp_path / "a.tif", 0, h + 10, w, base=10)
    with rasterio.open(blank.url, "r+") as ds:
        a = ds.read()
        a[:, :, 13:] = 0  # blank from window column 13 on
        a[0, 5, 4] = 0  # one band at 0 is a dark pixel, not a blank one
        ds.write(a)
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(FetchError, match=f"{(w - 13) * h} of {w * h} blank cells") as e:
        m.build(request(), [blank], out)
    print(e.value)
    assert not list(out.iterdir())
    m.build(request(), [blank, tile(tmp_path / "b.tif", 0, h + 10, w, base=50)], out)
    with rasterio.open(out / m.OUT_NAME) as ds:
        row = ds.read(1)[0]
    # the tile's row 5 is the window's row 0, so the dark pixel is at column 4 and keeps its 0
    assert (row == [10] * 4 + [0] + [10] * 8 + [50] * (w - 13)).all()


def test_strips_follow_the_block_rows():
    # rows 5 to 39 on blocks of 16: up to the edge at 16, one whole block, then the 8 rows left
    s = m.strips(Window(3, 5, 7, 35), 16)
    print(s)
    assert [(w.row_off, w.height) for w in s] == [(5, 11), (16, 16), (32, 8)]
    assert {(w.col_off, w.width) for w in s} == {(3, 7)}
    # a window that starts and ends on edges has no empty strip, and a small one stays whole
    assert [(w.row_off, w.height) for w in m.strips(Window(0, 16, 1, 32), 16)] == [(16, 16), (32, 16)]
    assert [(w.row_off, w.height) for w in m.strips(Window(0, 2, 1, 3), 16)] == [(2, 3)]


def test_strips_read_the_same_pixels_as_one_read(tmp_path):
    a = np.random.default_rng(1).integers(1, 255, (4, 90, 70), dtype="uint8")
    p = tmp_path / "t.tif"
    with rasterio.open(p, "w", driver="GTiff", width=70, height=90, count=4, dtype="uint8", crs=UTM,
                       transform=Affine(1, 0, 0, 0, -1, 90), tiled=True, blockxsize=16, blockysize=16) as ds:
        ds.write(a)
    src = Window(3, 5, 60, 80)
    assert len(m.strips(src, 16)) == 6
    assert (m.read_strips(str(p), src, 16) == a[:, 5:85, 3:63]).all()


def test_a_tile_with_three_bands_fails(tmp_path):
    with pytest.raises(FetchError, match="3 bands of uint8, expected 4"):
        m.build(request(), [tile(tmp_path / "a.tif", 0, 40, 40, base=10, bands=3)], tmp_path)


def test_the_key_opens_the_tile_and_is_never_written(tmp_path, monkeypatch):
    t = tile(tmp_path / "a.tif", -5, 50, 50, base=10)
    reply = fixture(REPLY)
    reply["features"] = reply["features"][:1]
    reply["features"][0]["assets"]["image"]["href"] = t.url
    monkeypatch.setattr(m, "get_json", lambda u: {"token": "sig=SECRET"} if u == m.TOKEN_URL else reply)
    opened, real = [], rasterio.open

    def open_(path, *a, **k):
        opened.append(str(path))
        return real(str(path).split("?")[0], *a, **k)

    monkeypatch.setattr(m.rasterio, "open", open_)
    _, target = run_slot(request(), "imagery", tmp_path / "sites")
    text = (target / "fetch.json").read_text(encoding="utf-8")
    print(opened[0][-30:], json.loads(text)["source"]["address"][0])
    assert opened[0].endswith("?sig=SECRET")
    assert "SECRET" not in text

    def broken(path, *a, **k):
        raise rasterio.errors.RasterioIOError(f"{path}: 403")

    monkeypatch.setattr(m.rasterio, "open", broken)
    with pytest.raises(FetchError, match="tile read failed") as e:
        run_slot(request(), "imagery", tmp_path / "sites")
    assert "SECRET" not in str(e.value)
