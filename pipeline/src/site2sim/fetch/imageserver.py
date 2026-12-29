"""shared helper for the arcgis image services: describe, plan the window, export in chunks, stitch.

the grid rules and the chunk plan are pure. the server resamples whatever it is asked for, so we ask
for the source's own grid with nearest neighbour and check that what came back sits where we asked.
"""

from __future__ import annotations

import json
import math
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.transform import Affine

from site2sim.fetch import FetchError
from site2sim.fetch.download import get_bytes, get_json  # noqa: F401 - modules call isv.get_json so tests swap one place
from site2sim.fetch.raster import PixelWindow, native_bounds, pixel_window
from site2sim.fetch.tuning import (
    EXPORT_ALIGN_TOL_PX,
    EXPORT_CHUNK_CAP_PX,
    EXPORT_INTERPOLATION,
    EXPORT_WORKERS,
    GRID_DECIMALS,
    OUT_BLOCK,
    OUT_COMPRESS,
    OUT_PREDICTOR_INT,
)

# arcgis pixel type names and the numpy types they mean
PIXEL_TYPES = {"U8": "uint8", "S8": "int8", "U16": "uint16", "S16": "int16", "U32": "uint32", "S32": "int32"}
# arcgis writes web mercator as 102100 or 102113, both are epsg 3857
WKID_ALIASES = {102100: 3857, 102113: 3857}


@dataclass(frozen=True)
class ServiceInfo:
    """what an image service says about itself (or about one item of its mosaic)."""

    name: str
    epsg: int
    extent: tuple[float, float, float, float]  # xmin, ymin, xmax, ymax in the service's projection
    origin: tuple[float, float]  # x of the left edge, y of the top edge of the grid
    pixel_size: tuple[float, float]
    band_count: int
    pixel_type: str  # arcgis name, as in PIXEL_TYPES
    max_width: int | None
    max_height: int | None
    nodata: float | None
    copyright: str


def _r(v: float) -> float:
    return round(float(v), GRID_DECIMALS)


def epsg_of(sr: dict) -> int:
    """the epsg code of an arcgis spatial reference, preferring the latest well known id."""
    if not isinstance(sr, dict):
        raise FetchError(f"no spatial reference in the service reply: {sr!r}")
    wkid = sr.get("latestWkid") or sr.get("wkid")
    if not wkid:
        raise FetchError(f"spatial reference has no well known id (a wkt only?): {str(sr)[:120]}")
    return WKID_ALIASES.get(int(wkid), int(wkid))


def _check_reply(reply, what: str) -> dict:
    if not isinstance(reply, dict):
        raise FetchError(f"{what} reply is not an object")
    if "error" in reply:
        raise FetchError(f"{what} reply is an error: {reply['error']}")
    return reply


def parse_service(reply: dict) -> ServiceInfo:
    """read the service description. the grid starts at the extent's left and top edge."""
    r = _check_reply(reply, "service description")
    try:
        ext = r["extent"]
        xmin, ymin, xmax, ymax = (_r(ext[k]) for k in ("xmin", "ymin", "xmax", "ymax"))
        nodata = r.get("noDataValue")
        if nodata is None and r.get("noDataValues"):
            nodata = r["noDataValues"][0]
        return ServiceInfo(
            name=r["name"],
            epsg=epsg_of(r.get("spatialReference") or ext.get("spatialReference")),
            extent=(xmin, ymin, xmax, ymax),
            origin=(xmin, ymax),
            pixel_size=(_r(r["pixelSizeX"]), _r(r["pixelSizeY"])),
            band_count=int(r["bandCount"]),
            pixel_type=str(r["pixelType"]),
            max_width=int(r["maxImageWidth"]) if r.get("maxImageWidth") else None,
            max_height=int(r["maxImageHeight"]) if r.get("maxImageHeight") else None,
            nodata=None if nodata is None else float(nodata),
            copyright=str(r.get("copyrightText") or ""),
        )
    except (KeyError, TypeError, ValueError) as e:
        raise FetchError(f"service description is missing {e}: {str(reply)[:160]}") from e


def parse_item_info(reply: dict, name: str) -> ServiceInfo:
    """one mosaic item's own grid, from its /info reply. its origin is the top left corner."""
    r = _check_reply(reply, f"item {name} info")
    try:
        ext = r["extent"]
        o = r["origin"]
        return ServiceInfo(
            name=name,
            epsg=epsg_of(o["spatialReference"]),
            extent=tuple(_r(ext[k]) for k in ("xmin", "ymin", "xmax", "ymax")),
            origin=(_r(o["x"]), _r(o["y"])),
            pixel_size=(_r(r["pixelSizeX"]), _r(r["pixelSizeY"])),
            band_count=int(r["bandCount"]),
            pixel_type=str(r["pixelType"]),
            max_width=None,
            max_height=None,
            nodata=None,
            copyright="",
        )
    except (KeyError, TypeError, ValueError) as e:
        raise FetchError(f"item {name} info is missing {e}") from e


def grid_of(info: ServiceInfo) -> Affine:
    px, py = info.pixel_size
    return Affine(px, 0.0, info.origin[0], 0.0, -py, info.origin[1])


def same_lattice(a: Affine, b: Affine) -> bool:
    """true if two grids have the same pixel size and every pixel of one is a pixel of the other."""
    if not (math.isclose(a.a, b.a, rel_tol=1e-9) and math.isclose(a.e, b.e, rel_tol=1e-9)):
        return False
    dc, dr = (b.c - a.c) / a.a, (b.f - a.f) / a.e
    return abs(dc - round(dc)) < EXPORT_ALIGN_TOL_PX and abs(dr - round(dr)) < EXPORT_ALIGN_TOL_PX


def window_bounds(grid: Affine, win: PixelWindow) -> tuple[float, float, float, float]:
    """(xmin, ymin, xmax, ymax) of a pixel window on a grid."""
    return (
        grid.c + win.col * grid.a,
        grid.f + (win.row + win.height) * grid.e,
        grid.c + (win.col + win.width) * grid.a,
        grid.f + win.row * grid.e,
    )


def check_inside(grid: Affine, win: PixelWindow, extents: list[tuple[float, float, float, float]]) -> None:
    """the window must lie inside the bounding box of the extents, to within a thousandth of a pixel."""
    x0, y0, x1, y1 = window_bounds(grid, win)
    ex0 = min(e[0] for e in extents)
    ey0 = min(e[1] for e in extents)
    ex1 = max(e[2] for e in extents)
    ey1 = max(e[3] for e in extents)
    tx, ty = EXPORT_ALIGN_TOL_PX * grid.a, EXPORT_ALIGN_TOL_PX * -grid.e
    if x0 < ex0 - tx or x1 > ex1 + tx or y0 < ey0 - ty or y1 > ey1 + ty:
        raise FetchError(
            f"the window ({x0:.2f}, {y0:.2f}, {x1:.2f}, {y1:.2f}) is not inside the service's "
            f"extent ({ex0:.2f}, {ey0:.2f}, {ex1:.2f}, {ey1:.2f}), no cover here"
        )


def window_on_grid(grid: Affine, frame, half_m: float, epsg: int,
                   centre: tuple[float, float] = (0.0, 0.0)) -> PixelWindow:
    """the whole native pixels of the grid that cover the site square plus margin."""
    return pixel_window(grid, native_bounds(frame, half_m, CRS.from_epsg(epsg), centre=centre))


def _split(n: int, max_px: int) -> list[int]:
    """n pixels in the fewest pieces of at most max_px, as equal as whole pixels allow."""
    k = math.ceil(n / max_px)
    q, rem = divmod(n, k)
    return [q + 1] * rem + [q] * (k - rem)


def plan_chunks(win: PixelWindow, max_w: int, max_h: int) -> list[PixelWindow]:
    """cut the window into export-sized pieces, row by row. the pieces tile it exactly."""
    out = []
    row = win.row
    for h in _split(win.height, max_h):
        col = win.col
        for w in _split(win.width, max_w):
            out.append(PixelWindow(col, row, w, h))
            col += w
        row += h
    return out


def chunk_limit(info: ServiceInfo) -> tuple[int, int]:
    return (
        min(info.max_width or EXPORT_CHUNK_CAP_PX, EXPORT_CHUNK_CAP_PX),
        min(info.max_height or EXPORT_CHUNK_CAP_PX, EXPORT_CHUNK_CAP_PX),
    )


def export_url(
    service: str,
    bounds: tuple[float, float, float, float],
    size: tuple[int, int],
    epsg: int,
    pixel_type: str,
    extra: dict | None = None,
) -> str:
    q = {
        "bbox": ",".join(f"{v:.6f}" for v in bounds),
        "bboxSR": str(epsg),
        "imageSR": str(epsg),
        "size": f"{size[0]},{size[1]}",
        "format": "tiff",
        "pixelType": pixel_type,
        "interpolation": EXPORT_INTERPOLATION,
        "f": "image",
    }
    q.update(extra or {})
    return f"{service}/exportImage?" + urllib.parse.urlencode(q)


def read_export(body: bytes, bands: int, dtype: str, shape: tuple[int, int]) -> np.ndarray:
    """the pixels of one export reply, checked. an error reply (json with status 200) is loud."""
    if not body:
        raise FetchError("export reply is empty")
    if body[:1] in (b"{", b"<"):
        raise FetchError(f"export error reply: {body[:300]!r}")
    try:
        with rasterio.MemoryFile(body) as mem, mem.open() as ds:
            a = ds.read()
    except rasterio.errors.RasterioError as e:
        raise FetchError(f"export reply is not a readable image: {e}") from e
    if a.size == 0:
        raise FetchError("export reply is an empty image")
    if a.dtype != np.dtype(dtype) or a.shape != (bands, *shape):
        raise FetchError(
            f"export reply is {a.dtype} {a.shape}, asked for {dtype} {(bands, *shape)}, "
            "the service changed the request"
        )
    return a


def export_window(
    service: str,
    info: ServiceInfo,
    grid: Affine,
    win: PixelWindow,
    *,
    bands: int,
    pixel_type: str,
    extra: dict | None = None,
    max_px: tuple[int, int] | None = None,
) -> tuple[np.ndarray, list[PixelWindow]]:
    """export the window in chunks, a few at once, and stitch them into one (bands, rows, cols) array.
    one chunk that fails for good fails the window, and the chunks not asked for yet are dropped."""
    if pixel_type not in PIXEL_TYPES:
        raise FetchError(f"unknown pixel type {pixel_type!r}")
    dtype = PIXEL_TYPES[pixel_type]
    chunks = plan_chunks(win, *(max_px or chunk_limit(info)))
    out = np.zeros((bands, win.height, win.width), dtype=dtype)

    def export(ch: PixelWindow) -> np.ndarray:
        url = export_url(
            service, window_bounds(grid, ch), (ch.width, ch.height), info.epsg, pixel_type, extra
        )
        return read_export(get_bytes(url), bands, dtype, (ch.height, ch.width))

    with ThreadPoolExecutor(max_workers=EXPORT_WORKERS) as pool:
        # map hands the pieces back in the plan's order, whichever arrives first
        for ch, a in zip(chunks, pool.map(export, chunks), strict=True):
            r0, c0 = ch.row - win.row, ch.col - win.col
            out[:, r0 : r0 + ch.height, c0 : c0 + ch.width] = a
    return out, chunks


def window_transform(grid: Affine, win: PixelWindow) -> Affine:
    return grid @ Affine.translation(win.col, win.row)


def native_dict(epsg: int, grid: Affine, win: PixelWindow, data: np.ndarray, nodata, units: str) -> dict:
    tr = window_transform(grid, win)
    crs = CRS.from_epsg(epsg)
    return {
        "crs": crs.to_string(),
        "crs_wkt": crs.to_wkt(),
        "bounds": list(window_bounds(grid, win)),
        "pixel_size": [tr.a, -tr.e],
        "width": win.width,
        "height": win.height,
        "transform": list(tr)[:6],
        "nodata": nodata,
        "units": units,
        "dtype": str(data.dtype),
        "bands": int(data.shape[0]),
    }


def asked_dict(
    info: ServiceInfo, grid: Affine, pixel_type: str, chunks: list[PixelWindow], extra=None
) -> dict:
    """what was asked of the server, for the record. the server resamples to whatever grid it is given."""
    return {
        "projection": f"EPSG:{info.epsg}",
        "pixel_size": [grid.a, -grid.e],
        "interpolation": EXPORT_INTERPOLATION,
        "pixel_type": pixel_type,
        "service_resampled": True,
        "service_native_pixel_size": list(info.pixel_size),
        "chunks": len(chunks),
        "chunk_size_px": [max(c.width for c in chunks), max(c.height for c in chunks)],
        "service_limit_px": [info.max_width, info.max_height],
        "extra_params": extra or {},
    }


def write_raster(path: Path, data: np.ndarray, epsg: int, tr: Affine, nodata=None) -> None:
    """a lossless geotiff in the source's own projection, grid and number type."""
    b, h, w = data.shape
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=w,
        height=h,
        count=b,
        dtype=str(data.dtype),
        crs=CRS.from_epsg(epsg),
        transform=tr,
        nodata=nodata,
        compress=OUT_COMPRESS,
        predictor=OUT_PREDICTOR_INT,
        tiled=True,
        blockxsize=OUT_BLOCK,
        blockysize=OUT_BLOCK,
    ) as dst:
        dst.write(data)


def class_counts(data: np.ndarray) -> dict[int, int]:
    vals, counts = np.unique(data, return_counts=True)
    return {int(v): int(c) for v, c in zip(vals, counts, strict=True)}


def write_classes(path: Path, source: str, names: dict[int, str | None]) -> None:
    """code to name for every code in the window, sorted by code."""
    body = {"source": source, "classes": {str(k): names[k] for k in sorted(names)}}
    path.write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8")
