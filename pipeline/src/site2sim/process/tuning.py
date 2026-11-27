"""design numbers for processing, all in one place so a design change is a data change."""

# 0 asks gdal for its exact transformer. the default 0.125 px approximation moved heights by up to
# 18 mm on the first site, which is noise we do not need
WARP_TOLERANCE_PX = 0.0
# one warp thread, so the order of float sums never depends on the machine's core count
WARP_THREADS = 1
# gdal's working memory per warp. it reads the source in chunks that fit, so a 100 mb image
# never sits whole in memory
WARP_MEM_LIMIT_MB = 256

# cloud-optimised geotiff layout for every layer. deflate with the float predictor is lossless
COG_COMPRESS = "DEFLATE"
COG_PREDICTOR_FLOAT = "FLOATING_POINT"
COG_PREDICTOR_INT = "STANDARD"
COG_BLOCK = 512
COG_OVERVIEW_RESAMPLING = "BILINEAR"
# class codes must stay codes in the overviews, and averaged imagery stays averaged
COG_OVERVIEW_FOR = {"nearest": "NEAREST", "average": "AVERAGE"}

# vector layers: geoparquet compression. zstd is lossless, small, and every geoparquet reader has it
VECTOR_COMPRESSION = "zstd"
