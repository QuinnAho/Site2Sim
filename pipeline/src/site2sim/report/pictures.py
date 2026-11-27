"""one picture per raster layer, at the grid's own size. reads the files, hands the maths to style.py."""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image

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


def class_picture(path: Path, colours: dict[int, str]) -> bytes:
    """codes map to palette slots 1.. in code order, nodata and codes of 256 or more are transparent."""
    with rasterio.open(path) as ds:
        a = ds.read(1)
        nodata = ds.nodata
    codes = sorted({int(c) for c in np.unique(a)} | set(colours))
    if nodata is not None:
        codes = [c for c in codes if c != int(nodata)]
    codes = codes[:255]
    lut = {c: i + 1 for i, c in enumerate(codes)}
    idx = np.zeros(a.shape, dtype=np.uint8)
    for c, i in lut.items():
        idx[a == c] = i
    palette = [0, 0, 0]
    for c in codes:
        palette += list(style.hex_to_rgb(colours.get(c) or style.class_colour(c)))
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
