"""reader for the gopro karma drone clip: mp4 with a gpmd track, karma position and attitude streams."""

from __future__ import annotations

import math
from pathlib import Path

from site2sim.flightlog import Track, gpmf, mp4

DEVICE = "GoPro Karma"
SOURCE_URL = "https://github.com/gopro/gpmf-parser"


def _stream(streams: list[gpmf.Stream], name: str) -> gpmf.Stream | None:
    return next((s for s in streams if s.device.startswith(DEVICE) and s.name == name), None)


def read(path: Path) -> Track:
    path = Path(path)
    payloads = mp4.gpmd_samples(path)
    video = mp4.video_info(path)
    rows: list[tuple] = []
    n_pos = n_att = 0
    for p in payloads:
        streams = gpmf.parse_streams(mp4.read_sample(path, p))
        pos, att = _stream(streams, "Position"), _stream(streams, "Attitude")
        if pos is None or not pos.samples:
            continue
        n_pos += len(pos.samples)
        n_att += len(att.samples) if att else 0
        for i, s in enumerate(pos.samples):
            # samples are spread evenly over the payload, the flight controller clock is not video time
            t = p.t_s + i * p.dur_s / len(pos.samples)
            _ts, lat, lon, alt, rel, vx, vy, vz, _hdg = s
            roll = pitch = yaw = None
            if att and att.samples:
                a = att.samples[min(i * len(att.samples) // len(pos.samples), len(att.samples) - 1)]
                roll, pitch, yaw = (math.degrees(v) for v in a[1:4])
            rows.append((t, lat, lon, alt, rel, roll, pitch, yaw, vx, vy, vz))
    rows.sort(key=lambda r: r[0])
    span = payloads[-1].t_s + payloads[-1].dur_s
    meta = {
        "source": "gopro gpmf-parser sample karma.mp4",
        "source_url": SOURCE_URL,
        "device": "GoPro Hero 5 Black v2.00 with attached Karma v1.0 (stream device 'GoPro Karma v1.0')",
        "license": "Apache-2.0 or MIT (dual)",
        "alt_kind": "amsl",
        "alt_kind_how": (
            "karma Position follows mavlink GLOBAL_POSITION_INT, whose alt is above mean sea level. "
            "alt minus rel_alt is about 13.7 m, a plausible ground height on this coast, "
            "an ellipsoid height here would be near -20 m."
        ),
        "sample_rates_hz": {
            "Position": round(n_pos / span, 2),
            "Attitude": round(n_att / span, 2),
        },
        "video": {
            "width": video.width,
            "height": video.height,
            "fps": round(video.fps, 3),
            "duration_s": round(video.duration_s, 3),
            "frame_count": video.frame_count,
        },
        "notes": [
            "t_s zero is the first video frame, assumed to match the start of the first gpmf payload.",
            "samples are spread evenly inside each 1 s payload, no finer sync was attempted.",
            "attitude is paired with position by index within the payload, radians converted to degrees.",
            "vn, ve, vd are the Position stream velocities (north, east, down) in m/s.",
            "the gpmf track runs about 1 s past the video, the last payload is partial.",
        ],
    }
    return Track(rows, meta)
