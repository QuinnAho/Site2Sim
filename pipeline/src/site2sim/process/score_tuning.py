"""design numbers for the ground score layers (lane gp step 1): light, wet, steep and open_ground.

every number here is a starting value from the research recipe (docs/03 Ground Placement from Site Data,
section 4) or the design note's score table, read and not measured. none is sourced for Hocking Hills:
no source gives cover percentages there. the real site's class shares are printed by the score checks.
"""

from __future__ import annotations

import os

# the one switch for the score layers. False gives the package as it was before lane gp (no moisture
# layer either, unless rule n2 is on and needs it). S2S_GROUND_SCORES=1 or 0 overrides it for one run
GROUND_SCORES_ON = True
ENV = "S2S_GROUND_SCORES"


def enabled(override: bool | None = None) -> bool:
    """the switch: the argument if given, else S2S_GROUND_SCORES (1 or 0) if set, else GROUND_SCORES_ON."""
    if override is not None:
        return bool(override)
    env = os.environ.get(ENV)
    return GROUND_SCORES_ON if env is None else env.strip() == "1"


# light: classes by canopy height. a gap is canopy under tree_tuning.MIN_TREE_M. an edge is a closed
# cell within this many metres of a gap. starting value
LIGHT_CLASSES = ("gap", "edge", "closed")  # codes 0, 1, 2
LIGHT_EDGE_M = 10.0

# wet: the moisture index (0 to 100) over 100, then inside the stream zone this much is added, capped at 1.
# the zone is every cell within this many metres of a mapped flowline or waterbody. starting values
WET_STREAM_BUFFER_M = 15.0
WET_STREAM_BOOST = 0.3

# steep: classes by the 1 m slope in degrees. talus is the research's 25 to 40, cliff over 40. flat under
# FLAT_MAX_DEG is a starting value. roughness is not built: nothing reads it yet
STEEP_CLASSES = ("flat", "slope", "talus", "cliff")  # codes 0, 1, 2, 3
STEEP_FLAT_MAX_DEG = 10.0
STEEP_TALUS_MIN_DEG = 25.0
STEEP_CLIFF_MIN_DEG = 40.0

# open ground: NDVI = (nir - red) / (nir + red) on NAIP, only on gap cells. code 0 is no data (not a gap).
# the thresholds are starting values: NDVI under ROCK_MAX is rock, under GRASS_MIN is bare, else grass
OPEN_NODATA = 0
OPEN_CLASSES = ("grass", "bare", "rock", "water")  # codes 1, 2, 3, 4
OPEN_NDVI_ROCK_MAX = 0.05
OPEN_NDVI_GRASS_MIN = 0.2
