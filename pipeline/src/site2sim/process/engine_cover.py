"""the cover maps as images for the engine, and their build.json block.

one 8-bit RGBA png per four groups, unreal/cover_0.png then cover_1.png: the groups in the rule file's order,
R, G, B and A of the first image, then the next. 0 to 255 for cover 0 to 1, on the paint layers' own vertex
grid (the site grid, north up, one value per landscape vertex). a channel no group fills is 0. the maths is
ground_cover.py's. no score layers means no file and no build.json block. pure apart from the file write.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from site2sim.fetch import file_sha256
from site2sim.process import ground_cover as G
from site2sim.process import ground_cover_tuning as T
from site2sim.process import scatter_tuning


def pack(covers8: dict[str, np.ndarray], order: list[str]) -> list[np.ndarray]:
    """the 8-bit maps as (rows, cols, 4) images, four groups each, in order. spare channels are 0."""
    shape = next(iter(covers8.values())).shape
    out = []
    for first in range(0, len(order), T.CHANNELS):
        img = np.zeros((*shape, T.CHANNELS), np.uint8)
        for k, g in enumerate(order[first:first + T.CHANNELS]):
            img[..., k] = covers8[g]
        out.append(img)
    return out


def unpack(images: list[np.ndarray], order: list[str]) -> dict[str, np.ndarray]:
    return {g: images[i // T.CHANNELS][..., i % T.CHANNELS] for i, g in enumerate(order)}


def write_rgba8(path: Path, values: np.ndarray) -> None:
    if values.dtype != np.uint8 or values.ndim != 3 or values.shape[2] != T.CHANNELS:
        raise ValueError("a cover image is a (rows, cols, 4) uint8 array")
    Image.fromarray(values, "RGBA").save(path, format="PNG")


def read_rgba8(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        if im.format != "PNG" or im.mode != "RGBA":
            raise ValueError(f"{Path(path).name} is {im.format} {im.mode}, not an 8-bit RGBA png")
        return np.asarray(im).copy()


def covers_from(weights: np.ndarray, names: list[str], light, wet, steep, open_codes=None,
                fields=None) -> dict:
    """the float covers of every group in the table, from the paint weights in table order, the scores and
    the named fields (cliff_foot, channel) by name."""
    w = {n: weights[i] for i, n in enumerate(names)}
    return G.all_covers(T.GROUPS, w, light, wet, steep, open_codes, fields)


def counts_block(covers8: dict[str, np.ndarray], pitch_m: float, mask: np.ndarray | None) -> dict:
    """class name -> expected instances on the whole site and on the patch (None for a whole-site patch)."""
    out = {}
    for n, c in T.CLASSES.items():
        m = covers8[c["group"]]
        out[n] = {"site": int(round(G.expected_counts(m, c["density_per_m2"], pitch_m))),
                  "patch": None if mask is None else
                  int(round(G.expected_counts(m, c["density_per_m2"], pitch_m, mask)))}
    return out


def build_block(images: list[np.ndarray], shas: list[str], covers8: dict, patch: dict | None,
                pitch_m: float, mask: np.ndarray | None) -> dict:
    order = list(T.GROUPS)
    files = [{"file": T.COVER_PNG.format(i), "sha256": shas[i], "width": int(im.shape[1]),
              "height": int(im.shape[0]), "groups": order[i * T.CHANNELS:(i + 1) * T.CHANNELS]}
             for i, im in enumerate(images)]
    groups = []
    for g, row in T.GROUPS.items():
        i, ch = T.channel_of(g)
        groups.append({"group": g, "route": row["route"], "layers": list(row["layers"]),
                       "file": files[i]["file"], "channel": ch, "light": list(row["light"]),
                       "wet": list(row["wet"]), "steep": list(row["steep"]),
                       "open": list(row["open"]) if "open" in row else None,
                       "fields": {n: list(x) for n, x in row.get("fields", {}).items()},
                       **G.group_stats(covers8[g])})
    counts = counts_block(covers8, pitch_m, mask)
    classes = [{"class": n, **{k: v for k, v in c.items()}, "expected_count": counts[n]}
               for n, c in T.CLASSES.items()]
    return {"module": G.NAME, "module_version": G.VERSION, "method": G.METHOD, "scale": T.SCALE_NOTE,
            "files": files, "groups": groups, "classes": classes, "patch": patch,
            "stored_cap_patch": T.STORED_CAP_PATCH}


def patch_for(build: dict) -> dict | None:
    return scatter_tuning.PATCHES.get(build["site_id"])


def block_from_images(build: dict, images: list[np.ndarray], shas: list[str]) -> dict:
    """the block for images already made: the group stats and the counts are read off the images, so a reader
    of the files gets the block the writer made. build is the build.json dict so far (or the whole one)."""
    covers8 = unpack(images, list(T.GROUPS))
    patch = patch_for(build)
    pitch_cm = float(build["scale_cm"]["x"])
    origin = (float(build["location_cm"]["x"]), float(build["location_cm"]["y"]))
    mask = None if patch is None else G.patch_mask(images[0].shape[:2], origin, pitch_cm, patch)
    return build_block(images, shas, covers8, patch, pitch_cm / 100.0, mask)


def write_cover(stage: Path, build: dict, weights: np.ndarray | None, names: list[str], light, wet, steep,
                open_codes=None, fields=None) -> dict | None:
    """unreal/cover_<n>.png and the build.json block, or None when the build has no paint layers or no
    light, wet or steep score. build is the build.json dict so far: its location and scale place the patch."""
    if weights is None or light is None or wet is None or steep is None:
        return None
    covers = covers_from(weights, names, light, wet, steep, open_codes, fields)
    images = pack({g: G.to_8bit(c) for g, c in covers.items()}, list(T.GROUPS))
    shas = []
    for i, img in enumerate(images):
        path = stage / T.COVER_PNG.format(i)
        path.parent.mkdir(parents=True, exist_ok=True)
        write_rgba8(path, img)
        shas.append(file_sha256(path))
    return block_from_images(build, images, shas)
