"""the cover maps the engine multiplies by, held to the paint layers and the four scores they were made from.

five checks: the images are on the paint grid and equal what the scores give (unreal.cover), cover is 0
wherever the group's bound is 0 and never above it (unreal.cover_bound), every group shows on the site
(unreal.cover_shows), every enabled class names its listing, date, source and license (unreal.cover_classes),
and the stored instances on the patch stay under the cap (unreal.cover_cap). a package whose build.json has
no ground_cover block gives no result.
"""

from __future__ import annotations

import numpy as np

from site2sim.checks.registry import Outcome, no_result
from site2sim.fetch import file_sha256
from site2sim.package.manifest import ground_cover_block
from site2sim.package.unreal import read_png8
from site2sim.process import engine_cover as E
from site2sim.process import ground_cover as G
from site2sim.process import ground_cover_tuning as T
from site2sim.validate.package_checks import REGISTRY, _first
from site2sim.validate.subject import SitePackage

TOL = 1.0 / 255.0 + 1e-9  # one step of 255
SCORES = ("light", "wet", "steep", "open_ground")
MIN_SHOWN = 1e-4  # a group whose mean cover is under this does not show on the site
MAX_MEAN = 0.9  # and one whose mean is over this covers everything: its factors do nothing
MIN_BOUND = 1e-3  # a group whose paint layers hold under this share of the site has nothing to stand on


def _none(pkg: SitePackage):
    if "ground_cover" not in pkg.build:
        return no_result("no result: build.json has no ground_cover block, nothing to check")
    return None


def paint_weights(pkg: SitePackage) -> tuple[dict[str, np.ndarray], tuple[int, int]]:
    """the paint layers' 8-bit images by name, and their shape."""
    w = {p["name"]: read_png8(pkg.path(p["file"])) for p in pkg.build.get("paint_layers", [])}
    shape = next(iter(w.values())).shape if w else pkg.height_png.shape
    return w, shape


def read_images(pkg: SitePackage) -> tuple[list[np.ndarray], list[str]]:
    """the cover images the block names, in order, and the problems with reading them."""
    block = pkg.build["ground_cover"]
    images, problems = [], []
    for f in block["files"]:
        path = pkg.path(f["file"])
        if not path.is_file():
            problems.append(f"{f['file']} is named by build.json and is not there")
            continue
        try:
            images.append(E.read_rgba8(path))
        except ValueError as e:
            problems.append(str(e))
    return images, problems


def cover_problems(images: list[np.ndarray], block: dict, want: dict[str, np.ndarray],
                   shape: tuple[int, int]) -> list[str]:
    """pure: what is wrong between the decoded images, the block, the covers the scores give (8-bit, by
    group) and the paint layers' shape."""
    out = []
    order = [g["group"] for g in block["groups"]]
    for f, img in zip(block["files"], images, strict=False):
        if img.shape[:2] != shape:
            out.append(f"{f['file']} is {img.shape[1]} x {img.shape[0]}, the paint layers are "
                       f"{shape[1]} x {shape[0]}")
        elif (f["width"], f["height"]) != (img.shape[1], img.shape[0]):
            out.append(f"build.json says {f['width']} x {f['height']} for {f['file']}, the file is "
                       f"{img.shape[1]} x {img.shape[0]}")
    if out:
        return out
    if len(images) != len(block["files"]):
        return ["a cover image is missing"]
    got = E.unpack(images, order)
    for g in order:
        err = int(np.abs(got[g].astype(np.int32) - want[g].astype(np.int32)).max())
        if err > 1:
            out.append(f"{g}: the cover image differs from the scores by {err} steps of 255, at most 1 "
                       f"(a flip or a wrong factor)")
    return out


def bound_problems(images: list[np.ndarray], block: dict, bound8: dict[str, np.ndarray]) -> list[str]:
    """pure: cover wherever a group's bound is 0, and cover above bound."""
    out = []
    got = E.unpack(images, [g["group"] for g in block["groups"]])
    for g, c in got.items():
        b = bound8[g]
        outside = int(((c > 0) & (b == 0)).sum())
        above = int((c.astype(np.int32) > b.astype(np.int32)).sum())
        if outside:
            out.append(f"{g}: {outside} vertices have cover where the paint layers' bound is 0")
        elif above:
            out.append(f"{g}: {above} vertices have more cover than the bound")
    return out


def _wanted(pkg: SitePackage, block: dict, weights: dict) -> dict[str, np.ndarray]:
    sc = {i: pkg.rasters[i][0] for i in SCORES if pkg.has_layer(i)}
    rows = {g["group"]: {"layers": g["layers"], "light": g["light"], "wet": g["wet"], "steep": g["steep"],
                         **({"open": g["open"]} if g["open"] else {}),
                         **({"fields": g["fields"]} if g.get("fields") else {})} for g in block["groups"]}
    fields = {n: pkg.rasters[n][0] for n in T.FIELD_NAMES if pkg.has_layer(n)}
    return {g: G.to_8bit(c) for g, c in G.all_covers(
        rows, weights, sc["light"], sc["wet"], sc["steep"], sc.get("open_ground"), fields).items()}


@REGISTRY.check(
    "unreal.cover",
    "the cover images are 8-bit RGBA on the paint layers' grid, their sha256 and size match build.json, and "
    "every group's channel equals the cover its factors, the paint layers and the four scores give, to "
    "within 1 step of 255",
    stage="gating", threshold=0, unit="problems",
)
def cover(pkg: SitePackage) -> Outcome:
    miss = _none(pkg)
    if miss:
        return miss
    block = pkg.build["ground_cover"]
    images, problems = read_images(pkg)
    for f in block["files"]:
        p = pkg.path(f["file"])
        if p.is_file() and file_sha256(p) != f["sha256"]:
            problems.append(f"{f['file']}: sha256 does not match build.json")
    if not problems:
        weights, shape = paint_weights(pkg)
        if not all(pkg.has_layer(i) for i in SCORES[:3]):
            problems.append("build.json has a ground_cover block and the package lacks a score layer")
        elif any(not pkg.has_layer(n) for g in block["groups"] for n in g.get("fields", {})):
            problems.append("a group names a field the package lacks a layer for")
        else:
            problems += cover_problems(images, block, _wanted(pkg, block, weights), shape)
    ok = f"{len(block['files'])} images, {len(block['groups'])} groups, within 1 step of the scores"
    return Outcome(not problems, len(problems), _first(problems, ok), block["files"][0]["file"])


@REGISTRY.check(
    "unreal.cover_bound",
    "every group's cover is 0 wherever the sum of its paint layers' weights is 0, and never above it",
    stage="gating", threshold=0, unit="problems",
)
def cover_bound(pkg: SitePackage) -> Outcome:
    miss = _none(pkg)
    if miss:
        return miss
    block = pkg.build["ground_cover"]
    images, problems = read_images(pkg)
    if not problems:
        weights, _ = paint_weights(pkg)
        bound8 = {g["group"]: G.to_8bit(G.bound_of(weights, g["layers"])) for g in block["groups"]}
        problems += bound_problems(images, block, bound8)
    return Outcome(not problems, len(problems), _first(problems, "cover is 0 where the bound is 0"),
                   block["files"][0]["file"])


@REGISTRY.check(
    "unreal.cover_shows",
    "every group shows on the site: its mean cover is above 0 and under 0.9, and build.json's mean matches "
    "the image. a group whose paint layers hold under 0.1% of the site is left out, and so is one whose "
    "named field is 0 on the whole site, there is nothing to show",
    stage="gating", threshold=0, unit="problems",
)
def cover_shows(pkg: SitePackage) -> Outcome:
    miss = _none(pkg)
    if miss:
        return miss
    block = pkg.build["ground_cover"]
    images, problems = read_images(pkg)
    note = ""
    if not problems:
        got = E.unpack(images, [g["group"] for g in block["groups"]])
        weights, _ = paint_weights(pkg)
        means = {}
        for g in block["groups"]:
            s = G.group_stats(got[g["group"]])
            means[g["group"]] = s["mean_cover"]
            if float(G.bound_of(weights, g["layers"]).mean()) < MIN_BOUND:
                continue
            if any(pkg.has_layer(n) and not pkg.rasters[n][0].any() for n in g.get("fields", {})):
                continue  # a field the site holds none of (a 126 m window has no 2 ha catchment)
            if s["mean_cover"] < MIN_SHOWN:
                problems.append(f"{g['group']}: mean cover {s['mean_cover']:.4f}, the group does not show")
            elif s["mean_cover"] > MAX_MEAN:
                problems.append(f"{g['group']}: mean cover {s['mean_cover']:.3f}, over {MAX_MEAN}")
            if abs(s["mean_cover"] - g["mean_cover"]) > 1e-6:
                problems.append(f"{g['group']}: build.json says mean {g['mean_cover']:.4f}, the image "
                                f"gives {s['mean_cover']:.4f}")
        note = ", ".join(f"{k} {v:.2f}" for k, v in means.items())
    return Outcome(not problems, len(problems), _first(problems, note), block["files"][0]["file"])


def class_problems(block: dict, manifest_block: dict | None, paint_names: list[str]) -> list[str]:
    """pure: what is wrong with the class rows in build.json and the manifest's copy."""
    out = []
    groups = {g["group"]: g for g in block["groups"]}
    for g in groups.values():
        for layer in g["layers"]:
            if layer not in paint_names:
                out.append(f"{g['group']}: layer {layer} is not a paint layer")
    for c in block["classes"]:
        n = c["class"]
        if c["group"] not in groups:
            out.append(f"{n}: group {c['group']} is not in the block")
        if c["enabled"]:
            for k in ("scan_id", "listing", "published", "source", "license", "date"):
                if not str(c.get(k) or "").strip():
                    out.append(f"{n}: enabled with no {k}")
        elif c["scan_id"] is None and c["kind"] == "megaplant":
            out.append(f"{n}: a megaplant with no scan id")
        if c["kind"] == "megaplant" and c["branch"] != "ground_plants":
            out.append(f"{n}: a megaplant is placed by ground_plants, not {c['branch']}")
    if manifest_block is None:
        out.append("site.json has no ground_cover block")
    elif manifest_block != ground_cover_block(block, [{"name": n} for n in paint_names]):
        out.append("site.json's ground_cover does not match build.json's")
    return out


@REGISTRY.check(
    "unreal.cover_classes",
    "every enabled plant class in build.json names its scan, listing, published date, source and license, "
    "its group and layers exist, and site.json records the same",
    stage="gating", threshold=0, unit="problems",
)
def cover_classes(pkg: SitePackage) -> Outcome:
    miss = _none(pkg)
    if miss:
        return miss
    block = pkg.build["ground_cover"]
    names = [p["name"] for p in pkg.build.get("paint_layers", [])]
    problems = class_problems(block, pkg.manifest.get("ground_cover"), names)
    on = sum(c["enabled"] for c in block["classes"])
    ok = f"{on} of {len(block['classes'])} classes enabled, each with a listing, date, source and license"
    return Outcome(not problems, len(problems), _first(problems, ok), "unreal/build.json")


def stored_count(block: dict, images: list[np.ndarray], pitch_m: float, mask: np.ndarray | None) -> int:
    """the stored instances on the patch: each enabled ground_plants class, from the images and density."""
    got = E.unpack(images, [g["group"] for g in block["groups"]])
    return int(round(sum(G.expected_counts(got[c["group"]], c["density_per_m2"], pitch_m, mask)
                         for c in block["classes"] if c["enabled"] and c["branch"] == "ground_plants")))


@REGISTRY.check(
    "unreal.cover_cap",
    "the stored instances of the enabled ground_plants classes on the patch, read off the cover images, stay "
    "under the cap",
    stage="gating", threshold=0, unit="problems",
)
def cover_cap(pkg: SitePackage) -> Outcome:
    miss = _none(pkg)
    if miss:
        return miss
    block = pkg.build["ground_cover"]
    images, problems = read_images(pkg)
    n = None
    if not problems:
        b = pkg.build
        pitch_cm = float(b["scale_cm"]["x"])
        patch = block["patch"]
        origin = (float(b["location_cm"]["x"]), float(b["location_cm"]["y"]))
        mask = None if patch is None else G.patch_mask(images[0].shape[:2], origin, pitch_cm, patch)
        n = stored_count(block, images, pitch_cm / 100.0, mask)
        cap = T.STORED_CAP_PATCH
        if block["stored_cap_patch"] != cap:
            problems.append(f"build.json's cap is {block['stored_cap_patch']}, the table says {cap}")
        if n > cap:
            problems.append(f"{n} stored instances on the patch, over the cap of {cap}")
    where = "the patch" if block["patch"] else "the whole site"
    ok = f"{n} stored instances on {where}, under the cap"
    return Outcome(not problems, len(problems), _first(problems, ok), "unreal/build.json")
