"""the ground material table: which installed surface each paint layer shows, and where it came from.

picked from frames in lane x2c, the owner's yes in D-031 and D-033. a layer with None has no pick yet
and keeps its flat colour. a change here is a data change, never a code change.

scan_id: the id the surface's folder ends in. scan_size_m: the side of the scanned square, from the
listing, so the surface tiles at its real size. projection: "top" samples straight down, "world_axes"
samples along all three world axes so a steep wall does not stretch.
"""

from __future__ import annotations

from site2sim.process.land_use_rules import default_rules

# the three below and the table are the land-use rule file's, filled by apply() at the foot of this module
SOURCE = ""
LICENSE = ""
DATE = ""
PROJECTIONS = ("top", "world_axes")

SURFACE_ASSETS: dict[str, dict | None] = {}


def surface_for(layer: str) -> dict | None:
    """the build.json surface block for a paint layer, or None when it has no pick."""
    s = SURFACE_ASSETS.get(layer)
    if s is None:
        return None
    return {**s, "source": SOURCE, "license": LICENSE, "date": DATE}


def apply(rules: dict) -> None:
    """fill the table from a checked rules dict, in place."""
    global SOURCE, LICENSE, DATE
    m = rules["ground_material"]
    SOURCE, LICENSE, DATE = m["source"], m["license"], m["date"]
    SURFACE_ASSETS.clear()
    SURFACE_ASSETS.update({k: (dict(v) if v else None) for k, v in m["layers"].items()})


apply(default_rules())
