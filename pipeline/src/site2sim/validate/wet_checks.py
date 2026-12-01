"""the wet image the engine's ground material reads, held to the wet layer it was made from.

a package whose build.json has no wet block gives no result.
"""

from __future__ import annotations

import numpy as np

from site2sim.checks.registry import Outcome, no_result
from site2sim.fetch import file_sha256
from site2sim.package.unreal import read_png8
from site2sim.process.engine_wet import wet_from_8bit
from site2sim.validate.package_checks import REGISTRY, _first
from site2sim.validate.subject import SitePackage

TOL = 1.0 / 255.0 + 1e-9  # one step of 255


def wet_problems(img: np.ndarray, layer: np.ndarray, want_shape: tuple[int, int]) -> list[str]:
    """pure: what is wrong between the decoded image, the wet layer and the paint layers' size."""
    if img.shape != want_shape:
        return [f"wet.png is {img.shape[1]} x {img.shape[0]}, the paint layers are "
                f"{want_shape[1]} x {want_shape[0]}"]
    if layer.shape != img.shape:
        return [f"wet layer is {layer.shape[1]} x {layer.shape[0]}, wet.png {img.shape[1]} x {img.shape[0]}"]
    err = np.abs(wet_from_8bit(img) - np.clip(np.nan_to_num(layer.astype(np.float64)), 0.0, 1.0))
    if float(err.max()) > TOL:
        return [f"wet.png differs from the wet layer by {float(err.max()) * 255:.2f} steps of 255, "
                f"at most 1 (a flip or a wrong scale)"]
    return []


@REGISTRY.check(
    "unreal.wet",
    "unreal/wet.png exists when build.json names it, its sha256 matches, its size is a paint layer's size "
    "and it equals the wet layer to within 1 step of 255",
    stage="gating", threshold=0, unit="problems",
)
def wet(pkg: SitePackage) -> Outcome:
    b = pkg.build
    if "wet" not in b:
        return no_result("no result: build.json has no wet block, nothing to check")
    block = b["wet"]
    path = pkg.path(block["file"])
    if not path.is_file():
        return Outcome(False, 1, f"{block['file']} is named by build.json and is not there", block["file"])
    problems = []
    if file_sha256(path) != block["sha256"]:
        problems.append("sha256 does not match build.json")
    img = read_png8(path)
    if (block["width"], block["height"]) != (img.shape[1], img.shape[0]):
        problems.append(f"build.json says {block['width']} x {block['height']}, the file is "
                        f"{img.shape[1]} x {img.shape[0]}")
    paint = b.get("paint_layers", [])
    want = read_png8(pkg.path(paint[0]["file"])).shape if paint else pkg.height_png.shape
    if not pkg.has_layer("wet"):
        problems.append("build.json has a wet block and the package has no wet layer")
    else:
        problems += wet_problems(img, pkg.rasters["wet"][0], tuple(want))
    ok = f"{img.shape[1]} x {img.shape[0]}, within 1 step of the wet layer"
    return Outcome(not problems, len(problems), _first(problems, ok), block["file"])
