import math

import pytest

from site2sim.flightlog import COLUMNS, get_reader, gopro_gpmf, write_track


@pytest.fixture(scope="module")
def track(karma_mp4):
    return gopro_gpmf.read(karma_mp4)


def test_registry_has_reader():
    assert get_reader("gopro_gpmf") is gopro_gpmf.read


def test_times_rise_from_zero(track):
    ts = [r[0] for r in track.rows]
    assert ts[0] == 0.0
    assert all(b > a for a, b in zip(ts, ts[1:], strict=False))


def test_points_within_1km_of_first(track):
    lat0, lon0 = track.rows[0][1], track.rows[0][2]
    assert lat0 == pytest.approx(33.1253688, abs=1e-7)
    assert lon0 == pytest.approx(-117.3310668, abs=1e-7)
    for r in track.rows:
        dn = (r[1] - lat0) * 111_320
        de = (r[2] - lon0) * 111_320 * math.cos(math.radians(lat0))
        assert math.hypot(dn, de) < 1000


def test_row_count_matches_rate(track):
    dur = track.meta["video"]["duration_s"]
    expected = track.meta["sample_rates_hz"]["Position"] * dur
    assert abs(len(track.rows) - expected) <= 0.2 * expected
    assert 3.0 <= track.meta["sample_rates_hz"]["Position"] <= 5.0


def test_attitude_in_degrees(track):
    for r in track.rows:
        assert all(r[i] is not None and -180 <= r[i] <= 180 for i in (5, 6, 7))


def test_write_track(track, tmp_path):
    write_track(track, tmp_path)
    lines = (tmp_path / "track.csv").read_text().splitlines()
    assert lines[0] == ",".join(COLUMNS)
    assert len(lines) == len(track.rows) + 1
    assert (tmp_path / "track.json").is_file()
