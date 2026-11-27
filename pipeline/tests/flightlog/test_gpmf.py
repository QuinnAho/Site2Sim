import struct
from pathlib import Path

import pytest

from site2sim.flightlog import gpmf

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "flightlog" / "gopro_karma.raw"


@pytest.fixture(scope="module")
def streams():
    return gpmf.parse_streams(FIXTURE.read_bytes())


def klv(key: bytes, t: bytes, size: int, repeat: int, data: bytes) -> bytes:
    pad = (-len(data)) % 4
    return key + t + struct.pack(">BH", size, repeat) + data + b"\0" * pad


def test_klv_header_and_padding():
    # 3 bytes of 'b' data pad to 4, then a nested DEVC holding a name
    name = klv(b"DVNM", b"c", 1, 3, b"abc")
    buf = klv(b"DEMO", b"b", 1, 3, bytes([1, 2, 255])) + klv(b"DEVC", b"\0", 1, len(name), name)
    items = gpmf.parse_klv(buf)
    assert [i.key for i in items] == ["DEMO", "DEVC"]
    assert gpmf.decode(items[0]) == [(1,), (2,), (-1,)]  # b is signed
    assert items[1].children[0].key == "DVNM"


def test_scale_and_complex_type():
    # one sample: uint32 time 1500 (scal 1000), int32 lat 331253688 (scal 1e7)
    data = struct.pack(">Ii", 1500, 331253688)
    strm = (
        klv(b"STNM", b"c", 1, 4, b"Test")
        + klv(b"SCAL", b"l", 4, 2, struct.pack(">ii", 1000, 10_000_000))
        + klv(b"TYPE", b"c", 1, 2, b"Ll")
        + klv(b"TEST", b"?", 8, 1, data)
    )
    dev = klv(b"DVNM", b"c", 1, 3, b"Dev") + klv(b"STRM", b"\0", 1, len(strm), strm)
    out = gpmf.parse_streams(klv(b"DEVC", b"\0", 1, len(dev), dev))
    assert out[0].device == "Dev" and out[0].name == "Test"
    assert out[0].samples == [(1.5, 33.1253688)]


def test_karma_stream_names(streams, capsys):
    names = [s.name for s in streams if s.device == "GoPro Karma v1.0" and s.name]
    print(names)
    for want in ("Battery Status", "GPS RAW", "Attitude", "Position", "VFR HUD", "System Time",
                 "Controller", "Attitude Target", "Scaled IMU"):
        assert want in names
    cam = {s.name.split(" ")[0] for s in streams if s.device == "Camera"}
    assert {"Accelerometer", "Gyroscope", "Sensor", "Exposure"} <= cam


def test_first_position_by_hand(streams):
    # raw ints 331253688 / 1e7 = 33.1253688 and -1173310668 / 1e7 = -117.3310668
    pos = next(s for s in streams if s.name == "Position")
    assert len(pos.samples) == 4
    _t, lat, lon, alt, rel, *_ = pos.samples[0]
    print(lat, lon, alt, rel)
    assert lat == pytest.approx(33.1253688, abs=1e-9)
    assert lon == pytest.approx(-117.3310668, abs=1e-9)
    assert alt == pytest.approx(15.711, abs=1e-3)
    assert rel == pytest.approx(2.003, abs=1e-3)
