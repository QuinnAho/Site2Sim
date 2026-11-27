"""flight log slot: any reader turns one kind of log into the same track table.

a reader is a module with `read(path) -> Track`. add one line to READERS to register it,
drop the line (and the file) to remove it.
"""

from __future__ import annotations

import csv
import importlib
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

COLUMNS = (
    "t_s", "lat_deg", "lon_deg", "alt_m", "rel_alt_m",
    "roll_deg", "pitch_deg", "yaw_deg", "vn_ms", "ve_ms", "vd_ms",
)

# name -> module that has read(path) -> Track (imported on demand)
READERS = {"gopro_gpmf": "site2sim.flightlog.gopro_gpmf"}


@dataclass
class Track:
    rows: list[tuple]  # one tuple per position sample, COLUMNS order, None where unknown
    meta: dict = field(default_factory=dict)


def get_reader(name: str) -> Callable[[Path], Track]:
    return importlib.import_module(READERS[name]).read


def write_track(track: Track, out_dir: Path) -> None:
    """write track.csv and track.json into out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "track.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        for row in track.rows:
            w.writerow(["" if v is None else repr(round(v, 7)) for v in row])
    (out_dir / "track.json").write_text(json.dumps(track.meta, indent=2) + "\n", encoding="utf-8")
