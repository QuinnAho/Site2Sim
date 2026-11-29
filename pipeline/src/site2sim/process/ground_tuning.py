"""design numbers for the ground masks: the surface table, every threshold and every ribbon width.

starting values from docs/03 research, land cover mapping, section 1 (read, not measured), then set
against the first site's own numbers where noted. a change here is a data change, never a code change.
"""

from __future__ import annotations

from site2sim.process.land_use_rules import default_rules

# the surface table, in paint layer order. one landscape paint layer of eight is left spare.
# may_be_empty: a site can lack it entirely (no mapped road, no water, no cliff)
# the class tables below are the land-use rule file's (rules/land_use.json), filled in place by apply()
# at the foot of this module, so a name imported from here sees a request's own file
SURFACES: list[dict] = []
NAMES: list[str] = []

# canopy height ramp, metres: 0 below the low end, 1 above the high end. trees start at 3 m in the
# research table. the canopy model is unreliable under 3 m, so the ramp sits around it
CANOPY_RAMP_M = (2.0, 4.0)
# vegetation index ramp for green and open ground. research: 0.10 any vegetation, 0.20 canopy.
# on the first site mapped lawns read 0.20 at the median and car parks 0.05 at p75
GREEN_NDVI_RAMP = (0.05, 0.18)
# rock: very steep ground, whatever grows above it. research has 25 deg for bare steep ground. the
# gorge walls read 45 to 86 deg on the 1 m slope layer, wooded hillsides 15 to 35
ROCK_SLOPE_RAMP_DEG = (40.0, 55.0)
# water: flat ground. the elevation source flattens lakes, so the lake reads 0.000 deg up to p75,
# while car parks read 0.34 deg at p5
FLAT_RAMP_DEG = (1.0, 0.2)  # falling: 1 at 0.2 deg and under, 0 at 1 deg and over
# water must be open: no canopy over it
WATER_OPEN_CANOPY_RAMP_M = (1.5, 0.5)  # falling
# imagery says water: (green - nir) / (green + nir). the lake reads 0.11 at the median, car parks
# 0.03 at p95, land -0.26. sun glint pulls parts of the lake below 0, which is why the mapped water
# can confirm too
WATER_NDWI_RAMP = (0.03, 0.08)
# the mapped water confirms within this distance of its outline, since the outlines are coarse
WATER_MAP_NEAR_M = 15.0
# the soft edge of every distance ramp (ribbons, mapped water), metres
EDGE_M = 1.0
# the gaussian softening of the canopy and green fractions, in cells, so a 1 m speckle of the
# imagery does not stair-step the masks
SOFTEN_SIGMA_CELLS = 1.0

# ribbons: full width in metres per overture road class, and the surface a class has when the
# source gives no surface tag
ROAD_WIDTH_M: dict[str, float] = {}
ROAD_WIDTH_DEFAULT_M = 3.0
PAVED_CLASSES: set[str] = set()
# overture road_surface values
PAVED_TAGS: set[str] = set()
UNPAVED_TAGS: set[str] = set()
# a bridge or tunnel span paints nothing on the ground under it
SKIP_FLAGS: set[str] = set()
# car parks: overture infrastructure polygons of these classes. asphalt unless their surface says
# otherwise
PARKING_CLASSES: set[str] = set()
# mapped water polygons that confirm water: every polygon of these files except these classes
WATER_FILES: list[str] = []
WATER_SKIP_CLASSES: set[str] = set()
BUILDING_FILE = ""
SEGMENT_FILE = ""
INFRASTRUCTURE_FILE = ""

# the weights are computed in row blocks of this many rows, to keep memory small on a 2 km site
QUANTISE_BLOCK_ROWS = 256


def apply(rules: dict) -> None:
    """fill the class tables from a checked rules dict, in place."""
    global ROAD_WIDTH_DEFAULT_M, BUILDING_FILE, SEGMENT_FILE, INFRASTRUCTURE_FILE
    r = rules["surfaces"]
    SURFACES[:] = [dict(x) for x in r["table"]]
    NAMES[:] = [x["name"] for x in SURFACES]
    ROAD_WIDTH_M.clear()
    ROAD_WIDTH_M.update(r["road_width_m"])
    ROAD_WIDTH_DEFAULT_M = r["road_width_default_m"]
    for table, key in ((PAVED_CLASSES, "paved_classes"), (PAVED_TAGS, "paved_tags"),
                       (UNPAVED_TAGS, "unpaved_tags"), (SKIP_FLAGS, "skip_flags"),
                       (PARKING_CLASSES, "parking_classes"), (WATER_SKIP_CLASSES, "water_skip_classes")):
        table.clear()
        table.update(r[key])
    WATER_FILES[:] = r["water_files"]
    BUILDING_FILE = r["building_file"]
    SEGMENT_FILE = r["segment_file"]
    INFRASTRUCTURE_FILE = r["infrastructure_file"]


apply(default_rules())
