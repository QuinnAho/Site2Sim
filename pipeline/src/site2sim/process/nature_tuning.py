"""design numbers for the nature rules (docs/02 design, nature rules approaches). one block per rule.

n1 and n5, trees on cliffs (process/nature_cliffs.py). the limits are the approaches note's starting values,
set by the orchestrator, not read from an opened source.
"""

from __future__ import annotations

# the cliff rules run when True. False gives the tree table as it was before them, which the check compares
# with
NATURE_CLIFFS_ON = True
# n1: a trunk whose footprint is steeper than this, in degrees, moves to the nearest ground at or under it
STABLE_SLOPE_MAX_DEG = 45.0
# n5: a filled tree whose footprint is steeper than this is dropped. a detected tree never is
FACE_SLOPE_MAX_DEG = 60.0
# n1: a detected tree leans so its crown stays over its measured top. the lean is atan(move / height) and
# never more than this, so a short tree's reach is shorter than its crown
LEAN_MAX_DEG = 25.0
# the footprint's slope is the steepest slope layer cell under its centre and this many points round the trunk
# circle (tree_tuning.TRUNK_RADIUS_M times the scale)
FOOTPRINT_POINTS = 8
# nature.cliffs: a lean matches atan(move / height) to this, in degrees
LEAN_TOL_DEG = 0.01
# nature.cliffs: two trunks are the spacing apart to this, in metres, so a last-bit difference in a
# distance is not a failure
SPACING_TOL_M = 1e-6

# n2, species follow the landform (process/moisture.py, species_landform.py). the recipe and the numbers are
# docs/03 Species by Landform, question 4. the species optima are placeholders set from the class statements,
# not fitted: the sources give class order and class shares, not per-species curves
# the rule runs when True. False gives the tree table and package as they were before it, with no moisture
# layer. S2S_NATURE_SPECIES=1 in the environment turns it on for one run, and tree_table's species_rule
# argument for one call
NATURE_SPECIES_ON = False
# the index is made on this cell, in metres. at 1 m the curvature and flow are noise
N2_CELL_M = 10.0
# depressions whose deepest cell is under this, in metres, are filled before the flow runs
N2_SINK_MAX_M = 2.0
# the tilt that lets a filled flat drain, in metres per cell. a method constant, far under the lidar's noise
N2_FLAT_EPS_M = 1e-4
# how the flow term spreads water: "mfd" (multiple flow direction, freeman 1991: a cell sends to every lower
# neighbour in proportion to slope ** exponent) or "d8" (all to the steepest one, the layer as it was before
# version 2). d8 prints parallel streaks on an even slope. 1.1 is freeman's own value, and kopecky et al 2021
# found an exponent near 1 the best for soil moisture
N2_FLOW_METHOD = "mfd"
N2_FLOW_EXPONENT = 1.1
# how the 10 m index comes back to the site grid: "cubic" (a spline, no kink at the cell centres) or
# "bilinear" (the layer as it was before version 2, a kink and a visible block at each cell)
N2_UPSAMPLE = "cubic"
# a gaussian on the 10 m index before it comes back, sigma in coarse cells (0 is off, the old layer). the
# curvature and hillshade terms at 10 m carry the lidar's ripples, which print as stripes and blocks. 0.7 cut
# the across-slope roughness of the index on the real site by about 60 percent and keeps the 30 m forms
N2_SMOOTH_CELLS = 0.7
N2_SUN_AZIMUTH_DEG = 22.5
N2_SUN_ALTITUDE_DEG = 45.0
# hillshade 139 scores 0 and 221 scores 100 (peters 2026). flat ground reads 180
N2_HILLSHADE_LINE = (139.0, 221.0)
# peters' 200 cells of 30 m, as an area so the cell size does not move it
N2_FLOW_CAP_KM2 = 0.18
# curvature is clipped to plus or minus this (arcgis units, negative is a bowl), then scored by a logistic of
# this steepness (a choice of ours: 6 puts the clip at about 3 and 97)
N2_CURV_CLIP = 0.6
N2_CURV_STEEPNESS = 6.0
# no soil layer, so the weights of dyer 2001
N2_WEIGHTS = {"hillshade": 0.50, "flow": 0.35, "curvature": 0.15}
# xeric under the first, intermediate to the second, mesic over it. the third splits the mesic (hydromesic)
N2_CLASS_BREAKS = (35.0, 50.6, 70.0)
# the species picker: 0 is picker 1's draw, 1 is the sorted order. the jitter is the share of a rank's
# width a random push can move a tree, so the order is not a hard sort. 0.3 is set by the shape of the oak
# share over the moisture classes on the real site: divided by its mean it reads 1.30, 0.96, 0.74 against
# iverson's field shares of 1.25, 1.02, 0.73 (87, 71, 51 percent). 0.7 made it 2.52, 0.45, 0.03. the
# absolute shares cannot match, since the group mixes in tree_tuning hold less oak than those plots
N2_LAMBDA = 0.3
N2_JITTER = 0.1
# (ridge set so about 17 percent of the trees stand on one, dyer and hutchinson's 18 percent of the area)
# ridge: at most this many coarse cells drain through it and it stands this many metres over the mean of the
# TPI radius round it. gorge: slope over this and relief (highest less lowest ground) over this within the
# relief radius. stream: within this many metres of a mapped flowline
N2_RIDGE_FLOW_MAX_CELLS = 3
N2_RIDGE_TPI_M = 6.0
N2_TPI_RADIUS_M = 100.0
N2_GORGE_SLOPE_DEG = 20.0
N2_GORGE_RELIEF_M = 30.0
N2_RELIEF_RADIUS_M = 50.0
N2_STREAM_BUFFER_M = 25.0
# how a species is placed: "rank" down the index by its optimum, "gorge" by the gorge flag first and the index
# second, "stream" by the buffer only. optimum is the index a species favours, placeholders
N2_SPECIES = {
    "pine": {"rule": "rank", "optimum_imi": 15.0},
    "oak": {"rule": "rank", "optimum_imi": 30.0},
    "hickory": {"rule": "rank", "optimum_imi": 42.0},
    "maple": {"rule": "rank", "optimum_imi": 48.0},
    "ash_elm": {"rule": "rank", "optimum_imi": 55.0},
    "tulip_poplar": {"rule": "rank", "optimum_imi": 58.0},
    "beech": {"rule": "rank", "optimum_imi": 65.0},
    "hemlock": {"rule": "gorge", "optimum_imi": None},
    "sycamore": {"rule": "stream", "optimum_imi": None},
}
# nature.species: a tree is ruled when its species moved from picker 1's draw. the check's limits
N2_OAK_GAP_POINTS = 20.0
N2_HEMLOCK_RIDGE_MAX = 0.05
N2_SYCAMORE_STREAM_MIN = 0.90
# the floor of the rank agreement (spearman of a tree's index against its species' optimum, per group). set
# from the real site run at lambda 0.3, which measured 0.26 at the lowest group (800), a margin of 0.06. a
# reversed optimum table goes negative, so it still fails
N2_SPEARMAN_FLOOR = 0.2
