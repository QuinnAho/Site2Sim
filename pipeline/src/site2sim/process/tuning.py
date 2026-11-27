"""design numbers for processing, all in one place so a design change is a data change."""

# 0 asks gdal for its exact transformer. the default 0.125 px approximation moved heights by up to
# 18 mm on the first site, which is noise we do not need
WARP_TOLERANCE_PX = 0.0
# one warp thread, so the order of float sums never depends on the machine's core count
WARP_THREADS = 1

# cloud-optimised geotiff layout for every layer. deflate with the float predictor is lossless
COG_COMPRESS = "DEFLATE"
COG_PREDICTOR_FLOAT = "FLOATING_POINT"
COG_BLOCK = 512
COG_OVERVIEW_RESAMPLING = "BILINEAR"

# the ground heights a site on earth can have. anything outside is a unit or datum mistake
HEIGHT_MIN_M = -500.0
HEIGHT_MAX_M = 9000.0
