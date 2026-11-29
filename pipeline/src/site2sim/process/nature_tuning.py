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
