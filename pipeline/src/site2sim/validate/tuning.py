"""thresholds for the site package checks. tightening one is free, loosening one needs the owner."""

# the ground heights a site on earth can have. anything outside is a unit or datum mistake
HEIGHT_MIN_M = -500.0
HEIGHT_MAX_M = 9000.0

# a layer's grid must be the site grid, to float noise. half a cell is 0.5, so this is far below it
GRID_TOLERANCE_CELLS = 1e-9

# rounding to the nearest step is off by half a step at most. the slack covers float64 decode noise
ROUNDTRIP_MAX_STEPS = 0.5
ROUNDTRIP_SLACK_STEPS = 1e-6

# build.json numbers are recomputed and compared to this, so only float printing noise is allowed
BUILD_FLOAT_TOLERANCE = 1e-9

# the height layer against its raw window at the raw cells' own centres. on smooth ground two 1 m
# grids should agree to centimetres. the stop clause of lane 1c is 0.5 m
SMOOTH_SLOPE_DEG = 15.0
RAW_MATCH_MAX_SMOOTH_M = 0.5

# the golden fixture on another machine: resampled floats may differ in the last bits
GOLDEN_FLOAT_TOL_M = 0.001
GOLDEN_IMAGE_TOL_STEPS = 1
# numbers in site.json and build.json that come from those floats, as a relative tolerance
GOLDEN_FIELD_REL_TOL = 1e-5

# canopy heights a tree can have. 100 m is over the tallest tree on earth, so more is a unit mistake
CANOPY_MIN_M = 0.0
CANOPY_MAX_M = 100.0

# slope is an angle from the horizontal. the layer is recomputed from height and must agree to this
SLOPE_MIN_DEG = 0.0
SLOPE_MAX_DEG = 90.0
SLOPE_RECOMPUTE_TOL_DEG = 1e-3

# the imagery layer: red, green, blue, near infrared. a band whose values barely vary is blank
# (a black or white fill). real aerial bands vary by tens of digital numbers
IMAGERY_BANDS = ("red", "green", "blue", "nir")
IMAGERY_MIN_STD_DN = 1.0

# a vector coordinate may sit on the square's edge, plus float noise from the clip
VECTOR_EDGE_TOL_M = 1e-6

# registration, canopy against the imagery's vegetation index (rung v2). the search runs this far
# each way. the starting threshold is 1.5 cells of the coarser layer (validation, the ladder), and
# the site grid is the coarser one here at 1 m
REG_MAX_SHIFT_M = 5.0
REG_THRESHOLD_CELLS = 1.5
# 0: no high-pass. on the first site 0, 9, 15 and 31 cell boxes all put the peak 2 cells south,
# so the simplest one is used
REG_HIGHPASS_CELLS = 0

# the ground masks: every cell's 8-bit weights sum to exactly this, so the engine shows no seam
WEIGHTS_SUM = 255
# shares listed in site.json are recomputed from the layers and must agree to float noise
SHARE_TOL = 1e-9

# trees: a detected tree is the canopy's height at its cell, to float noise. the ground under a tree is
# the height layer at its cell
TREE_HEIGHT_TOL_M = 1e-3
# unreal/trees.csv is written to 0.1 cm, so it may differ from the table by half of that, plus noise
TREE_CSV_TOL_CM = 0.051
# the stand's tree count against the target the fill aims for: the fill can fall short only when the
# open canopy runs out of room at the fill spacing
TREE_DENSITY_TOL = 0.05

# rung v1, terrain against the reference surface model. open ground: a surface model sees the ground
# only where nothing stands on it, and the 30 m average is fair only where the ground is gentle
V1_OPEN_CANOPY_M = 2.0
V1_OPEN_SLOPE_DEG = 10.0
# a reference cell is compared when it holds this share of a full cell's package cells (it lies inside
# the site) and this share of them is open ground
V1_COVER_MIN = 0.95
V1_OPEN_SHARE_MIN = 0.9
# fewer compared cells than this is no result, never a pass: two standard errors of a 3 m spread over
# 30 cells are 1.1 m, about half the 2 m bias limit
V1_MIN_CELLS = 30
# starting values from the validation ladder: bias within 2 m once the datum gap is off, rmse under
# 5 m, the best shift under half a reference cell
V1_BIAS_MAX_M = 2.0
V1_RMSE_MAX_M = 5.0
V1_SHIFT_MAX_CELLS = 0.5
# the shift search, in reference cells each way and the step between tries
V1_SEARCH_CELLS = 2.0
V1_SEARCH_STEP_CELLS = 0.1
# a shift is trusted only when sliding the grids one cell off the best raises the spread this much.
# on flat ground the spread barely changes and the best shift is noise
V1_SHIFT_MIN_RISE_M = 0.5

# rung v2, more pairs of layers from different sources. each runs on k x k block means of the site grid,
# so a wide search stays quick, and searches this far each way
V2_BLOCK_CELLS = {"water": 3, "roads": 3, "streams": 4}
V2_SEARCH_M = {"water": 15.0, "roads": 30.0, "streams": 40.0}
# a lidar model flattens water, so water is the terrain under this slope
V2_WATER_FLAT_DEG = 1.0
# mapped lines are drawn as ribbons this far each side of the line
V2_RIBBON_HALF_M = 3.0
# the terrain's low lines: how far a cell sits under the mean of this box around it
V2_LOW_BOX_M = 31.0
# a registration match is weak, no result, under this sharpness (peak-to-sidelobe). one rule for every
# pair, the canopy against the vegetation index too. on the synthetic pairs a true shift reads about 4
# and unrelated fields under 3
REG_MIN_PSR = 3.0
# a v2 pair is weak with fewer lit blocks than this
V2_MIN_LIT_BLOCKS = 50
# the quarters' trusted shifts may sit this far apart. a 2 degree turn moves a quarter centre 700 m out
# by 24 m, so quarters 1.4 km apart then disagree by about 35 m
V2_QUARTER_SPREAD_MAX_M = 10.0

# a checkpoint's x, y and z are recomputed from build.json, so only float printing noise is allowed,
# as a share of one height step
CHECKPOINT_TOL_STEPS = 0.01
