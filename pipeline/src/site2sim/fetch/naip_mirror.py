"""4-band aerial imagery from the original naip tiles, on microsoft's planetary computer.

the same flights and pixel grid as naip_usgs, for when that service is down or slow. the tiles are cloud
optimised geotiffs, so only the blocks under the window are read. bands are red, green, blue, nir.
"""

from __future__ import annotations

import urllib.parse
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window

from site2sim.fetch import FetchError, Record, Source, file_entry
from site2sim.fetch import imageserver as isv
from site2sim.fetch.download import get_json
from site2sim.fetch.raster import PixelWindow, grid_offset, native_bounds, overlap, pixel_window
from site2sim.fetch.tuning import HTTP_BACKOFF_S, HTTP_TIMEOUT_S, HTTP_TRIES, NAIP_MIRROR_READS, USER_AGENT
from site2sim.request import Request, geo_bounds, site_hash

NAME = "naip_mirror"
VERSION = 1
SLOT = "imagery"
OUT_NAME = "imagery.tif"

API = "https://planetarycomputer.microsoft.com/api"
COLLECTION = "naip"
# a free key without an account that runs out after a while. it never goes in the record
TOKEN_URL = f"{API}/sas/v1/token/{COLLECTION}"
MAX_ITEMS = 100
BANDS = 4
BAND_NAMES = ["red", "green", "blue", "nir"]

# the terms, as read on 2026-12-29. the mirror's own listing names the usda as the licensor and no terms
LICENSE = "public domain (U.S. government imagery), credit to the USDA Farm Service Agency is asked"
LICENSE_URL = "https://registry.opendata.aws/naip/"
CREDIT = "NAIP imagery of the USDA Farm Service Agency, hosted by the Microsoft Planetary Computer"
ACCURACY = "not stated by the catalogue, which gives the pixel size and acquisition date of each tile only"


@dataclass(frozen=True)
class Tile:
    name: str
    url: str
    year: int
    acquired: str
    pixel_m: float


def query_url(bounds: tuple[float, float, float, float]) -> str:
    q = {"collections": COLLECTION, "bbox": ",".join(f"{v:.6f}" for v in bounds), "limit": str(MAX_ITEMS)}
    return f"{API}/stac/v1/search?" + urllib.parse.urlencode(q)


def parse_tiles(reply: dict) -> list[Tile]:
    """every tile in a catalogue reply, sorted by name so the order never changes. none fails."""
    if not isinstance(reply, dict) or "features" not in reply:
        raise FetchError(f"naip catalogue reply has no features: {str(reply)[:200]}")
    if any(link.get("rel") == "next" for link in reply.get("links", [])):
        raise FetchError("naip catalogue lists more than one page of tiles, the site is too big")
    try:
        tiles = [
            Tile(
                name=f["id"],
                url=f["assets"]["image"]["href"],
                year=int(f["properties"]["naip:year"]),
                acquired=f["properties"]["datetime"][:10],
                pixel_m=float(f["properties"]["gsd"]),
            )
            for f in reply["features"]
        ]
    except (KeyError, TypeError, ValueError) as e:
        raise FetchError(f"a naip catalogue entry is missing {e}") from e
    if not tiles:
        raise FetchError("no naip imagery covers this site")
    return sorted(tiles, key=lambda t: t.name)


def pick_flight(tiles: list[Tile]) -> list[Tile]:
    """the tiles of one year: the finest pixels first, then the newest. years are never mixed."""
    best = min(tiles, key=lambda t: (t.pixel_m, -t.year))
    return [t for t in tiles if (t.pixel_m, t.year) == (best.pixel_m, best.year)]


def gdal_env() -> dict:
    return {
        "GDAL_HTTP_USERAGENT": USER_AGENT,
        "GDAL_HTTP_TIMEOUT": str(int(HTTP_TIMEOUT_S)),
        "GDAL_HTTP_MAX_RETRY": str(HTTP_TRIES - 1),
        "GDAL_HTTP_RETRY_DELAY": str(HTTP_BACKOFF_S),
        "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
    }


def strips(src: Window, block_rows: int) -> list[Window]:
    """cut a window into strips along the tile's own block rows, so no block is fetched twice."""
    top, end = int(src.row_off), int(src.row_off + src.height)
    cuts = [top, *range((top // block_rows + 1) * block_rows, end, block_rows), end]
    return [Window(src.col_off, a, src.width, b - a) for a, b in zip(cuts, cuts[1:], strict=False)]


def read_strips(path: str, src: Window, block_rows: int) -> np.ndarray:
    """the window's pixels, several strips at a time. each opens its own dataset, one is not safe to share."""

    def read(part: Window) -> np.ndarray:
        with rasterio.Env(**gdal_env()), rasterio.open(path) as ds:
            return ds.read(window=part)

    with ThreadPoolExecutor(max_workers=NAIP_MIRROR_READS) as pool:
        return np.concatenate(list(pool.map(read, strips(src, block_rows))), axis=1)


def read_tiles(req: Request, paths: list[str]) -> tuple[np.ndarray, int, rasterio.Affine, PixelWindow]:
    """the native pixels under the window, (bands, rows, cols), with the grid's epsg code, the first tile's
    grid and the window on it. where tiles overlap the first one wins."""
    data = None
    for path in paths:
        with rasterio.open(path) as ds:
            if ds.count != BANDS or ds.dtypes[0] != "uint8":
                raise FetchError(f"a tile is {ds.count} bands of {ds.dtypes[0]}, expected {BANDS} of uint8")
            if data is None:
                grid, epsg = ds.transform, ds.crs.to_epsg()
                win = pixel_window(grid, native_bounds(req.frame, req.fetch_half_m, ds.crs,
                                                       centre=req.centre_m))
                data = np.zeros((BANDS, win.height, win.width), dtype="uint8")
                empty = np.ones((win.height, win.width), dtype=bool)
            elif ds.crs.to_epsg() != epsg:
                raise FetchError(f"tiles are in different projections (epsg {epsg}, {ds.crs.to_epsg()})")
            hit = overlap(win, grid_offset(grid, ds.transform), ds.shape)
            if hit is None:
                continue
            src, (rows, cols) = hit
            vals = read_strips(path, src, ds.block_shapes[0][0])
            # a tile's blank border is 0 in all four bands
            take = empty[rows, cols] & (vals != 0).any(axis=0)
            data[:, rows, cols][:, take] = vals[:, take]
            empty[rows, cols] &= ~take
    if empty.any():
        raise FetchError(f"window has {int(empty.sum())} of {empty.size} blank cells, nothing written")
    return data, epsg, grid, win


def build(req: Request, tiles: list[Tile], out_dir: Path, sign: Callable[[str], str] = str) -> Record:
    try:
        with rasterio.Env(**gdal_env()):
            data, epsg, grid, win = read_tiles(req, [sign(t.url) for t in tiles])
    except rasterio.errors.RasterioError as e:
        # gdal repeats the address it was given, key and all
        raise FetchError(f"tile read failed: {str(e).split('?')[0]}") from None
    path = Path(out_dir) / OUT_NAME
    isv.write_raster(path, data, epsg, isv.window_transform(grid, win))
    return Record(
        slot=SLOT,
        module=NAME,
        module_version=VERSION,
        site_sha256=site_hash(req),
        site_id=req.site_id,
        files=[file_entry(path, data)],
        source=Source(
            name="USDA NAIP imagery, Planetary Computer copy",
            address=[t.url for t in tiles],
            release=", ".join(sorted({t.acquired for t in tiles})),
            license=LICENSE,
            license_url=LICENSE_URL,
            credit=CREDIT,
            accuracy=ACCURACY,
        ),
        native=isv.native_dict(epsg, grid, win, data, None, "metre"),
        vertical_datum=None,
        extra={
            "year": tiles[0].year,
            "native_pixel_size_m": tiles[0].pixel_m,
            "items": [asdict(t) for t in tiles],
            "bands": BAND_NAMES,
            "blank_rule": "a cell with all four bands 0 is a tile's blank border, none are present",
            "fetch_half_m": req.fetch_half_m,
            "band_means": [float(np.mean(b)) for b in data],
        },
    )


def fetch(req: Request, out_dir: Path) -> Record:
    url = query_url(geo_bounds(req.frame, req.fetch_half_m, centre=req.centre_m))
    tiles = pick_flight(parse_tiles(get_json(url)))
    token = get_json(TOKEN_URL)["token"]
    rec = build(req, tiles, out_dir, sign=lambda u: f"{u}?{token}")
    rec.source.address.insert(0, url)
    return rec
