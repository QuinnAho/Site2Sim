"""injected faults: the ways a site package really goes wrong, each applied to a copy of a true one.

a fault is applied consistently (hashes rewritten after it) unless the fault is a broken hash,
so the check it names has to see the mistake itself and not trip over a stale hash.
a fault nothing catches is a missing check. the list grows the way a test suite does.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import rasterio
import shapely
from rasterio.transform import Affine
from shapely import affinity

from site2sim.fetch import array_sha256, file_sha256
from site2sim.package import ATTRIBUTION, BUILD_JSON, HEIGHT_PNG, MANIFEST, read_json, write_json
from site2sim.package.unreal import read_png16, write_png16
from site2sim.process.site_grid import GridLayer, SiteGrid, write_cog
from site2sim.process.tuning import COG_OVERVIEW_FOR, COG_OVERVIEW_RESAMPLING, VECTOR_COMPRESSION


@dataclass(frozen=True)
class Fault:
    id: str
    stands_for: str
    caught_by: tuple[str, ...]
    apply: Callable[[Path], None]


def rehash(folder: Path) -> None:
    """rewrite every hash the package lists, png into build.json first, then all into site.json."""
    folder = Path(folder)
    b = read_json(folder / BUILD_JSON)
    b["heightmap"]["sha256"] = file_sha256(folder / HEIGHT_PNG)
    write_json(folder / BUILD_JSON, b)
    m = read_json(folder / MANIFEST)
    for lay in m["layers"]:
        lay["sha256"] = file_sha256(folder / lay["file"])
        with rasterio.open(folder / lay["file"]) as ds:
            a = ds.read()
            lay["data_sha256"] = array_sha256(a[0] if ds.count == 1 else a)
        if "classes" in lay:
            lay["classes"]["sha256"] = file_sha256(folder / lay["classes"]["file"])
    for e in [*m.get("vectors", []), *([m["attribution"]] if "attribution" in m else []),
              *m.get("provenance", {}).get("inputs", []), *m.get("provenance", {}).get("outputs", [])]:
        e["sha256"] = file_sha256(folder / e["file"])
    write_json(folder / MANIFEST, m)


def _rewrite_layer(folder: Path, layer_id: str, change) -> None:
    """rewrite one raster layer as change(data, transform) gives it, with its own bands and overviews."""
    lay = next(x for x in read_json(Path(folder) / MANIFEST)["layers"] if x["id"] == layer_id)
    p = Path(folder) / lay["file"]
    with rasterio.open(p) as ds:
        data, tr, crs = ds.read(), ds.transform, ds.crs.to_string()
    data = data[0] if data.shape[0] == 1 else data
    data, tr = change(data, tr)
    grid = SiteGrid(data.shape[-1], data.shape[-2], tr, crs)
    empty = int(np.count_nonzero(~np.isfinite(data))) if data.dtype.kind == "f" else 0
    overview = COG_OVERVIEW_FOR.get(lay["resampling"], COG_OVERVIEW_RESAMPLING)
    write_cog(p, GridLayer(data, grid, empty, {}), tuple(lay.get("bands", ())), overview)


def _rewrite_height(folder: Path, change) -> None:
    _rewrite_layer(folder, "height", change)


def _set_stats(folder: Path, layer_id: str) -> None:
    # a consistent fault: the listed min and max follow the changed layer, so only the range rule can see it
    def upd(m):
        lay = next(x for x in m["layers"] if x["id"] == layer_id)
        with rasterio.open(Path(folder) / lay["file"]) as ds:
            a = ds.read(1)
        lay["stats"].update(min=float(np.nanmin(a)), max=float(np.nanmax(a)))
    _edit_json(folder, MANIFEST, upd)


def _rewrite_vector(folder: Path, vector_id: str, change) -> None:
    """replace row 0's geometry of one vector file with change(geometry), keeping the file's metadata."""
    v = next(x for x in read_json(Path(folder) / MANIFEST)["vectors"] if x["id"] == vector_id)
    p = Path(folder) / v["file"]
    t = pq.read_table(p)
    geoms = list(shapely.from_wkb(t.column("geometry").to_numpy(zero_copy_only=False)))
    if not geoms:
        raise ValueError(f"vector file {vector_id} has no feature to change")
    geoms[0] = change(geoms[0])
    wkb = pa.array([shapely.to_wkb(g, byte_order=1) for g in geoms], pa.binary())
    t = t.set_column(t.column_names.index("geometry"), t.schema.field("geometry"), wkb)
    pq.write_table(t, p, compression=VECTOR_COMPRESSION)


def _edit_json(folder: Path, rel: str, change) -> None:
    p = Path(folder) / rel
    d = read_json(p)
    change(d)
    write_json(p, d)


def half_cell_shift(folder: Path) -> None:
    # the grid's corner moved half a cell east and south: pixel centre taken for pixel corner
    _rewrite_height(folder, lambda d, tr: (d, tr @ Affine.translation(0.5, 0.5)))
    rehash(folder)


def license_blanked(folder: Path) -> None:
    _edit_json(folder, MANIFEST, lambda m: m["layers"][0]["source"].update(license=""))
    rehash(folder)


def one_byte_changed(folder: Path) -> None:
    # no rehash: a file that changed after it was listed is exactly the fault
    p = Path(folder) / HEIGHT_PNG
    b = bytearray(p.read_bytes())
    b[len(b) // 2] ^= 0xFF
    p.write_bytes(bytes(b))


def lat_lon_swapped(folder: Path) -> None:
    def swap(m):
        c = m["request"]["centre"]
        c["lat"], c["lon"] = c["lon"], c["lat"]
    _edit_json(folder, MANIFEST, swap)


def height_image_flipped(folder: Path) -> None:
    p = Path(folder) / HEIGHT_PNG
    write_png16(p, np.ascontiguousarray(np.flipud(read_png16(p))))
    rehash(folder)


def manifest_block_missing(folder: Path) -> None:
    _edit_json(folder, MANIFEST, lambda m: m.pop("provenance"))


def empty_cell(folder: Path) -> None:
    def hole(d, tr):
        d = d.copy()
        d[d.shape[0] // 2, d.shape[1] // 2] = np.nan
        return d, tr
    _rewrite_height(folder, hole)
    rehash(folder)


def location_at_corner(folder: Path) -> None:
    # the actor put on the raster's outer corner instead of the first vertex, half a pitch out
    def move(b):
        half = b["scale_cm"]["x"] / 2
        b["location_cm"]["x"] -= half
        b["location_cm"]["y"] -= half
    _edit_json(folder, BUILD_JSON, move)
    rehash(folder)


def z_scale_off(folder: Path) -> None:
    def scale(b):
        b["scale_cm"]["z"] *= 1.1
        b["height_encoding"]["scale_z"] *= 1.1
    _edit_json(folder, BUILD_JSON, scale)
    rehash(folder)


def canopy_half_cell_shift(folder: Path) -> None:
    # the same slip as half_cell_shift, on a layer that is not height, so the grid check covers them all
    _rewrite_layer(folder, "canopy", lambda d, tr: (d, tr @ Affine.translation(0.5, 0.5)))
    rehash(folder)


def canopy_in_cm(folder: Path) -> None:
    _rewrite_layer(folder, "canopy", lambda d, tr: (d * 100, tr))
    _set_stats(folder, "canopy")
    rehash(folder)


def slope_in_percent(folder: Path) -> None:
    # rise over run times 100 instead of the angle: a steep cliff reads hundreds
    _rewrite_layer(folder, "slope", lambda d, tr: ((np.tan(np.radians(d)) * 100).astype(d.dtype), tr))
    _set_stats(folder, "slope")
    rehash(folder)


def imagery_blank(folder: Path) -> None:
    # a black fill where the image should be, as a failed download or a mask taken for data gives
    _rewrite_layer(folder, "imagery", lambda d, tr: (np.zeros_like(d), tr))
    rehash(folder)


def class_code_unknown(folder: Path) -> None:
    def poke(d, tr):
        d = d.copy()
        d[d.shape[0] // 2, d.shape[1] // 2] = 9999  # no table here has 9999
        return d, tr
    _rewrite_layer(folder, "biome", poke)
    rehash(folder)


def vector_outside_square(folder: Path) -> None:
    # a feature moved a full site width east, as a frame mix-up or a clip that never ran gives
    v = read_json(Path(folder) / MANIFEST)["vectors"]
    vid = next(x["id"] for x in v if x["features"]["kept"])
    width = 4 * read_json(Path(folder) / MANIFEST)["request"]["radius_m"]
    _rewrite_vector(folder, vid, lambda g: affinity.translate(g, xoff=width))
    rehash(folder)


def vector_invalid(folder: Path) -> None:
    # a self-crossing bow-tie polygon, the classic invalid ring
    v = read_json(Path(folder) / MANIFEST)["vectors"]
    vid = next(x["id"] for x in v if x["features"]["kept"])
    _rewrite_vector(folder, vid, lambda g: shapely.Polygon([(0, 0), (2, 2), (2, 0), (0, 2), (0, 0)]))
    rehash(folder)


def attribution_source_dropped(folder: Path) -> None:
    # the last source's section cut out of the file, as a hand edit or a stale copy gives
    p = Path(folder) / ATTRIBUTION
    text = p.read_text(encoding="utf-8")
    p.write_bytes(text[: text.rindex("\n## ")].encode("utf-8") + b"\n")
    rehash(folder)


FAULTS = [
    Fault("half_cell_shift", "pixel centre taken for pixel corner, a wrong grid origin", ("layer.grid",),
          half_cell_shift),
    Fault("license_blanked", "a source whose terms were not carried over", ("layers.attribution",),
          license_blanked),
    Fault("one_byte_changed", "a file changed after the manifest listed it", ("files.hashes",),
          one_byte_changed),
    Fault("lat_lon_swapped", "axis order", ("raw.belongs_to_request", "frame.matches_request"),
          lat_lon_swapped),
    Fault("height_image_flipped", "a wrong flip, north to south", ("unreal.height_roundtrip",),
          height_image_flipped),
    Fault("manifest_block_missing", "a writer that forgot a block", ("manifest.schema",),
          manifest_block_missing),
    Fault("empty_cell", "a hole in the height layer", ("height.values",), empty_cell),
    Fault("location_at_corner", "the landscape placed on the raster corner, not the first vertex",
          ("unreal.build_matches",), location_at_corner),
    Fault("z_scale_off_10pct", "a wrong height encoding", ("unreal.height_roundtrip", "unreal.build_matches"),
          z_scale_off),
    Fault("canopy_half_cell_shift", "pixel centre taken for pixel corner on a layer that is not height",
          ("layer.grid",), canopy_half_cell_shift),
    Fault("canopy_in_cm", "canopy heights in centimetres", ("canopy.values",), canopy_in_cm),
    Fault("slope_in_percent", "slope as percent rise instead of degrees", ("slope.values",),
          slope_in_percent),
    Fault("imagery_blank", "a black fill where the image should be", ("imagery.values",), imagery_blank),
    Fault("class_code_unknown", "a class code the source's table does not have", ("classes.codes",),
          class_code_unknown),
    Fault("vector_outside_square", "a vector feature off the site, a frame mix-up or a missing clip",
          ("vectors.geometry",), vector_outside_square),
    Fault("vector_invalid", "a self-crossing polygon", ("vectors.geometry",), vector_invalid),
    Fault("attribution_source_dropped", "a source left out of ATTRIBUTION.md", ("attribution.file",),
          attribution_source_dropped),
]

# faults this step knows it does not catch, and where they will be
NOT_CAUGHT = {
    "heights_in_feet": "heights times 0.3048 give a package that agrees with itself, rung V1 catches it",
    "canopy_shifted_3_cells": "a layer's data moved on a correct grid: registration.canopy_ndvi measures it "
                              "but does not gate yet (rung V2)",
    "vectors_left_in_lon_lat": "lon/lat numbers like (-82.5, 39.4) sit inside a 1 km square in metres, so "
                               "the geometry check passes them. rung V2, streams against the terrain's low "
                               "lines",
}


def by_id(fault_id: str) -> Fault:
    for f in FAULTS:
        if f.id == fault_id:
            return f
    raise KeyError(f"no fault {fault_id!r}, known: {[f.id for f in FAULTS]}")


def inject(src: Path, dst: Path, fault_id: str) -> Path:
    """copy the package at src to dst and apply one fault to the copy. src is never touched."""
    shutil.copytree(src, dst)
    by_id(fault_id).apply(Path(dst))
    return Path(dst)
