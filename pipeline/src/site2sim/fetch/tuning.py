"""design numbers for fetching, all in one place so a design change is a data change."""

# extra ground around the site square, so the later reprojection never runs off the edge
FETCH_MARGIN_M = 250.0

# points per edge when the site square is mapped to another projection. the edges of a
# square bend a little in lat/lon and utm, so corners alone can miss the true extent.
EDGE_POINTS = 33

# a generic client name for every outside request. no project name, no contact details
USER_AGENT = "geodata-fetch/0.1"

# service calls: give up after this many tries, waiting backoff * 2^n between them
HTTP_TRIES = 3
HTTP_BACKOFF_S = 2.0
HTTP_TIMEOUT_S = 60.0

# output geotiff layout. deflate with the float predictor is lossless and shrinks dems well
OUT_BLOCK = 512
OUT_COMPRESS = "deflate"
OUT_PREDICTOR = 3
# whole-number rasters take the horizontal predictor, the float one is invalid for them
OUT_PREDICTOR_INT = 2

# a tile origin may sit this far off the shared pixel grid (in pixels) and still count as on it
GRID_TOLERANCE_PX = 1e-6

# canopy height v2: tiles are web-mercator quadtree tiles at this zoom, 10 digit quadkeys
CHM_ZOOM = 10
CHM_BASE = "https://dataforgood-fb-data.s3.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3"
# the latitude where web mercator stops, tiles do not exist beyond it
MERC_MAX_LAT = 85.0511287798066
# a cell taller than this counts as tree canopy in the stats the record keeps
CANOPY_TALL_M = 3
