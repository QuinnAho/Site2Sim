"""canopy height from the meta and wri chmv2 map: find the quadtree tiles, read the window.

whole metres, uint8, web mercator. tiles are cloud optimised geotiffs, so only the blocks under
the window are read, over http range requests. no resampling here, that is lane 1c.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import rasterio

from site2sim.fetch import FetchError, Record, Source, file_entry
from site2sim.fetch.raster import WindowRead, read_window, write_geotiff
from site2sim.fetch.tuning import (
    CANOPY_TALL_M,
    CHM_BASE,
    CHM_ZOOM,
    HTTP_BACKOFF_S,
    HTTP_TIMEOUT_S,
    HTTP_TRIES,
    MERC_MAX_LAT,
    USER_AGENT,
)
from site2sim.request import Request, geo_bounds, site_hash

NAME = "meta_chm_v2"
VERSION = 1
SLOT = "canopy"
OUT_NAME = "canopy.tif"

# the terms, as read on 2026-11-27 (see the lane note, canopy)
LICENSE = "CC BY 4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
REGISTRY_URL = "https://registry.opendata.aws/dataforgood-fb-forestsv2/"
CREDIT = (
    "Meta and World Resources Institute (WRI) - 2026. Version 2 High Resolution Canopy Height Maps "
    "(CHMv2). Source imagery for CHM (c) 2016 Vantor. Licensed CC BY 4.0, changes: window cut, nothing else"
)
ACCURACY = "not stated on the registry page, the paper says it underestimates the upper tail of canopy height"
UNITS = "metre, whole numbers"


@dataclass(frozen=True)
class QuadTile:
    x: int
    y: int
    key: str


def tile_xy(lat: float, lon: float, zoom: int = CHM_ZOOM) -> tuple[int, int]:
    """the web mercator tile column and row (row 0 at the north) that holds a point."""
    if not -MERC_MAX_LAT <= lat <= MERC_MAX_LAT:
        raise FetchError(f"latitude {lat} is outside web mercator, no tile there")
    n = 1 << zoom
    x = math.floor((lon + 180.0) / 360.0 * n)
    y = math.floor((1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n)
    # a point exactly on the far edge belongs to the last tile
    return min(max(x, 0), n - 1), min(max(y, 0), n - 1)


def quadkey(x: int, y: int, zoom: int = CHM_ZOOM) -> str:
    """interleave the bits of x and y, most significant first, one base 4 digit per level."""
    digits = []
    for i in range(zoom, 0, -1):
        bit = 1 << (i - 1)
        digits.append(str((1 if x & bit else 0) + (2 if y & bit else 0)))
    return "".join(digits)


def tiles_for_bounds(bounds: tuple[float, float, float, float]) -> list[QuadTile]:
    """every tile the lon/lat box touches, sorted by key. a box can touch one, two or four."""
    lon0, lat0, lon1, lat1 = bounds
    x0, y1 = tile_xy(lat0, lon0)  # south west corner has the largest row
    x1, y0 = tile_xy(lat1, lon1)
    tiles = [QuadTile(x, y, quadkey(x, y)) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]
    return sorted(tiles, key=lambda t: t.key)


def tile_url(key: str) -> str:
    return f"{CHM_BASE}/chm/{key}.tif"


def metadata_url(key: str) -> str:
    return f"{CHM_BASE}/metadata/{key}.geojson"


def tile_path(url: str) -> str:
    # remote tiles go through gdal's http reader, a local path (tests) is opened as it is
    return "/vsicurl/" + url if url.startswith(("http://", "https://")) else url


def gdal_env() -> dict:
    return {
        "GDAL_HTTP_USERAGENT": USER_AGENT,
        "GDAL_HTTP_TIMEOUT": str(int(HTTP_TIMEOUT_S)),
        "GDAL_HTTP_MAX_RETRY": str(HTTP_TRIES - 1),
        "GDAL_HTTP_RETRY_DELAY": str(HTTP_BACKOFF_S),
        "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
        "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
    }


def stats(w: WindowRead) -> dict:
    d = w.data
    return {
        "min_m": int(d.min()),
        "max_m": int(d.max()),
        "mean_m": float(d.mean()),
        "share_above_tall": float((d > CANOPY_TALL_M).mean()),
        "tall_m": CANOPY_TALL_M,
        # 255 is the top of uint8. whether it means a cap or no data is not confirmed, so count it
        "cells_at_255": int((d == 255).sum()),
        "block_bytes_read": w.block_bytes,
    }


def build(req: Request, urls: list[str], out_dir: Path) -> Record:
    """read the window from the tiles at these addresses and write it. no network beyond the reads."""
    try:
        with rasterio.Env(**gdal_env()):
            w = read_window([tile_path(u) for u in urls], req.frame, req.fetch_half_m, centre=req.centre_m)
    except rasterio.errors.RasterioError as e:
        raise FetchError(f"tile read failed, a tile may not exist: {e}") from e
    if w.data.dtype != "uint8":
        raise FetchError(f"expected uint8 canopy heights, the tiles are {w.data.dtype}")
    if w.empty.any():
        raise FetchError(f"window has a hole: {int(w.empty.sum())} of {w.data.size} cells no tile covers")
    path = Path(out_dir) / OUT_NAME
    write_geotiff(path, w)
    h, wd = w.data.shape
    tr = w.transform
    return Record(
        slot=SLOT,
        module=NAME,
        module_version=VERSION,
        site_sha256=site_hash(req),
        site_id=req.site_id,
        files=[file_entry(path, w.data)],
        source=Source(
            name="Meta and WRI Canopy Height Maps v2 (CHMv2)",
            address=list(urls),
            release="2026, per-pixel imagery dates are in the metadata geojson of each tile",
            license=LICENSE,
            license_url=LICENSE_URL,
            credit=CREDIT,
            accuracy=ACCURACY,
        ),
        native={
            "crs": w.crs.to_string(),
            "crs_wkt": w.crs.to_wkt(),
            "bounds": [tr.c, tr.f + tr.e * h, tr.c + tr.a * wd, tr.f],
            "pixel_size": [tr.a, -tr.e],
            "width": wd,
            "height": h,
            "transform": list(tr)[:6],
            "nodata": w.nodata,
            "units": UNITS,
        },
        vertical_datum=None,
        extra={
            "registry": REGISTRY_URL,
            "metadata": [metadata_url(u.rsplit("/", 1)[-1].removesuffix(".tif")) for u in urls],
            "fetch_half_m": req.fetch_half_m,
            "stats": stats(w),
            "units_from": "paper arXiv 2603.06382, data record: integer meters. not stored in the tile",
            "nodata_note": "no tag in the tile. the paper says clouds carry a no data value, no number given",
            "imagery_dates": "not read, the per-tile geojson is megabytes of polygons",
        },
    )


def fetch(req: Request, out_dir: Path) -> Record:
    tiles = tiles_for_bounds(geo_bounds(req.frame, req.fetch_half_m, centre=req.centre_m))
    return build(req, [tile_url(t.key) for t in tiles], out_dir)
