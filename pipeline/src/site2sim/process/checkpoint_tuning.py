"""design numbers for the checkpoints: the points the engine's level is read back at.

a change here is a data change, never a code change. the counts are the lane 2a brief's.
"""

from __future__ import annotations

CHECKPOINTS_VERSION = "0.1.0"
CHECKPOINTS_FILE = "unreal/checkpoints.json"

# how many points carry a height, and how many carry the paint weights too
HEIGHT_POINTS = 100
WEIGHT_POINTS = 20
# vertices this close to the landscape's border are never picked, so a straight-down trace lands
# on the heightfield and not on its edge
MARGIN_VERTICES = 2
# the steepest vertices, kept this far apart so they are not all one cliff cell
STEEP_POINTS = 12
STEEP_SPACING_VERTICES = 8
# height points per paint layer, picked where that layer is the strongest. a layer that is the
# strongest nowhere gets none
PER_LAYER_HEIGHT_POINTS = 6
# a weight point at the middle of each layer, then points where layers blend
BLEND_POINTS = 6
# a blend: no layer above this weight, and at least two above zero
BLEND_MAX_WEIGHT = 200

# the player start: over the site's centre vertex, this far above the ground there, facing north.
# engine y points south, so north is yaw -90
START_ABOVE_GROUND_CM = 200.0
START_YAW_DEG = -90.0
