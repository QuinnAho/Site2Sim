"""design numbers for the ground masks: the surface table, every threshold and every ribbon width.

starting values from docs/03 research, land cover mapping, section 1 (read, not measured), then set
against the first site's own numbers where noted. a change here is a data change, never a code change.
"""

from __future__ import annotations

# the surface table, in paint layer order. one landscape paint layer of eight is left spare.
# may_be_empty: a site can lack it entirely (no mapped road, no water, no cliff)
SURFACES = (
    {"id": 1, "name": "forest_floor", "colour": "#3b5a2a", "may_be_empty": False},
    {"id": 2, "name": "grass", "colour": "#8fbf4a", "may_be_empty": True},
    {"id": 3, "name": "bare_soil", "colour": "#a0805a", "may_be_empty": True},
    {"id": 4, "name": "rock", "colour": "#8c8c8c", "may_be_empty": True},
    {"id": 5, "name": "gravel", "colour": "#c8b98c", "may_be_empty": True},
    {"id": 6, "name": "asphalt", "colour": "#303030", "may_be_empty": True},
    {"id": 7, "name": "water_bed", "colour": "#2f5f8f", "may_be_empty": True},
)
NAMES = tuple(s["name"] for s in SURFACES)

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
ROAD_WIDTH_M = {
    "motorway": 12.0, "trunk": 10.0, "primary": 8.0, "secondary": 7.0, "tertiary": 6.5,
    "residential": 5.5, "unclassified": 5.0, "living_street": 5.0, "service": 4.0, "track": 3.0,
    "cycleway": 2.0, "bridleway": 2.0, "path": 1.5, "footway": 1.5, "steps": 1.5, "pedestrian": 3.0,
}
ROAD_WIDTH_DEFAULT_M = 3.0
PAVED_CLASSES = {"motorway", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified",
                 "living_street"}
# overture road_surface values
PAVED_TAGS = {"paved", "asphalt", "concrete", "paving_stones", "metal"}
UNPAVED_TAGS = {"unpaved", "gravel", "dirt", "compacted", "ground", "fine_gravel", "sand"}
# a bridge or tunnel span paints nothing on the ground under it
SKIP_FLAGS = {"is_bridge", "is_tunnel"}
# car parks: overture infrastructure polygons of these classes. asphalt unless their surface says
# otherwise
PARKING_CLASSES = {"parking"}
# mapped water polygons that confirm water: every polygon of these files except these classes
WATER_FILES = ("waterbodies", "water")
WATER_SKIP_CLASSES = {"swimming_pool"}
BUILDING_FILE = "building"
SEGMENT_FILE = "segment"
INFRASTRUCTURE_FILE = "infrastructure"

# the weights are computed in row blocks of this many rows, to keep memory small on a 2 km site
QUANTISE_BLOCK_ROWS = 256
