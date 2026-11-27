from pathlib import Path

import pytest

from site2sim.flightlog import mp4

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "flightlog" / "gopro_karma.raw"


def test_gpmd_samples(karma_mp4):
    s = mp4.gpmd_samples(karma_mp4)
    assert len(s) == 13
    assert s[0].t_s == 0.0
    assert all(b.t_s > a.t_s for a, b in zip(s, s[1:], strict=False))
    total = s[-1].t_s + s[-1].dur_s
    assert 12.0 <= total <= 13.1


def test_first_payload_matches_fixture(karma_mp4):
    s = mp4.gpmd_samples(karma_mp4)
    assert mp4.read_sample(karma_mp4, s[0]) == FIXTURE.read_bytes()


def test_video_info(karma_mp4):
    v = mp4.video_info(karma_mp4)
    assert (v.width, v.height) == (854, 480)
    assert v.fps == pytest.approx(29.97, abs=0.01)
    assert v.duration_s == pytest.approx(12.08, abs=0.1)
    assert v.frame_count == 362
