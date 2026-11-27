"""raw raster to site grid: the one generic step every raster layer goes through.

a layer module only brings a RasterRule (which raw slot, which resampling, which number type).
the grid rules and the datum question are pure. warp_to_site_grid and write_cog are the rasterio glue.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyproj
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import Affine
from rasterio.warp import reproject

from site2sim.frames.grid_transform import grid_transform
from site2sim.process.tuning import (
    COG_BLOCK,
    COG_COMPRESS,
    COG_OVERVIEW_RESAMPLING,
    COG_PREDICTOR_FLOAT,
    WARP_THREADS,
    WARP_TOLERANCE_PX,
)
from site2sim.request import Request


class ProcessError(RuntimeError):
    """a loud failure: raw data missing, from another request, or a layer with holes."""


@dataclass(frozen=True)
class RasterRule:
    layer: str  # the layer's id, and its file name under layers/
    slot: str  # the raw slot it is made from
    raw_file: str  # the file inside raw/<slot>/
    resampling: str  # a rasterio Resampling name
    dtype: str
    units: str
    allow_empty: bool  # false: one empty cell fails the layer


@dataclass(frozen=True)
class SiteGrid:
    cols: int
    rows: int
    transform: Affine
    crs: str


@dataclass
class GridLayer:
    data: np.ndarray
    grid: SiteGrid
    empty_cells: int
    datum_operation: dict


def site_grid(req: Request) -> SiteGrid:
    """the grid every layer sits on: one pixel per landscape vertex, in the site frame."""
    n = req.layout.vertices
    return SiteGrid(n, n, grid_transform(n, req.pitch_m), req.frame.crs)


def datum_operation(src_crs: str, dst_crs: str) -> dict:
    """the operation proj picks between two projections, its stated accuracy, and what it passed over.

    accuracy is in metres as proj states it, -1 when proj does not know. better operations that
    need a grid file proj does not have are counted, so the record says a better one exists.
    """
    group = pyproj.transformer.TransformerGroup(src_crs, dst_crs, always_xy=True)
    if not group.transformers:
        raise ProcessError(f"proj has no usable operation from {src_crs} to the site frame")
    best = group.transformers[0]
    steps = [{"name": op.name, "accuracy_m": op.accuracy} for op in (best.operations or [])]
    better = [op.name for op in group.unavailable_operations if 0 <= op.accuracy < best.accuracy]
    return {
        "from_crs": src_crs,
        "description": best.description,
        "accuracy_m": best.accuracy,
        "steps": steps,
        "pipeline": best.to_proj4(),
        "better_but_unavailable": better,
        "proj_network": pyproj.network.is_network_enabled(),
        "proj_version": pyproj.proj_version_str,
    }


def warp_to_site_grid(src_path: Path, req: Request, rule: RasterRule) -> GridLayer:
    """resample the raw window onto the site grid with the exact operation recorded in the result."""
    grid = site_grid(req)
    with rasterio.open(src_path) as ds:
        if ds.count != 1:
            raise ProcessError(f"{src_path.name} has {ds.count} bands, a raster rule takes 1")
        src = ds.read(1)
        src_crs = ds.crs.to_string()
        op = datum_operation(src_crs, grid.crs)
        if np.dtype(rule.dtype).kind != "f":
            # an integer layer needs its own empty value, which no rule has yet
            raise ProcessError(f"layer {rule.layer}: only float layers are supported so far")
        # nan marks every cell the source did not reach, or reached only through its holes
        out = np.full((grid.rows, grid.cols), np.nan, dtype=rule.dtype)
        reproject(
            src, out,
            src_transform=ds.transform, src_crs=ds.crs, src_nodata=ds.nodata,
            dst_transform=grid.transform, dst_crs=grid.crs, dst_nodata=np.nan,
            resampling=Resampling[rule.resampling],
            num_threads=WARP_THREADS, tolerance=WARP_TOLERANCE_PX,
            # pin the operation so what the manifest says was applied is what gdal applied
            COORDINATE_OPERATION=op["pipeline"],
        )
    n_empty = int(np.count_nonzero(~np.isfinite(out)))
    if n_empty and not rule.allow_empty:
        raise ProcessError(
            f"layer {rule.layer}: {n_empty} of {out.size} cells have no value, the raw window is too small "
            "or has holes, so nothing is written"
        )
    return GridLayer(out, grid, n_empty, op)


def write_cog(path: Path, layer: GridLayer) -> None:
    """one band cloud-optimised geotiff on the site grid. no nodata tag when the layer has no hole."""
    g = layer.grid
    with rasterio.open(
        path, "w", driver="COG", width=g.cols, height=g.rows, count=1, dtype=layer.data.dtype.name,
        crs=g.crs, transform=g.transform, nodata=np.nan if layer.empty_cells else None,
        compress=COG_COMPRESS, predictor=COG_PREDICTOR_FLOAT,
        blocksize=COG_BLOCK, overview_resampling=COG_OVERVIEW_RESAMPLING,
    ) as dst:
        dst.write(layer.data, 1)
