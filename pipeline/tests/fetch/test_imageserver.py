"""imageserver helper: service descriptions, grid snapping, chunk plan, stitch, the loud failures."""

import threading

import numpy as np
import pytest
from imagery_helpers import FakeService, fake_grid, fixture, service_reply, tiff
from rasterio.transform import Affine

from site2sim.fetch import FetchError
from site2sim.fetch import imageserver as isv
from site2sim.fetch.raster import PixelWindow


def test_service_descriptions_from_saved_replies():
    lf = isv.parse_service(fixture("arcgis_landfire_evt_service.json"))
    bm = isv.parse_service(fixture("arcgis_bigmap_ftg_service.json"))
    naip = isv.parse_service(fixture("arcgis_naip_service.json"))
    print(lf, bm, naip, sep="\n")
    assert (lf.epsg, lf.pixel_size, lf.band_count, lf.pixel_type, lf.nodata) == (
        5070,
        (30.0, 30.0),
        1,
        "S16",
        -9999.0,
    )
    assert lf.extent == (-2362425.0, 221265.0, 2327655.0, 3267405.0)
    assert lf.origin == (-2362425.0, 3267405.0)  # left edge, top edge
    # arcgis calls web mercator 102100, latest id 3857
    assert (bm.epsg, bm.pixel_size, bm.pixel_type, bm.max_width) == (3857, (30.0, 30.0), "U16", 100000)
    # the service says 0.29999999999944177, rounded to 6 decimals it is 0.3
    assert (naip.epsg, naip.pixel_size, naip.band_count, naip.max_width) == (3857, (0.3, 0.3), 4, 4000)


def test_item_info_and_shared_lattice():
    a = isv.parse_item_info(fixture("arcgis_naip_item_146336_info.json"), "se")
    b = isv.parse_item_info(fixture("arcgis_naip_item_146334_info.json"), "ne")
    print(a, b, sep="\n")
    assert (a.epsg, a.origin, a.pixel_size, a.band_count) == (26917, (365324.1, 4366583.1), (0.3, 0.3), 4)
    # worked by hand: x 365444.1 - 365324.1 = 120 m = 400 pixels,
    # y 4373520.0 - 4366583.1 = 6936.9 m = 23123 pixels
    assert isv.same_lattice(isv.grid_of(a), isv.grid_of(b))
    shifted = Affine(0.3, 0, 365324.1 + 0.15, 0, -0.3, 4366583.1)
    assert not isv.same_lattice(isv.grid_of(a), shifted)
    assert not isv.same_lattice(isv.grid_of(a), Affine(0.6, 0, 365324.1, 0, -0.6, 4366583.1))


def test_epsg_and_description_failures():
    assert isv.epsg_of({"wkid": 102100}) == 3857
    assert isv.epsg_of({"wkid": 4326}) == 4326
    with pytest.raises(FetchError, match="well known id"):
        isv.epsg_of({"wkt": "PROJCS[...]"})
    with pytest.raises(FetchError, match="error"):
        isv.parse_service({"error": {"code": 400, "message": "nope"}})
    with pytest.raises(FetchError, match="missing"):
        isv.parse_service({"name": "x"})


def test_window_bounds_and_inside_worked_by_hand():
    # grid origin (100, 200), 2 m pixels. window col 3, row 4, 5 wide, 6 high:
    # x 100 + 3*2 = 106 to 106 + 5*2 = 116, y 200 - 4*2 = 192 down to 192 - 6*2 = 180
    grid = Affine(2, 0, 100, 0, -2, 200)
    win = PixelWindow(3, 4, 5, 6)
    assert isv.window_bounds(grid, win) == (106, 180, 116, 192)
    isv.check_inside(grid, win, [(100, 100, 300, 200)])  # inside, touching the top edge is fine
    for ext in [(107, 100, 300, 200), (100, 181, 300, 200), (100, 100, 115, 200), (100, 100, 300, 191)]:
        with pytest.raises(FetchError, match="not inside the service's extent"):
            isv.check_inside(grid, win, [ext])
    # two extents side by side cover it together
    isv.check_inside(grid, win, [(100, 100, 111, 200), (111, 100, 300, 200)])


def test_chunk_plan_worked_by_hand():
    # 10 wide at most 4: ceil(10/4) = 3 pieces, 10 = 3*3 + 1 so the first piece takes the spare pixel: 4, 3, 3
    # 5 high at most 5: one piece
    chunks = isv.plan_chunks(PixelWindow(100, 50, 10, 5), 4, 5)
    print(chunks)
    assert chunks == [PixelWindow(100, 50, 4, 5), PixelWindow(104, 50, 3, 5), PixelWindow(107, 50, 3, 5)]
    # 7 x 7 in pieces of at most 3: ceil(7/3) = 3 pieces of 3, 2, 2 each way, nine in all, row by row
    chunks = isv.plan_chunks(PixelWindow(0, 0, 7, 7), 3, 3)
    assert len(chunks) == 9
    assert chunks[0] == PixelWindow(0, 0, 3, 3) and chunks[1] == PixelWindow(3, 0, 2, 3)
    assert chunks[3] == PixelWindow(0, 3, 3, 2) and chunks[8] == PixelWindow(5, 5, 2, 2)
    # the pieces cover every cell once
    seen = np.zeros((7, 7), int)
    for c in chunks:
        seen[c.row : c.row + c.height, c.col : c.col + c.width] += 1
    assert (seen == 1).all()


def test_chunk_limit_is_the_smaller_of_service_and_cap():
    info = isv.parse_service(fixture("arcgis_naip_service.json"))  # service says 4000, cap is 2500
    assert isv.chunk_limit(info) == (2500, 2500)
    assert isv.chunk_limit(isv.parse_item_info(fixture("arcgis_naip_item_146336_info.json"), "i")) == (
        2500,
        2500,
    )


def test_export_url_has_the_native_grid_and_nearest():
    url = isv.export_url("https://x/ImageServer", (1.0, 2.0, 3.5, 4.0), (5, 4), 5070, "S16", {"bandIds": "0"})
    print(url)
    assert url.startswith("https://x/ImageServer/exportImage?")
    for part in [
        "bbox=1.000000%2C2.000000%2C3.500000%2C4.000000",
        "bboxSR=5070",
        "imageSR=5070",
        "size=5%2C4",
        "format=tiff",
        "pixelType=S16",
        "interpolation=RSP_NearestNeighbor",
        "bandIds=0",
    ]:
        assert part in url


def test_stitch_puts_every_chunk_where_the_plan_says(monkeypatch):
    grid, w, h = fake_grid()
    r, c = np.mgrid[0:h, 0:w]
    src = np.stack([(r * w + c + b) % 60000 for b in range(2)]).astype("uint16")
    fake = FakeService(src, grid, {}, "https://x", [])
    monkeypatch.setattr(isv, "get_bytes", fake.get_bytes)
    info = isv.parse_service(service_reply("arcgis_bigmap_ftg_service.json", grid, w, h))
    win = PixelWindow(5, 7, 41, 37)
    out, chunks = isv.export_window("https://x", info, grid, win, bands=2, pixel_type="U16", max_px=(16, 20))
    print(len(chunks), "chunks", out.shape)
    # worked by hand: 41 wide at most 16 is 3 pieces, 37 high at most 20 is 2 pieces, so 6 requests
    assert len(chunks) == 6 and len(fake.calls) == 6
    assert out.dtype == np.uint16
    assert (out == src[:, 7:44, 5:46]).all()


def test_stitch_holds_when_the_first_chunk_arrives_last(monkeypatch):
    grid, w, h = fake_grid()
    r, c = np.mgrid[0:h, 0:w]
    src = (r * w + c)[None].astype("uint16")
    fake = FakeService(src, grid, {}, "https://x", [])
    info = isv.parse_service(service_reply("arcgis_bigmap_ftg_service.json", grid, w, h))
    win = PixelWindow(5, 7, 40, 20)  # at most 20 wide is 2 pieces
    first = isv.export_url("https://x", isv.window_bounds(grid, PixelWindow(5, 7, 20, 20)), (20, 20),
                           info.epsg, "U16")
    done, second_done = [], threading.Event()

    def get_bytes(url, **_kw):
        if url == first:
            # one worker at a time would never set this, so the wait running out is a fail
            assert second_done.wait(10), "the second piece was not asked for while the first was open"
        body = fake.get_bytes(url)
        done.append(url)
        if url != first:
            second_done.set()
        return body

    monkeypatch.setattr(isv, "get_bytes", get_bytes)
    out, chunks = isv.export_window("https://x", info, grid, win, bands=1, pixel_type="U16", max_px=(20, 20))
    print(len(chunks), "chunks, the first finished as number", done.index(first) + 1)
    assert len(chunks) == 2 and done.index(first) == 1
    assert (out == src[:, 7:27, 5:45]).all()


def test_one_chunk_that_fails_for_good_fails_the_window_and_drops_the_rest(monkeypatch):
    grid, w, h = fake_grid()
    info = isv.parse_service(service_reply("arcgis_bigmap_ftg_service.json", grid, w, h))
    asked = []

    def get_bytes(url, **_kw):
        asked.append(url)
        raise FetchError("failed after 3 tries: HTTP Error 504")

    monkeypatch.setattr(isv, "get_bytes", get_bytes)
    with pytest.raises(FetchError, match="504"):
        isv.export_window("https://x", info, grid, PixelWindow(0, 0, 40, 40), bands=1, pixel_type="U16",
                          max_px=(1, 1))
    print(len(asked), "of 1600 pieces asked for")
    assert len(asked) < 1600


def test_error_reply_and_bad_images_fail_loudly():
    grid, _, _ = fake_grid()
    with pytest.raises(FetchError, match="export error reply"):
        isv.read_export(
            b'{"error":{"code":400,"message":"Invalid or missing input parameters."}}', 1, "int16", (2, 2)
        )
    with pytest.raises(FetchError, match="reply is empty"):
        isv.read_export(b"", 1, "int16", (2, 2))
    with pytest.raises(FetchError, match="not a readable image"):
        isv.read_export(b"not a tiff at all", 1, "int16", (2, 2))
    good = tiff(np.ones((1, 2, 2), "int16"), grid)
    assert isv.read_export(good, 1, "int16", (2, 2)).shape == (1, 2, 2)
    with pytest.raises(FetchError, match="changed the request"):
        isv.read_export(good, 1, "int16", (3, 3))  # a different size than asked
    with pytest.raises(FetchError, match="changed the request"):
        isv.read_export(good, 1, "uint16", (2, 2))  # a different number type
    with pytest.raises(FetchError, match="changed the request"):
        isv.read_export(good, 4, "int16", (2, 2))  # a different band count


def test_class_counts_and_classes_file(tmp_path):
    a = np.array([[[7, 7, 9], [9, 9, 9]]], dtype="int16")
    assert isv.class_counts(a) == {7: 2, 9: 4}  # counted by hand
    p = tmp_path / "classes.json"
    isv.write_classes(p, "src", {9: "nine", 7: None})
    assert p.read_text() == '{\n  "source": "src",\n  "classes": {\n    "7": null,\n    "9": "nine"\n  }\n}\n'


def test_item_info_failure_names_the_item():
    with pytest.raises(FetchError, match="item bad info is missing"):
        isv.parse_item_info({"origin": {}}, "bad")
