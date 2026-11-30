"""design numbers for the crown module (process/tree_crowns.py), one tree per crown of the canopy map.

every number here is a starting value from docs/03 research, crown delineation from canopy height, section 5,
or from the lane note (docs/05 log, lane notes, tc tree crowns), as each comment says. none was fitted on
this site. the top finder's window and the tree floor are tree_tuning's, so both modules find tops alike.
"""

from __future__ import annotations

# the switch: True makes the tree table one tree per crown (tree_crowns.py), False gives the detected tops
# plus the blue-noise fill (tree_tops.py, tree_fill.py) exactly as they were before the crown module
CROWNS_ON = True

# research step 1: the canopy is smoothed with a gaussian of this sigma, in metres, before tops and
# watershed. it also breaks the source's whole-metre flats. the research's 1.5 lost the top of a lower crown
# beside a taller one (test_two_touching_crowns), so this is today's 1.0 (tree_tuning.SMOOTH_SIGMA_CELLS).
# starting value
SMOOTH_SIGMA_M = 1.0
# scikit-image's watershed connectivity: 1 floods to the 4 side neighbours, 2 to all 8. starting value
CONNECTIVITY = 1

# research step 3: two touching segments merge when the highest point on their shared edge (the saddle) is
# over this share of the lower top. the research's own rule, no source. starting value
MERGE_SADDLE_SHARE = 0.90

# lane note step 2: a segment whose width over height (2 x sqrt(area / pi) / height) is over this is too
# wide for one tree and is split. 0.6 is just over the widest oak crowns (0.32 to 0.39 of height) and the
# beech measured in lane tl. starting value
SPLIT_WIDTH_PER_HEIGHT = 0.6
# the split looks for tops again inside the wide segment with the window radius times this share (so
# 0.05 h, still clipped to tree_tuning's 2 to 5 m). starting value
SPLIT_WINDOW_SHARE = 0.5
# inside a split segment the new pieces merge at this saddle share. the research's 80 percent. a merge that
# would make a piece too wide again is never taken. starting value
SPLIT_MERGE_SHARE = 0.80

# research step 5: a crown reaches at most this share of its tree's height from the top, as a radius. an oak
# crown is 0.32 to 0.39 of its height wide, so 0.25 h is a safe ceiling. and never past the old module's
# largest crown, tree_tuning.CROWN_MAX_M. starting value
CAP_RADIUS_PER_HEIGHT = 0.25
# research step 5: a crown keeps only cells whose canopy is at least this share of its tree's height
# (dalponte's th_seed, lidR default). starting value
CAP_LOW_SHARE = 0.45

# lane note step 2: canopy left with no tree after the cap gets new trees, at least tree_tuning.MIN_SPACING_M
# from every other tree, flooded and capped like the first, for this many rounds. a cell cut for being low
# against its own crown seeds none: it is that crown's edge. starting value, 16 measured on the real site in
# this lane (8 left 5 percent more canopy bare)
GAP_ROUNDS = 16
# a leftover patch smaller than this, in square metres, gets no tree: a crown of 1 m radius at the least.
# starting value
GAP_MIN_AREA_M2 = 3.0
# a leftover top is the highest leftover cell within this share of its own crown cap (cap_radius), so a new
# tree has room for a crown, not a sliver. starting value, set on the real site in this lane
GAP_WINDOW_SHARE = 1.0
# a leftover tree whose capped crown radius is under this share of its cap is dropped, so the leftover is not
# filled with slivers. starting value, set on the real site in this lane
GAP_MIN_RADIUS_SHARE = 0.4

# the check trees.crowns. the segments' union covers at least this share of the canopy cells. the lane note
# said 95 percent by construction, but the cap's low cut leaves each crown's edge bare and the leftover's
# slivers get no tree: the real site measured 94.6 percent with 16 rounds and 94.7 with 32. so a floor that
# catches a broken step, not the target. starting value
COVER_MIN = 0.90
# and every tree's crown width over height is inside this band. the top is the cap (2 x 0.25), the floor a
# sanity bound on a squeezed crown. starting values
WIDTH_PER_HEIGHT_BAND = (0.02, 2 * CAP_RADIUS_PER_HEIGHT)
# a radius and the cap agree to this, in metres, so a last-bit difference is not a failure
RADIUS_TOL_M = 1e-6
