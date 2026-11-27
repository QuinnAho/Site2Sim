"""python -m site2sim.flightlog <mp4> --out <dir>"""

from __future__ import annotations

import argparse
from pathlib import Path

from site2sim.flightlog import READERS, get_reader, preview, write_track


def main() -> None:
    ap = argparse.ArgumentParser(
        prog="site2sim.flightlog", description="flight video to track table + preview"
    )
    ap.add_argument("video", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--reader", default="gopro_gpmf", choices=sorted(READERS))
    a = ap.parse_args()

    track = get_reader(a.reader)(a.video)
    write_track(track, a.out)
    times = preview.extract_frames(a.video, a.out, track.meta["video"]["duration_s"])
    page = preview.write_preview(track, a.video, a.out, times)
    print(f"{len(track.rows)} rows, {len(times)} frames")
    print(f"open {page}")


if __name__ == "__main__":
    main()
