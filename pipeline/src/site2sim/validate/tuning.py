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
