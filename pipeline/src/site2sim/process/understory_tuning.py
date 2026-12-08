"""design numbers for the understory (lane us, process/tree_understory.py): the stems of 2.5 to 12.4 cm under
the crowns. the counts come from the stand table (rules/understory_stand.json). the placement numbers are the
research note's starting values (docs/03 Understory from Inventory, section 5), design values with no source.
"""

from __future__ import annotations

# the switch, off by default: off gives the tree table as it was. S2S_UNDERSTORY (1 or 0) overrides it for
# a run
UNDERSTORY_ON = False
ENV_ON = "S2S_UNDERSTORY"
# 1.0 is the inventory's count, a trial sets less. S2S_UNDERSTORY_SCALE overrides it for a run
UNDERSTORY_DENSITY_SCALE = 1.0
ENV_SCALE = "S2S_UNDERSTORY_SCALE"
# no stem under this is made: the stand table's share of shorter stems is left out of the target
UNDERSTORY_MIN_HEIGHT_M = 2.0
STAND_FILE = "understory_stand.json"
# a stand table group for each forest type group code it has, this one for the rest
STAND_OTHER = "other"

# forest ground: a cell under canopy, or one with at least this share of canopy cells in a box this far out
# each way, so a small opening in the stand is forest and a field is not
FOREST_REACH_M = 10.0
FOREST_SHARE = 0.5
# a gap is forest ground with canopy under this. stems weigh more there, and clumps start there
GAP_MAX_M = 5.0
GAP_WEIGHT = 1.5
CLOSED_WEIGHT = 1.0
# no two understory stems closer than this
SPACING_M = 1.0
# no stem closer to a canopy trunk than this share of that tree's crown radius, read over its nearest trunks
TRUNK_CLEAR_SHARE = 0.4
TRUNK_NEIGHBOURS = 4
# this share of the thin stems stand in clumps of this radius round seeds in gaps, this many stems a seed
CLUMP_SHARE = 0.6
CLUMP_RADIUS_M = 4.0
CLUMP_STEMS = 8
# a stem is at most this share of the canopy over its point, the highest canopy within this reach
HEIGHT_CAP_SHARE = 0.7
CAP_REACH_M = 5.0
# candidates drawn per stem wanted, so the rules can reject some and the count still reaches the target. 1.6
# left the hand-made test stand 2 percent short at 1,200 stems a hectare: the trunks took 12 and the spacing
# about 40 percent of the scattered candidates
OVERSAMPLE = 2.5
CLUMP_OVERSAMPLE = 2.5

# the variants a stem may be drawn as, by asset row, and the scale band they may be stretched over. a stem
# no variant serves inside the band is dropped and counted. heights come from the land-use rule file
VARIANTS = {"european_beech": ("european_beech_c", "european_beech_d"),
            "norway_maple": ("norway_maple_c", "norway_maple_d")}
SCALE_BAND = (0.7, 1.4)
# a species with a row of its own draws from it first, then the others. every other species draws from all
OWN_ROW = {"beech": "european_beech", "maple": "norway_maple"}
# the stand table's "other" species (dogwood, redbud, sassafras and the rest) stand as this species
STANDIN_SPECIES = "maple"
# trees.understory: the stems with those dropped for no variant are the target to this share, and a height may
# pass the cap or the floor by this much
CHECK_COUNT_TOL = 0.05
CHECK_HEIGHT_TOL_M = 0.001
# the random stream under the request's seed, past tree_tuning's five
STREAM_UNDERSTORY = 5
