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

# a tile origin may sit this far off the shared pixel grid (in pixels) and still count as on it
GRID_TOLERANCE_PX = 1e-6
