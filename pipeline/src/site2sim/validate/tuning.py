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
