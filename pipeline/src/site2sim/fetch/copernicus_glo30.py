"""reference elevation from copernicus glo-30: the open 30 m global surface model, window read.

the build never uses it. only rung v1 compares the package's heights with it. float32, epsg:4326,
1 arc second, heights above egm2008, a surface model (treetops and roofs are in it). tiles are
cloud optimised geotiffs, one per 1 degree cell, so only the blocks under the window are read.

the record also keeps the geoid heights at the site centre from the proj grids, so v1 can say how
far the reference's datum sits from the package's without a network.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window

from site2sim.fetch import FetchError, Record, Source, file_entry
from site2sim.fetch.raster import WindowRead, read_window, write_geotiff
from site2sim.fetch.tuning import (
    GEOID_GRIDS,
    GLO30_BASE,
    GLO30_MAX_TILES,
    HTTP_BACKOFF_S,
    HTTP_TIMEOUT_S,
    HTTP_TRIES,
    USER_AGENT,
)
from site2sim.request import Request, geo_bounds, site_hash

NAME = "copernicus_glo30"
VERSION = 1
SLOT = "ref_elevation"
OUT_NAME = "ref_elevation.tif"

# the terms, as read on 2026-11-27 on the copernicus data space cop-dem page and the aws registry page.
# the page states "the GLO-30 and GLO-90 datasets are available worldwide with a free license", and the
# notice below is the one it asks for where the data have been adapted or modified (a window cut)
LICENSE = "Copernicus DEM licence, GLO-30 free worldwide"
LICENSE_URL = (
    "https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/"
    "collections-description/COP-DEM"
)
REGISTRY_URL = "https://registry.opendata.aws/copernicus-dem/"
CREDIT = (
    "produced using Copernicus WorldDEM-30 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH "
    "2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved"
)
ACCURACY = "absolute vertical accuracy under 4 m (90% linear error), as the cop-dem page states"
DATUM = "EGM2008"


def tile_name(lat_floor: int, lon_floor: int) -> str:
    """the tile of the 1 degree cell whose south-west corner is (lat_floor, lon_floor)."""
    ns = "N" if lat_floor >= 0 else "S"
    ew = "E" if lon_floor >= 0 else "W"
    return f"Copernicus_DSM_COG_10_{ns}{abs(lat_floor):02d}_00_{ew}{abs(lon_floor):03d}_00_DEM"


def tiles_for_bounds(bounds: tuple[float, float, float, float]) -> list[str]:
    """every tile the lon/lat box touches, sorted by name so the order never changes."""
    lon0, lat0, lon1, lat1 = bounds
    # a box ending exactly on a degree line does not reach into the next cell
    lats = range(math.floor(lat0), math.ceil(lat1))
    lons = range(math.floor(lon0), math.ceil(lon1))
    names = sorted(tile_name(a, o) for a in lats for o in lons)
    if not names or len(names) > GLO30_MAX_TILES:
        raise FetchError(f"the window touches {len(names)} tiles, the site is too big or empty")
    return names


def tile_url(name: str) -> str:
    return f"{GLO30_BASE}/{name}/{name}.tif"


def tile_path(url: str) -> str:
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


def bilinear(v: np.ndarray, fx: float, fy: float) -> float:
    """the value at (fx, fy) inside a 2 x 2 block of grid points, 0..1 each way, rows going down."""
    top = v[0, 0] * (1 - fx) + v[0, 1] * fx
    bottom = v[1, 0] * (1 - fx) + v[1, 1] * fx
    return float(top * (1 - fy) + bottom * fy)


def grid_value(path: str, lon: float, lat: float) -> dict:
    """a geoid grid's value at a point, bilinear between its 4 nearest grid points, with its own tags.

    the grids are pixel-is-point, so gdal's transform already puts each value at its pixel's centre.
    a grid whose longitudes run 0..360 takes lon + 360.
    """
    with rasterio.open(tile_path(path)) as ds:
        tr = ds.transform
        if lon < tr.c:
            lon += 360.0
        # position in pixel-centre units
        x = (lon - tr.c) / tr.a - 0.5
        y = (lat - tr.f) / tr.e - 0.5
        c, r = math.floor(x), math.floor(y)
        if not (0 <= c < ds.width - 1 and 0 <= r < ds.height - 1):
            raise FetchError(f"{path} does not cover {lat:.4f}, {lon:.4f}")
        v = ds.read(1, window=Window(c, r, 2, 2)).astype(np.float64)
        tags = ds.tags()
    if not np.isfinite(v).all():
        raise FetchError(f"{path} has no value near {lat:.4f}, {lon:.4f}")
    return {
        "geoid_m": bilinear(v, x - c, y - r),
        "grid": path,
        "description": tags.get("TIFFTAG_IMAGEDESCRIPTION", ""),
        "terms": tags.get("TIFFTAG_COPYRIGHT", ""),
    }


def geoid_heights(lat: float, lon: float, grids: dict[str, str]) -> dict:
    """datum name -> the geoid height above its ellipsoid at the point. a grid that does not reach the
    point (geoid18 outside the us) is recorded with the reason, not as a number."""
    out = {}
    for datum, path in sorted(grids.items()):
        try:
            out[datum] = grid_value(path, lon, lat)
        except (FetchError, rasterio.errors.RasterioError) as e:
            out[datum] = {"geoid_m": None, "grid": path, "reason": str(e)}
    return out


def stats(w: WindowRead) -> dict:
    valid = w.data[~w.empty]
    return {
        "min_m": float(valid.min()) if valid.size else None,
        "max_m": float(valid.max()) if valid.size else None,
        "empty_cells": int(w.empty.sum()),
        "block_bytes_read": w.block_bytes,
    }


def build(req: Request, urls: list[str], out_dir: Path, grids: dict[str, str] | None = None) -> Record:
    """read the window from the tiles at these addresses, sample the geoid grids, write the window."""
    grids = GEOID_GRIDS if grids is None else grids
    try:
        with rasterio.Env(**gdal_env()):
            w = read_window([tile_path(u) for u in urls], req.frame, req.fetch_half_m, centre=req.centre_m)
            geoid = geoid_heights(req.site_frame.lat0, req.site_frame.lon0, grids)
    except rasterio.errors.RasterioError as e:
        raise FetchError(f"tile read failed, an ocean cell has no tile: {e}") from e
    if w.data.dtype != "float32":
        raise FetchError(f"expected float32 heights, the tiles are {w.data.dtype}")
    st = stats(w)
    if st["empty_cells"]:
        raise FetchError(f"window has a hole: {st['empty_cells']} of {w.data.size} cells have no value")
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
            name="Copernicus DEM GLO-30",
            address=list(urls),
            release="not stated per tile. the notice names (c) DLR 2010-2014 and (c) Airbus 2014-2018",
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
            "units": "metre",
        },
        vertical_datum=DATUM,
        extra={
            "role": "reference: only checks read it, the build never does",
            "surface": "a surface model, treetops and roofs included",
            "registry": REGISTRY_URL,
            "fetch_half_m": req.fetch_half_m,
            "stats": st,
            "geoid_at_centre": geoid,
            "geoid_note": "each grid's value is the geoid height above its own ellipsoid. nad83 and wgs 84 "
                          "are taken as one ellipsoid here, as the build's zero shift does",
        },
    )


def fetch(req: Request, out_dir: Path) -> Record:
    names = tiles_for_bounds(geo_bounds(req.frame, req.fetch_half_m, centre=req.centre_m))
    return build(req, [tile_url(n) for n in names], out_dir)
