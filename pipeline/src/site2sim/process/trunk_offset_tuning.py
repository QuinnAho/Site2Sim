"""design numbers for the trunk offset (lane tp, process/trunk_offset.py): a canopy tree keeps its crown where
the canopy shows it and its trunk's base stands off by a drawn offset. the offset's mean is the mean of the
two deciduous stands in docs/03 Tree Lean and Trunk Offset (1.18 and 0.93 m). the shape, the direction's
spread and the landing rules are design values with no source.
"""

from __future__ import annotations

# the switch, off by default: off gives the tree table as it was. S2S_TRUNK_OFFSET (1 or 0) overrides it
# for a run
TRUNK_OFFSET_ON = False
ENV_ON = "S2S_TRUNK_OFFSET"
# the direction function by name, "uniform" or "downslope". S2S_TRUNK_OFFSET_DIRECTION overrides it for a run
DIRECTION = "downslope"
ENV_DIRECTION = "S2S_TRUNK_OFFSET_DIRECTION"

# the offset's length is drawn from a rayleigh with this mean, so about 3.1 m at one in a thousand (the
# stands' largest were 3.05 and 3.29 m). it is capped at the crown radius and at height times tan of the cliff
# rule's lean cap (nature_tuning.LEAN_MAX_DEG)
OFFSET_MEAN_M = 1.05

# downslope: the crown's bearing from the base is a von mises round the downslope bearing. its concentration
# is KAPPA_AT_REF at REF_SLOPE_DEG of slope, in proportion to the slope, 0 on flat ground, never
# over KAPPA_MAX
KAPPA_AT_REF = 0.6
REF_SLOPE_DEG = 9.0
KAPPA_MAX = 0.9
# the von mises is drawn by rejection under a flat envelope. at kappa 0.9 a try is kept about half the time,
# so this many tries leave about one tree in 10^14 on the mean bearing
VON_MISES_TRIES = 48

# a drawn base that does not land (blocked cell, steep footing, a cell centre) halves its offset up to this
# many times, then the tree is left as it was
LAND_HALVINGS = 4
# no two trunk bases closer than this: the moved trees of a pair halve their offsets, up to this many passes,
# then the ones still too close are left as they were
FLOOR_M = 1.0
FLOOR_PASSES = 6
# a base nearer its cell's centre than this is on the centre, and does not land
CENTRE_TOL_M = 0.01
# a tree over a blocked cell takes the nearest free cell in reach, at a spot drawn inside it: the cell's
# centre plus up to this share of the cell each way, which keeps it off the edges
OFF_ROAD_SPOT_SHARE = 0.4

# trees.trunk_offset: the mean offset of the moved trees is OFFSET_MEAN_M to this share
CHECK_MEAN_TOL = 0.20
# and an offset may pass the crown radius by this much, in metres, a last-bit difference
CHECK_DIST_TOL_M = 1e-6

# the manifest gives the share of moved trees leaning over each of these, in degrees
REPORT_LEAN_OVER_DEG = (5.0, 10.0)

# the random stream under the request's seed, past understory_tuning's
STREAM_TRUNK_OFFSET = 6
