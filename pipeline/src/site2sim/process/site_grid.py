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
from rasterio.enums import ColorInterp, Resampling
from rasterio.transform import Affine
from rasterio.warp import reproject

from site2sim.frames.grid_transform import grid_transform, transform_at
from site2sim.process.tuning import (
    COG_BLOCK,
    COG_COMPRESS,
    COG_OVERVIEW_FOR,
    COG_OVERVIEW_RESAMPLING,
    COG_PREDICTOR_FLOAT,
    COG_PREDICTOR_INT,
    WARP_MEM_LIMIT_MB,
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
    bands: tuple[str, ...] = ()  # band names in order, empty for one unnamed band
    classes_file: str | None = None  # a code -> name table in raw/<slot>/, copied beside the layer

    @property
    def band_count(self) -> int:
        return len(self.bands) or 1

    @property
    def overview_resampling(self) -> str:
        return COG_OVERVIEW_FOR.get(self.resampling, COG_OVERVIEW_RESAMPLING)


@dataclass(frozen=True)
class DerivedRule:
    """a layer made from other layers already on the site grid, not from a raw window."""

    layer: str
    inputs: tuple[str, ...]  # the layer ids it reads
    dtype: str
    units: str
    method: str  # the rule in words, written to the manifest
    resampling: str = "none"  # nothing is resampled: it is computed cell by cell on the site grid
    bands: tuple[str, ...] = ()
    classes_file: str | None = None

    @property
    def overview_resampling(self) -> str:
        return COG_OVERVIEW_RESAMPLING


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
    """the grid every layer sits on: one pixel per landscape vertex, in the site frame.

    centred on the origin, or on a world anchor's lattice at the site's offset from the anchor.
    """
    n = req.layout.vertices
    if req.anchor is None:
        tr = grid_transform(n, req.pitch_m)
    else:
        tr = transform_at(*req.first_vertex_m, req.pitch_m)
    return SiteGrid(n, n, tr, req.frame.crs)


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


def work_dtype(dtype: str) -> np.dtype:
    """the number type a layer is warped in: its own if float, else float32 so nan can mark a hole.

    uint8, int16 and uint16 codes all fit float32 exactly, so nothing is lost on the way back.
    """
    d = np.dtype(dtype)
    return d if d.kind == "f" else np.dtype("float32")


def to_layer_dtype(out: np.ndarray, dtype: str) -> np.ndarray:
    """the warped floats in the layer's own type. integers are rounded, so an average lands on a whole
    value."""
    d = np.dtype(dtype)
    if d.kind == "f":
        return out if out.dtype == d else out.astype(d)
    info = np.iinfo(d)
    return np.clip(np.rint(out), info.min, info.max).astype(d)


def warp_to_site_grid(src_path: Path, req: Request, rule: RasterRule) -> GridLayer:
    """resample the raw window onto the site grid with the exact operation recorded in the result.

    one band at a time, straight from the file, so gdal reads the source in chunks and a large
    image is never held whole in memory.
    """
    grid = site_grid(req)
    with rasterio.open(src_path) as ds:
        if ds.count != rule.band_count:
            raise ProcessError(
                f"{src_path.name} has {ds.count} bands, layer {rule.layer} takes {rule.band_count}"
            )
        src_crs = ds.crs.to_string()
        op = datum_operation(src_crs, grid.crs)
        # nan marks every cell the source did not reach, or reached only through its holes
        out = np.full((rule.band_count, grid.rows, grid.cols), np.nan, dtype=work_dtype(rule.dtype))
        for b in range(rule.band_count):
            reproject(
                rasterio.band(ds, b + 1), out[b],
                src_transform=ds.transform, src_crs=ds.crs, src_nodata=ds.nodata,
                dst_transform=grid.transform, dst_crs=grid.crs, dst_nodata=np.nan,
                resampling=Resampling[rule.resampling],
                num_threads=WARP_THREADS, tolerance=WARP_TOLERANCE_PX, warp_mem_limit=WARP_MEM_LIMIT_MB,
                # pin the operation so what the manifest says was applied is what gdal applied
                COORDINATE_OPERATION=op["pipeline"],
            )
    n_empty = int(np.count_nonzero(~np.isfinite(out).all(axis=0)))
    if n_empty and (not rule.allow_empty or np.dtype(rule.dtype).kind != "f"):
        raise ProcessError(
            f"layer {rule.layer}: {n_empty} of {grid.rows * grid.cols} cells have no value, the raw "
            "window is too small or has holes, so nothing is written"
        )
    data = to_layer_dtype(out, rule.dtype)
    return GridLayer(data[0] if rule.band_count == 1 else data, grid, n_empty, op)


def band_interp(name: str) -> ColorInterp:
    # red, green and blue are what viewers know. anything else is undefined, never alpha
    return ColorInterp[name] if name in ("red", "green", "blue") else ColorInterp.undefined


def write_cog(path: Path, layer: GridLayer, bands: tuple[str, ...] = (),
              overview_resampling: str = COG_OVERVIEW_RESAMPLING) -> None:
    """a cloud-optimised geotiff on the site grid. no nodata tag when the layer has no hole."""
    g = layer.grid
    d = layer.data if layer.data.ndim == 3 else layer.data[None]
    is_float = d.dtype.kind == "f"
    with rasterio.open(
        path, "w", driver="COG", width=g.cols, height=g.rows, count=d.shape[0], dtype=d.dtype.name,
        crs=g.crs, transform=g.transform, nodata=np.nan if layer.empty_cells and is_float else None,
        compress=COG_COMPRESS, predictor=COG_PREDICTOR_FLOAT if is_float else COG_PREDICTOR_INT,
        blocksize=COG_BLOCK, overview_resampling=overview_resampling,
    ) as dst:
        dst.write(d)
        if bands:
            dst.colorinterp = [band_interp(n) for n in bands]
            for i, n in enumerate(bands, start=1):
                dst.set_band_description(i, n)
