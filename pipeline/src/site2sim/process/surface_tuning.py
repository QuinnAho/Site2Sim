"""the ground material table: which installed surface each paint layer shows, and where it came from.

picked from frames in lane x2c, the owner's yes in D-031 and D-033. a layer with None has no pick yet
and keeps its flat colour. a change here is a data change, never a code change.

scan_id: the id the surface's folder ends in. scan_size_m: the side of the scanned square, from the
listing, so the surface tiles at its real size. projection: "top" samples straight down, "world_axes"
samples along all three world axes so a steep wall does not stretch.
"""

from __future__ import annotations

SOURCE = "Fab, Quixel Megascans"
LICENSE = "Fab Professional license, free listing"
# the date the listings were read and installed
DATE = "2026-11-27"
PROJECTIONS = ("top", "world_axes")


def _fab(listing: str) -> str:
    return f"https://www.fab.com/listings/{listing}"


SURFACE_ASSETS: dict[str, dict | None] = {
    "forest_floor": {"scan_id": "ulzoadon", "title": "Fallen Oak Leaves", "scan_size_m": 4.0,
                     "projection": "top", "listing": _fab("ef487f44-ccdf-4fa0-a2a2-b0a02e0ac9bc"),
                     "published": "2026-11-07"},
    "grass": {"scan_id": "oilpq0", "title": "Uncut Grass", "scan_size_m": 1.0, "projection": "top",
              "listing": _fab("22dd0fcd-ee19-4da3-a546-8aca1b227484"), "published": "2026-11-06"},
    "bare_soil": {"scan_id": "sgekddoa", "title": "Soil Mud", "scan_size_m": 2.0, "projection": "top",
                  "listing": _fab("01a37c9a-d12d-4ec4-8add-2a2c244efabd"), "published": "2026-11-05"},
    "rock": {"scan_id": "wgoradh", "title": "Rock Cliff", "scan_size_m": 2.0, "projection": "world_axes",
             "listing": _fab("6ae4a321-fb8c-4f67-b223-f540c5974b36"), "published": "2026-11-06"},
    "gravel": {"scan_id": "tkbhfjyaw", "title": "Gravel Floor", "scan_size_m": 2.0, "projection": "top",
               "listing": _fab("537dfa49-6fd1-4f55-8026-b485676b075f"), "published": "2026-11-06"},
    "asphalt": {"scan_id": "tkjlddjcw", "title": "Fine Asphalt", "scan_size_m": 2.0, "projection": "top",
                "listing": _fab("ac4e926c-aea5-4595-9e4c-1f9c609cd999"), "published": "2026-11-06"},
    "water_bed": {"scan_id": "peDhI20", "title": "Soil Mud", "scan_size_m": 2.0, "projection": "top",
                  "listing": _fab("594f71d6-43c3-4b09-ba18-325a92f323ff"), "published": "2026-11-06"},
}


def surface_for(layer: str) -> dict | None:
    """the build.json surface block for a paint layer, or None when it has no pick."""
    s = SURFACE_ASSETS.get(layer)
    if s is None:
        return None
    return {**s, "source": SOURCE, "license": LICENSE, "date": DATE}
