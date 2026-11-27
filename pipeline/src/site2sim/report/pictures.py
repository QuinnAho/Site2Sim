"""one picture per raster layer, at the grid's own size. reads the files, hands the maths to style.py."""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image, ImageDraw

from site2sim.report import style
from site2sim.report import tuning as T


class PictureTooBig(Exception):
    pass


def png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def jpeg_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=T.JPEG_QUALITY, optimize=True, subsampling=0)
    return buf.getvalue()


def read_float(ds) -> np.ndarray:
    a = ds.read(1).astype(np.float64)
    if ds.nodata is not None and np.isfinite(ds.nodata):
        a[a == ds.nodata] = np.nan
    a[~np.isfinite(a)] = np.nan
    return a


def indexed_png(idx: np.ndarray, palette: list[int]) -> bytes:
    img = Image.fromarray(idx, mode="P")
    img.putpalette(palette)
    img.info["transparency"] = 0
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True, transparency=0)
    return buf.getvalue()


def height_picture(path: Path, lo: float, hi: float, pitch: float) -> bytes:
    with rasterio.open(path) as ds:
        h = read_float(ds)
    rgb, ok = style.relief_rgb(h, lo, hi, pitch)
    if ok.all():
        return png_bytes(Image.fromarray(rgb, mode="RGB"))
    return png_bytes(Image.fromarray(np.dstack([rgb, np.where(ok, 255, 0).astype(np.uint8)]), mode="RGBA"))


def ramp_picture(path: Path, lo: float, hi: float, ramp: str) -> bytes:
    with rasterio.open(path) as ds:
        v = read_float(ds)
    return indexed_png(style.ramp_indices(v, lo, hi), style.ramp_palette(T.RAMPS[ramp]))


def class_picture(a: np.ndarray, colours: dict[int, str]) -> bytes:
    """codes present map to palette slots 1.. in code order. a code with no slot is transparent."""
    codes = sorted(colours)[:255]
    idx = np.zeros(a.shape, dtype=np.uint8)
    palette = [0, 0, 0]
    for i, c in enumerate(codes):
        idx[a == c] = i + 1
        palette += list(style.hex_to_rgb(colours[c]))
    return indexed_png(idx, palette)


def imagery_pictures(path: Path) -> tuple[bytes, bytes | None]:
    """true colour from bands 1 to 3 and, with a fourth band, infrared colour from bands 4, 1, 2."""
    with rasterio.open(path) as ds:
        data = ds.read()
    true = jpeg_bytes(Image.fromarray(np.moveaxis(data[:3], 0, -1).copy(), mode="RGB"))
    if data.shape[0] < T.INFRARED_MIN_BANDS:
        return true, None
    ir = data[[3, 0, 1]]
    return true, jpeg_bytes(Image.fromarray(np.moveaxis(ir, 0, -1).copy(), mode="RGB"))


def check_size(name: str, blob: bytes) -> bytes:
    if len(blob) > T.MAX_PICTURE_BYTES:
        raise PictureTooBig(f"picture {name} is {len(blob)} bytes, over the {T.MAX_PICTURE_BYTES} limit")
    return blob


def weight_picture(path: Path, colour: str) -> bytes:
    with rasterio.open(path) as ds:
        w = ds.read(1)
    return png_bytes(Image.fromarray(style.weight_rgba(w, colour), mode="RGBA"))


def tree_pictures(path: Path, box: dict) -> dict[str, tuple[bytes, int]]:
    """one transparent picture per origin, a dot per tree sized by its crown. origin -> (png, count)."""
    import pyarrow.parquet as pq

    t = pq.read_table(path, columns=["origin", "east_m", "north_m", "crown_radius_m"])
    origin = np.asarray(t.column("origin").to_pylist(), dtype=object)
    cols = ("east_m", "north_m", "crown_radius_m")
    east, north, crown = (t.column(c).to_numpy(zero_copy_only=False) for c in cols)
    out = {}
    for name, col in T.TREE_COLOURS.items():
        sel = origin == name
        px, py, r = style.tree_pixels(east[sel], north[sel], crown[sel], box,
                                      T.TREE_DOT_SCALE, T.TREE_DOT_MIN_PX)
        img = Image.new("P", (box["w"], box["h"]), 0)
        d = ImageDraw.Draw(img)
        for x, y, rr in zip(px.tolist(), py.tolist(), r.tolist(), strict=True):
            d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=1)
        palette = [0, 0, 0, *style.hex_to_rgb(col)]
        out[name] = (indexed_png(np.array(img, dtype=np.uint8), palette), int(sel.sum()))
    return out
