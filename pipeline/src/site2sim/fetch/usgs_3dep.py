"""elevation from the usgs 3dep 1 m dem: find the tiles with the national map api, read the window.

bare earth, metres, nad83 utm per project. tiles are cloud optimised geotiffs, so only the
blocks under the window are read, over http range requests.
"""

from __future__ import annotations

import urllib.parse
from dataclasses import dataclass
from pathlib import Path

import rasterio

from site2sim.fetch import FetchError, Record, Source, file_entry
from site2sim.fetch.download import get_json
from site2sim.fetch.raster import WindowRead, read_window, write_geotiff
from site2sim.fetch.tuning import HTTP_BACKOFF_S, HTTP_TIMEOUT_S, HTTP_TRIES, USER_AGENT
from site2sim.request import Request, geo_bounds, site_hash

NAME = "usgs_3dep"
VERSION = 1
SLOT = "elevation"
OUT_NAME = "elevation.tif"

API = "https://tnmaccess.nationalmap.gov/api/v1/products"
DATASET = "Digital Elevation Model (DEM) 1 meter"
MAX_ITEMS = 50

# the terms, as read on 2026-11-27 (see the lane note, result of step 1)
LICENSE = "public domain"
LICENSE_URL = "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits"
CREDIT = "U.S. Geological Survey, 3D Elevation Program (3DEP) 1 m DEM"
ACCURACY = (
    "not stated in the tile metadata, which points to the original project metadata and reports"
)
# the tile itself has no vertical crs. the datum is checked per tile in the item text
DATUM_TEXT = "North American Vertical Datum of 1988"
DATUM = "NAVD88"


@dataclass(frozen=True)
class Tile:
    title: str
    url: str
    published: str
    bytes: int
    metadata: str


def query_url(bounds: tuple[float, float, float, float]) -> str:
    q = {
        "datasets": DATASET,
        "bbox": ",".join(f"{v:.6f}" for v in bounds),
        "max": str(MAX_ITEMS),
        "outputFormat": "JSON",
    }
    return API + "?" + urllib.parse.urlencode(q, quote_via=urllib.parse.quote)


def parse_tiles(reply: dict) -> list[Tile]:
    """the tiles in a national map reply, sorted by address so the order never changes. none fails."""
    if not isinstance(reply, dict) or "items" not in reply:
        raise FetchError(f"national map reply has no items: {str(reply)[:200]}")
    if reply.get("errors"):
        raise FetchError(f"national map reply has errors: {reply['errors']}")
    items = reply["items"]
    if len(items) >= MAX_ITEMS or reply.get("total", 0) > len(items):
        raise FetchError(f"{reply.get('total')} tiles match, more than one page, the site is too big")
    tiles = []
    for it in items:
        url = it.get("downloadURL") or ""
        if not url.lower().endswith(".tif"):
            raise FetchError(f"tile {it.get('title')!r} has no geotiff address")
        text = (it.get("body") or "") + (it.get("moreInfo") or "")
        if DATUM_TEXT not in text:
            raise FetchError(f"tile {it.get('title')!r} does not state its vertical datum as {DATUM}")
        tiles.append(
            Tile(
                title=it.get("title", ""),
                url=url,
                published=it.get("publicationDate", ""),
                bytes=int(it.get("sizeInBytes") or 0),
                metadata=it.get("metaUrl", ""),
            )
        )
    if not tiles:
        raise FetchError("no 3dep 1 m tile covers this site")
    return sorted(tiles, key=lambda t: t.url)


def tile_path(url: str) -> str:
    # remote tiles go through gdal's http reader, a local path (tests) is opened as it is
    return "/vsicurl/" + url if url.startswith(("http://", "https://")) else url


def gdal_env() -> dict:
    return {
        "GDAL_HTTP_USERAGENT": USER_AGENT,
        "GDAL_HTTP_TIMEOUT": str(int(HTTP_TIMEOUT_S)),
        "GDAL_HTTP_MAX_RETRY": str(HTTP_TRIES - 1),
        "GDAL_HTTP_RETRY_DELAY": str(HTTP_BACKOFF_S),
        # do not list the bucket folder looking for side files, there are thousands
        "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
        "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
    }


def stats(w: WindowRead) -> dict:
    n_empty = int(w.empty.sum())
    valid = w.data[~w.empty]
    return {
        "min_m": float(valid.min()) if valid.size else None,
        "max_m": float(valid.max()) if valid.size else None,
        "empty_cells": n_empty,
        "block_bytes_read": w.block_bytes,
    }


def build(req: Request, tiles: list[Tile], out_dir: Path) -> Record:
    """read the window from the tiles, check it, write it. no network here beyond the tile reads."""
    try:
        with rasterio.Env(**gdal_env()):
            w = read_window([tile_path(t.url) for t in tiles], req.frame, req.fetch_half_m,
                            centre=req.centre_m)
    except rasterio.errors.RasterioError as e:
        raise FetchError(f"tile read failed: {e}") from e
    st = stats(w)
    if st["empty_cells"]:
        raise FetchError(
            f"window has a hole: {st['empty_cells']} of {w.data.size} cells have no value, nothing written"
        )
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
            name="USGS 3DEP 1 m DEM",
            address=[t.url for t in tiles],
            release=", ".join(sorted({t.published for t in tiles})),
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
            "tiles": [{"title": t.title, "metadata": t.metadata, "bytes": t.bytes} for t in tiles],
            "fetch_half_m": req.fetch_half_m,
            "stats": st,
            "datum_from": "national map item text of every tile",
        },
    )


def fetch(req: Request, out_dir: Path) -> Record:
    bounds = geo_bounds(req.frame, req.fetch_half_m, centre=req.centre_m)
    tiles = parse_tiles(get_json(query_url(bounds)))
    rec = build(req, tiles, out_dir)
    rec.source.address.insert(0, query_url(bounds))
    return rec
