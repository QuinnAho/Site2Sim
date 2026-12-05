"""the engine's files: unreal/height.png and unreal/build.json, everything the engine step reads.

build.json leaves the engine nothing to work out: it gets the layout, the scales, where the
landscape actor goes, how to read the image, and which way is north. the builders are pure,
the png read and write are pillow glue.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from site2sim.frames.engine_coords import site_to_engine
from site2sim.frames.grid_transform import first_vertex
from site2sim.frames.height_encoding import CM_PER_M, MID, STEPS_PER_SCALE, HeightEncoding
from site2sim.frames.landscape_layout import Layout

BUILD_SCHEMA_VERSION = "0.10.0"
PAINT_BIT_DEPTH = 8
PNG_BIT_DEPTH = 16


def layout_dict(layout: Layout) -> dict:
    return {
        "components": layout.components,
        "sections": layout.sections,
        "quads_per_section": layout.quads_per_section,
        "vertices": layout.vertices,
    }


def landscape_location_cm(layout: Layout, pitch_m: float, enc: HeightEncoding,
                          first_vertex_m: tuple[float, float] | None = None) -> dict:
    """the actor sits on vertex (0, 0), the north-west corner, at the height that encodes to 32768.

    first_vertex_m is that vertex in site metres, off the origin for a site on a world anchor.
    """
    east, north = first_vertex(layout.vertices, pitch_m) if first_vertex_m is None else first_vertex_m
    x, y, z = site_to_engine(east, north, enc.z0_m)
    return {"x": float(x), "y": float(y), "z": float(z)}


def encoding_dict(enc: HeightEncoding) -> dict:
    lo, hi = enc.range_m
    return {
        "z0_m": enc.z0_m,
        "scale_z": enc.scale_z,
        "mid_value": MID,
        "steps_per_scale": STEPS_PER_SCALE,
        "step_cm": enc.step_cm,
        "min_m": lo,
        "max_m": hi,
        "formula": "height_m = z0_m + (value - mid_value) * scale_z / steps_per_scale / 100",
    }


def build_json(
    site_id: str, request_sha256: str, layout: Layout, pitch_m: float, enc: HeightEncoding,
    png_file: str, png_sha256: str, vertical_datum: str | None, extra: dict | None = None,
    first_vertex_m: tuple[float, float] | None = None,
) -> dict:
    xy_cm = pitch_m * CM_PER_M
    return {
        "schema_version": BUILD_SCHEMA_VERSION,
        "site_id": site_id,
        "request_sha256": request_sha256,
        "engine_axes": "X east, Y south, Z up, centimetres",
        "landscape": layout_dict(layout),
        "scale_cm": {"x": xy_cm, "y": xy_cm, "z": float(enc.scale_z)},
        "location_cm": landscape_location_cm(layout, pitch_m, enc, first_vertex_m),
        "rotation_deg": {"pitch": 0.0, "yaw": 0.0, "roll": 0.0},
        "heightmap": {
            "file": png_file,
            "sha256": png_sha256,
            "width": layout.vertices,
            "height": layout.vertices,
            "bit_depth": PNG_BIT_DEPTH,
            # proven on the x3 fixture: row 0 imports as the north edge, so no flip
            "row0": "north",
            "col0": "west",
            "flip_x": False,
            "flip_y": False,
        },
        "height_encoding": encoding_dict(enc),
        "vertical_datum": vertical_datum,
        **(extra or {}),
    }


def ground_build_fields(paint: list[dict], trees: dict | None, checkpoints: dict | None = None,
                        scatter: dict | None = None) -> dict:
    """the optional build.json blocks: the paint layers in the surface table's order, the tree file, the
    checkpoints file and the scatter block (0.5.0).
    the trees block gains assets and bounds in 0.6.0, and its csv four placement columns. 0.7.0 adds six
    columns to the csv: the trunk, its base and the lean the cliff rules give, and the rule.

    paint holds (id, name, colour, file, sha256, surface) per surface. surface is the installed material
    the layer shows, or None for a layer with no pick. trees holds file, sha256, count and columns.
    checkpoints holds file, sha256 and the two point counts.
    """
    out: dict = {}
    if paint:
        out["paint_layers"] = [
            {"id": p["id"], "name": p["name"], "file": p["file"], "sha256": p["sha256"],
             "bit_depth": PAINT_BIT_DEPTH, "row0": "north", "col0": "west", "weights_sum": 255,
             # a display colour from the class table, for a preview material only
             "colour": p["colour"],
             # 0.4.0: the installed surface it shows, null for no pick. left out by a writer before 0.4.0
             **({"surface": p["surface"]} if "surface" in p else {})}
            for p in paint
        ]
    if trees:
        units = "X east, Y south, Z up, centimetres. z is the ground under the tree"
        out["trees"] = {**trees, "units": units}
    if checkpoints:
        out["checkpoints"] = dict(checkpoints)
    if scatter:
        out["scatter"] = scatter
    return out


def encoding_from_dict(d: dict) -> HeightEncoding:
    return HeightEncoding(d["z0_m"], d["scale_z"])


def write_png16(path: Path, values: np.ndarray) -> None:
    if values.dtype != np.uint16 or values.ndim != 2:
        raise ValueError("a height image is a 2d uint16 array")
    # pillow writes the png's 16-bit samples big endian itself, whatever the machine is
    Image.fromarray(values).save(path, format="PNG")


def write_png8(path: Path, values: np.ndarray) -> None:
    """a paint layer image: 8-bit grey, north up, one value per landscape vertex."""
    if values.dtype != np.uint8 or values.ndim != 2:
        raise ValueError("a paint layer image is a 2d uint8 array")
    Image.fromarray(values).save(path, format="PNG")


def read_png8(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        if im.format != "PNG" or im.mode != "L":
            raise ValueError(f"{Path(path).name} is {im.format} {im.mode}, not an 8-bit grey png")
        return np.asarray(im).copy()


def read_png16(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        if im.format != "PNG" or im.mode not in ("I;16", "I;16B", "I"):
            raise ValueError(f"{Path(path).name} is {im.format} {im.mode}, not a 16-bit grey png")
        a = np.asarray(im)
    if a.dtype != np.uint16:
        if a.min() < 0 or a.max() > 65535:
            raise ValueError("height image values are outside 16 bits")
        a = a.astype(np.uint16)
    return a
