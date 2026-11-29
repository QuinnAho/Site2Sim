"""design numbers for the tree table: the top finder, the fill, the crowns and the species mixes.

the finder's numbers are the research recipe's starting values (docs/03 research, land cover
mapping, section 4: sigma 1 to 2 px, window radius about 0.1 to 0.15 x height), read and not
measured. the fill density and the species mixes are not from an opened source, see each comment.
"""

from __future__ import annotations

# a tree is at least this tall. research: 3 m, some studies 5 m
MIN_TREE_M = 3.0
# the canopy is smoothed before the tops are looked for, in cells
SMOOTH_SIGMA_CELLS = 1.0
# the window a top must be the highest in: its radius grows with height, clipped
WINDOW_PER_HEIGHT = 0.1
WINDOW_MIN_M = 2.0
WINDOW_MAX_M = 5.0
# no two trees of any kind closer than this. the smallest window keeps detected tops this far apart
MIN_SPACING_M = WINDOW_MIN_M

# filled trees: added inside canopy until the stand reaches a target number of canopy trees per
# hectare. 130 is the orchestrator's number from general forestry figures for eastern hardwood
# stands, not from a source that was opened. smaller trees and the understory are not in the table
TARGET_PER_HA_DEFAULT = 130.0
TARGET_PER_HA = {100: 130.0, 160: 130.0, 400: 130.0, 500: 130.0, 700: 130.0, 800: 130.0}
# a filled tree keeps this far from every other tree, so the fill is blue noise, not clumps
FILL_SPACING_M = 4.0
# a filled tree moves off its cell centre by up to this, each axis, so the fill is not a grid. under
# half a cell, so it stays on its cell
FILL_JITTER_M = 0.49
# a filled tree is the canopy's height at its spot, lowered by up to this share, never raised
FILL_HEIGHT_DROP_MAX = 0.15
# candidates are checked this many at a time before the one-by-one pass
FILL_BATCH = 4096

# crown radius: a share of the height, but no more than a share of the distance to the nearest tree
CROWN_PER_HEIGHT = 0.2
CROWN_NN_SHARE = 0.6
CROWN_MIN_M = 1.0
CROWN_MAX_M = 8.0

# species groups per forest type group code (usfs bigmap), as parts per thousand. starting values set
# by hand from the group names, not from a source that was opened. a plot-level species list (fia)
# would replace them
SPECIES = ("oak", "hickory", "maple", "beech", "tulip_poplar", "hemlock", "pine", "ash_elm", "sycamore")
MIX = {
    100: {"pine": 700, "hemlock": 100, "oak": 100, "maple": 100},
    160: {"pine": 750, "oak": 150, "hickory": 100},
    400: {"oak": 450, "pine": 400, "hickory": 150},
    500: {"oak": 450, "hickory": 200, "maple": 150, "tulip_poplar": 100, "beech": 100},
    700: {"ash_elm": 500, "sycamore": 300, "maple": 200},
    800: {"maple": 450, "beech": 300, "hemlock": 150, "tulip_poplar": 100},
}
MIX_TOTAL = 1000
# where the forest type map names no group (code 0, non-forest at 30 m), the biome map picks one.
# landfire evt codes: mesophytic forest, riparian and swamp forest, evergreen, mixed, plantation
BIOME_TO_GROUP = {7321: 800, 9224: 700, 9314: 700, 7906: 100, 7926: 100, 7907: 400, 7927: 400, 9312: 100}
DEFAULT_GROUP = 500

# random streams under the request's seed, one per use, so the fill and the species never share draws
STREAM_FILL = 1
STREAM_SPECIES = 2

# the placement rules of lane 2e (process/tree_place.py). a stream of its own, so the fill and the species
# draw what they always did
STREAM_PLACE = 3
# the species picker of lane n2 (process/species_landform.py)
STREAM_LANDFORM = 4
# a tree asset is scaled inside this band if any variant allows it. the top is wider than the bottom: the
# owner wants more variety and is fine with thicker trunks, so a tall tree can take a smaller variant
SCALE_MIN = 0.75
SCALE_MAX = 1.6
# the trunk's footprint is a circle of this radius at scale 1. the base is the lowest ground under it,
# read at the centre and at this many points round the circle
TRUNK_RADIUS_M = 0.4
CIRCLE_POINTS = 8
# the tree is sunk this far under that lowest ground, so no root shows on the downhill side
SINK_CM = 10.0
# on a cliff edge the footprint's lowest ground can be metres under the centre. the base never goes further
# under the centre's ground than this, so a trunk is not buried to its crown. a hair under the check's limit,
# so the csv's rounding cannot cross it. the few trees this holds up stand with a lower edge in the air
BASE_CLAMP_CM = 290.0
# where the engine step places trees: the whole site, or only the scatter patch (scatter_tuning.PATCHES) when
# False. the whole site measured on the dev pc's 8 gb card in lane 2e: 47,870 trees, build peak 4.6 gb
TREES_WHOLE_SITE = True
# unreal.trees: a base may be no more than this under the ground at its tree's centre, and a scale is the
# row's height over the variant's bounds height to this share
BASE_UNDER_MAX_CM = 300.0
SCALE_REL_TOL = 0.001
