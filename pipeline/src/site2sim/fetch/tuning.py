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

# arcgis rest queries: records asked per page (the service allows 2500) and a cap on pages so a
# service that never says "done" cannot loop for ever
ARCGIS_PAGE_SIZE = 2500
ARCGIS_MAX_PAGES = 20

# overture types fetched, in file order: type name for the tool -> theme (for the record)
OVERTURE_TYPES = {
    "building": "buildings",
    "building_part": "buildings",
    "segment": "transportation",
    "water": "base",
    "land_use": "base",
    "land_cover": "base",
    "infrastructure": "base",
}
# a fetch of one overture type that returns more rows than this is a mistake in the window
OVERTURE_MAX_ROWS = 200_000
# the file-level size stop for a single download
OVERTURE_MAX_BYTES = 300 * 1024 * 1024
# parquet output: fixed so a rerun with the same rows gives the same bytes
PARQUET_COMPRESSION = "zstd"
# the pinned overture release. the schema breaks on 2026-12-16 and files are kept about 60 days
OVERTURE_RELEASE = "2026-11-18.0"

# image service exports (arcgis imageserver). the server resamples whatever it is asked for, so every
# export asks for the source's own grid with nearest neighbour, and the stitch checks what came back
EXPORT_INTERPOLATION = "RSP_NearestNeighbor"
# never ask for more than this many pixels along one side, even if the service allows more.
# the naip service states 4000 but answered 500 at 2843 and worked at 2700, so stay well under
EXPORT_CHUNK_CAP_PX = 2500
# exports asked for at once. few, it is a shared public server
EXPORT_WORKERS = 4
# the naip service draws each export before it sends a byte: 27 s at 512 px and 40 to 52 s at 1066 on
# 2026-12-29, and 2132 always ran into its gateway's time limit (504)
NAIP_CHUNK_PX = 800
# strips of a mirrored naip tile read at once. measured on 2026-12-29: 0.3 megapixels a second one at a time,
# about 1 at 8, where the line is the limit. the first site's window is about 80
NAIP_MIRROR_READS = 8
# a grid read from a service is rounded to this many decimals, so 0.29999999999999938 is 0.3
GRID_DECIMALS = 6
# the returned image may start this far (in pixels) from where it was asked and still count as aligned
EXPORT_ALIGN_TOL_PX = 1e-3
# the catalog query of an image service lists at most this many items before we call the site too big
CATALOG_MAX_ITEMS = 20
# forest type group value that the service does not name (it states codes 100 to 999 only)
BIGMAP_UNNAMED_CODES = (0,)

# copernicus glo-30, the reference surface model the build never uses (rung v1)
GLO30_BASE = "https://copernicus-dem-30m.s3.amazonaws.com"
# a 1 degree cell per tile. a window this many cells wide or more is a mistake in the request
GLO30_MAX_TILES = 4
# geoid grids from the proj cdn, sampled at the site centre so rung v1 can state the datum gap.
# vertical datum name -> grid of the geoid height above that datum's ellipsoid
GEOID_GRIDS = {
    "EGM2008": "https://cdn.proj.org/us_nga_egm08_25.tif",
    "NAVD88": "https://cdn.proj.org/us_noaa_g2018u0.tif",
}
