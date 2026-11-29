"""raster window helpers: pick the native pixels that cover a site, read them, write them unchanged.

the grid rules are pure. read_window and write_geotiff are the thin rasterio glue.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyproj
import rasterio
from rasterio.transform import Affine
from rasterio.windows import Window

from site2sim.fetch import FetchError
from site2sim.fetch.tuning import (
    EDGE_POINTS,
    GRID_TOLERANCE_PX,
    OUT_BLOCK,
    OUT_COMPRESS,
    OUT_PREDICTOR,
    OUT_PREDICTOR_INT,
)
from site2sim.frames.site_frame import SiteFrame
from site2sim.request import square_ring


@dataclass(frozen=True)
class PixelWindow:
    col: int
    row: int
    width: int
    height: int


def native_bounds(frame: SiteFrame, half_m: float, crs, n: int = EDGE_POINTS,
                  centre: tuple[float, float] = (0.0, 0.0)) -> tuple[float, ...]:
    """(xmin, ymin, xmax, ymax) of the site square plus margin in the source's projection."""
    t = pyproj.Transformer.from_crs(frame.crs, pyproj.CRS.from_user_input(crs), always_xy=True)
    x, y = t.transform(*square_ring(half_m, n, centre))
    return float(np.min(x)), float(np.min(y)), float(np.max(x)), float(np.max(y))


def check_north_up(tr: Affine) -> None:
    if tr.b != 0 or tr.d != 0 or tr.a <= 0 or tr.e >= 0:
        raise FetchError(f"grid is rotated or not north-up: {tuple(tr)[:6]}")


def pixel_window(tr: Affine, bounds: tuple[float, ...]) -> PixelWindow:
    """the smallest whole-pixel window of grid tr that covers bounds. it may run outside the raster."""
    check_north_up(tr)
    xmin, ymin, xmax, ymax = bounds
    # round before floor and ceil so a bound that sits on a pixel edge does not grab one more pixel
    c0 = math.floor(round((xmin - tr.c) / tr.a, 6))
    c1 = math.ceil(round((xmax - tr.c) / tr.a, 6))
    r0 = math.floor(round((ymax - tr.f) / tr.e, 6))
    r1 = math.ceil(round((ymin - tr.f) / tr.e, 6))
    return PixelWindow(c0, r0, c1 - c0, r1 - r0)


def grid_offset(ref: Affine, tr: Affine) -> tuple[int, int]:
    """(col, row) of grid tr's first pixel in grid ref. fails if the two grids do not line up."""
    check_north_up(tr)
    if not (math.isclose(ref.a, tr.a, rel_tol=1e-12) and math.isclose(ref.e, tr.e, rel_tol=1e-12)):
        raise FetchError(f"tiles have different pixel sizes ({ref.a}, {-ref.e}) and ({tr.a}, {-tr.e})")
    dc = (tr.c - ref.c) / ref.a
    dr = (tr.f - ref.f) / ref.e
    if abs(dc - round(dc)) > GRID_TOLERANCE_PX or abs(dr - round(dr)) > GRID_TOLERANCE_PX:
        raise FetchError(f"tiles are on shifted grids ({dc:.6f}, {dr:.6f} pixels apart)")
    return round(dc), round(dr)


def overlap(win: PixelWindow, offset: tuple[int, int], shape: tuple[int, int]):
    """the part of win that a tile at offset (col, row) with shape (rows, cols) covers.

    returns (window inside the tile, (row slice, col slice) inside win), or None if they miss.
    """
    tc, tr_ = offset
    rows, cols = shape
    c0, c1 = max(win.col, tc), min(win.col + win.width, tc + cols)
    r0, r1 = max(win.row, tr_), min(win.row + win.height, tr_ + rows)
    if c0 >= c1 or r0 >= r1:
        return None
    src = Window(c0 - tc, r0 - tr_, c1 - c0, r1 - r0)
    dst = (slice(r0 - win.row, r1 - win.row), slice(c0 - win.col, c1 - win.col))
    return src, dst


@dataclass
class WindowRead:
    data: np.ndarray  # the source's own number type, empty cells set to nodata (0 if it has none)
    empty: np.ndarray  # bool, true where no tile gave a value
    crs: rasterio.crs.CRS
    transform: Affine  # of the window
    nodata: float | None
    block_bytes: int  # compressed bytes of the source blocks the window touches
    tile_shapes: list[tuple[int, int]]


def _block_bytes(ds, src: Window) -> int:
    bh, bw = ds.block_shapes[0]
    total = 0
    for i in range(int(src.row_off) // bh, (int(src.row_off + src.height) - 1) // bh + 1):
        for j in range(int(src.col_off) // bw, (int(src.col_off + src.width) - 1) // bw + 1):
            total += ds.block_size(1, i, j)
    return total


def read_window(paths: list[str], frame: SiteFrame, half_m: float,
                centre: tuple[float, float] = (0.0, 0.0)) -> WindowRead:
    """read the native pixels covering the square from one or more tiles on one grid, no resampling.

    the first tile's grid is the reference. later tiles only fill cells still empty.
    """
    dsets = [rasterio.open(p) for p in paths]
    try:
        ref = dsets[0]
        for ds in dsets:
            if ds.count != 1:
                raise FetchError(f"{ds.name} has {ds.count} bands, expected 1")
            if ds.crs != ref.crs:
                raise FetchError(f"tiles are in different projections ({ref.crs} and {ds.crs}), no mosaic")
            if ds.nodata != ref.nodata:
                raise FetchError(f"tiles have different nodata values ({ref.nodata} and {ds.nodata})")
            if ds.dtypes[0] != ref.dtypes[0]:
                raise FetchError(f"tiles have different number types ({ref.dtypes[0]} and {ds.dtypes[0]})")
        win = pixel_window(ref.transform, native_bounds(frame, half_m, ref.crs, centre=centre))
        offsets = [grid_offset(ref.transform, ds.transform) for ds in dsets]

        dtype = np.dtype(ref.dtypes[0])
        is_float = dtype.kind == "f"
        # the empty mask says what is missing, the fill only has to be a valid number of the type
        fill = ref.nodata if ref.nodata is not None else (np.nan if is_float else 0)
        data = np.full((win.height, win.width), fill, dtype=dtype)
        empty = np.ones((win.height, win.width), dtype=bool)
        block_bytes = 0
        for ds, off in zip(dsets, offsets, strict=True):
            hit = overlap(win, off, ds.shape)
            if hit is None:
                continue
            src, dst = hit
            block_bytes += _block_bytes(ds, src)
            vals = ds.read(1, window=src, masked=True)
            good = ~np.ma.getmaskarray(vals)
            if is_float:
                good &= np.isfinite(vals.data)
            take = good & empty[dst]
            data[dst][take] = vals.data[take]
            empty[dst][take] = False
        return WindowRead(
            data=data,
            empty=empty,
            crs=ref.crs,
            transform=ref.transform @ Affine.translation(win.col, win.row),
            nodata=ref.nodata,
            block_bytes=block_bytes,
            tile_shapes=[ds.shape for ds in dsets],
        )
    finally:
        for ds in dsets:
            ds.close()


def write_geotiff(path: Path, w: WindowRead) -> None:
    """one band in the source's number type, projection and grid, nodata kept, deflate, tiled."""
    h, wd = w.data.shape
    # the float predictor only suits floats, whole numbers take the horizontal one
    predictor = OUT_PREDICTOR if w.data.dtype.kind == "f" else OUT_PREDICTOR_INT
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=wd,
        height=h,
        count=1,
        dtype=w.data.dtype.name,
        crs=w.crs,
        transform=w.transform,
        nodata=w.nodata,
        compress=OUT_COMPRESS,
        predictor=predictor,
        tiled=True,
        blockxsize=OUT_BLOCK,
        blockysize=OUT_BLOCK,
    ) as dst:
        dst.write(w.data, 1)
