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
import rasterio
from rasterio.transform import Affine

from site2sim.fetch import array_sha256, file_sha256
from site2sim.package import BUILD_JSON, HEIGHT_PNG, MANIFEST, read_json, write_json
from site2sim.package.unreal import read_png16, write_png16
from site2sim.process.site_grid import GridLayer, SiteGrid, write_cog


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
            lay["data_sha256"] = array_sha256(ds.read(1))
    for e in [*m.get("provenance", {}).get("inputs", []), *m.get("provenance", {}).get("outputs", [])]:
        e["sha256"] = file_sha256(folder / e["file"])
    write_json(folder / MANIFEST, m)


def _rewrite_height(folder: Path, change) -> None:
    p = Path(folder) / "layers" / "height.tif"
    with rasterio.open(p) as ds:
        data, tr, crs = ds.read(1), ds.transform, ds.crs.to_string()
    data, tr = change(data, tr)
    grid = SiteGrid(data.shape[1], data.shape[0], tr, crs)
    write_cog(p, GridLayer(data, grid, int(np.count_nonzero(~np.isfinite(data))), {}))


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
]

# faults this step knows it does not catch, and where they will be
NOT_CAUGHT = {
    "heights_in_feet": "heights times 0.3048 give a package that agrees with itself, rung V1 catches it",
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
