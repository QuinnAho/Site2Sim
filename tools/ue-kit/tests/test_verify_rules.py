"""the pure parts: the smoke's judge, the png stats and the VerifyKit helpers."""
import copy
import struct
import zlib

import pytest
from kitsmoke import judge
from verify_kit import pixels, rules

SCN = {"landscape_resolution": 127, "height_tol_cm": 5.0,
       "points": [{"name": "nw", "z_cm": 12000.0}, {"name": "c", "z_cm": 11006.0}],
       "poses": [{"name": "south", "width": 640, "height": 360}]}
SUMMARY = {"level": "/Game/L.L", "landscapes": [{"resolution": [127, 127]}]}


def traces(*zs):
    return {"points": [{"hit": z is not None, "location": {"z": z}} for z in zs]}


FRAME = [{"width": 640, "height": 360, "spread": 40.0}]


def test_judge_passes_within_the_limit():
    fails, facts = judge(SCN, "/Game/L", SUMMARY, traces(11998.0, 11010.0), FRAME, 2.0)
    print(fails, facts)
    assert fails == []
    assert facts == ["resolution 127", "2/2 heights within 5 cm (worst 4.0 cm)",
                     "frame south 640x360 spread 40.0"]


@pytest.mark.parametrize("change, reason", [
    (lambda a: a.update(traces=traces(11006.0, 11006.0)),
     "heights 1/2 within 5 cm, worst nw off by 994.0 cm"),
    (lambda a: a.update(traces=traces(None, 11006.0)), "no ground hit at nw"),
    (lambda a: a.update(traces=traces(12000.0)), "trace_points answered 1 of 2 points"),
    (lambda a: a.update(summary={"level": "/Game/L.L", "landscapes": [{"resolution": [64, 64]}]}),
     "landscape resolution 64x64, want 127"),
    (lambda a: a.update(summary={"level": "/Game/L.L", "landscapes": []}), "no landscape in the level"),
    (lambda a: a.update(summary={**SUMMARY, "level": "/Temp/Untitled.Untitled"}),
     "loaded level is /Temp/Untitled, want /Game/L"),
    (lambda a: a.update(frames=[{"width": 640, "height": 360, "spread": 0.0}]), "frame south looks blank"),
    (lambda a: a.update(frames=[{"width": 320, "height": 180, "spread": 40.0}]),
     "frame south is 320x180, want 640x360"),
    (lambda a: a.update(frames=[]), "0 of 1 frames captured"),
])
def test_judge_fails_with_a_reason(change, reason):
    a = {"summary": copy.deepcopy(SUMMARY), "traces": traces(12000.0, 11006.0), "frames": list(FRAME)}
    change(a)
    fails, _ = judge(SCN, "/Game/L", a["summary"], a["traces"], a["frames"], 2.0)
    print(fails)
    assert any(reason in f for f in fails)


# png: rows written with each filter type must decode to the same pixels

def _filter(kind, line, prev, bpp):
    out = bytearray(len(line))
    for i, v in enumerate(line):
        a = line[i - bpp] if i >= bpp else 0
        b, c = prev[i], (prev[i - bpp] if i >= bpp else 0)
        pred = {0: 0, 1: a, 2: b, 3: (a + b) >> 1, 4: pixels._paeth(a, b, c)}[kind]
        out[i] = (v - pred) & 255
    return out


def make_png(rows, width, ctype, kinds):
    bpp = pixels.BYTES_PER_PIXEL[ctype]
    raw, prev = bytearray(), bytearray(width * bpp)
    for y, line in enumerate(rows):
        k = kinds[y % len(kinds)]
        raw += bytes([k]) + _filter(k, line, prev, bpp)
        prev = line

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    ihdr = struct.pack(">IIBBBBB", width, len(rows), 8, ctype, 0, 0, 0)
    idat = chunk(b"IDAT", zlib.compress(bytes(raw)))
    return pixels.SIGNATURE + chunk(b"IHDR", ihdr) + idat + chunk(b"IEND", b"")


def test_png_all_filters_decode():
    w, h = 7, 5
    rows = [bytearray((x * 37 + y * 11 + c * 5) % 256 for x in range(w) for c in range(4)) for y in range(h)]
    png = make_png(rows, w, 6, [0, 1, 2, 3, 4])
    got = pixels.decode(png)[3]
    assert got == rows


def test_png_stats_by_hand():
    # 2x1 rgb: (0,0,0) and (255,255,255). mean 127.5, spread 127.5, one pixel pure white and one
    # pure black; alpha would be left out
    png = make_png([bytearray([0, 0, 0, 255, 255, 255])], 2, 2, [1])
    s = pixels.stats(png)
    print(s)
    assert s == {"width": 2, "height": 1, "mean": 127.5, "spread": 127.5, "white": 0.5, "black": 0.5}


def test_png_blank_frame_has_no_spread():
    png = make_png([bytearray([9, 9, 9, 255] * 4) for _ in range(3)], 4, 6, [4, 2])
    s = pixels.stats(png)
    assert s["mean"] == 9.0 and s["spread"] == 0.0


def test_png_refuses_what_it_cannot_read():
    with pytest.raises(ValueError, match="not a png"):
        pixels.decode(b"GIF89a")


def test_rules():
    assert rules.count_by_class(["B", "A", "B"]) == {"B": 2, "A": 1}
    assert rules.merge_bounds([((0, 0, 0), (1, 1, 1)), ((-2, 3, 0), (0, 4, 5))]) == \
        {"min": {"x": -2, "y": 0, "z": 0}, "max": {"x": 1, "y": 4, "z": 5}}
    assert rules.merge_bounds([]) is None
    assert rules.desc_list((True, ["d1", "d2"])) == ["d1", "d2"] and rules.desc_list(["d"]) == ["d"]
    assert rules.desc_list(None) == []
    worlds = [{"world": {"refPath": "/Temp/PIE"}, "worldType": "PIE"},
              {"world": {"refPath": "/Game/L.L"}, "worldType": "Editor"}]
    assert rules.editor_world(worlds) == {"refPath": "/Game/L.L"}
    with pytest.raises(ValueError):
        rules.editor_world([{"worldType": "PIE"}])
    nested = {"returnValue": {"image": {"MimeType": "image/png", "Data": "QUJD"}, "width": 2}}
    assert rules.find_image(nested) == ("image/png", "QUJD")
    assert rules.find_image({"returnValue": {"width": 2}}) is None
    assert rules.safe_name("south pose/1") == "south_pose_1"
    with pytest.raises(ValueError, match="must match"):
        rules.check_points([1.0], [], 10)
    with pytest.raises(ValueError, match="over the limit"):
        rules.check_points([1.0] * 11, [1.0] * 11, 10)
