"""the checks of lane 1c step 3 for the ground masks: the weights, the surfaces, the engine's paint images.

a package without a ground block passes each with "no ground masks" in its evidence.
"""

from __future__ import annotations

import numpy as np
import pyproj

from site2sim.checks.registry import Outcome, no_result
from site2sim.package.unreal import read_png8
from site2sim.process.ground import CLASS_FILE, paint_file
from site2sim.process.ground_tuning import SURFACES
from site2sim.process.site_grid import site_grid
from site2sim.process.weights import strongest
from site2sim.validate import tuning as T
from site2sim.validate.package_checks import REGISTRY, _first
from site2sim.validate.subject import SitePackage

NAMES = [s["name"] for s in SURFACES]


def stack(pkg: SitePackage) -> np.ndarray:
    return np.stack([pkg.surfaces[n][0] for n in NAMES])


@REGISTRY.check(
    "ground.weights_sum",
    "the surface layers are the table's, in its order, uint8 on the site grid, and every "
    "cell's weights sum to exactly 255",
    stage="gating", threshold=0, unit="cells",
)
def weights_sum(pkg: SitePackage) -> Outcome:
    if "ground" not in pkg.manifest:
        return no_result("no result: no ground masks in this package, nothing to check")
    problems = []
    listed = [s["name"] for s in pkg.manifest["ground"]["surfaces"]]
    if listed != NAMES:
        return Outcome(False, None, f"site.json lists surfaces {listed}, the table is {NAMES}")
    g = site_grid(pkg.request)
    site_crs = pyproj.CRS.from_user_input(g.crs)
    for n, (data, tr, wkt, dtype) in pkg.surfaces.items():
        if dtype != "uint8":
            problems.append(f"{n}: {dtype}, want uint8")
        if data.shape != (g.rows, g.cols) or tuple(tr)[:6] != tuple(g.transform)[:6]:
            problems.append(f"{n}: not on the site grid")
        if wkt is None or not pyproj.CRS.from_wkt(wkt).equals(site_crs):
            problems.append(f"{n}: projection is not the site frame")
    total = stack(pkg).astype(np.int32).sum(axis=0)
    off = total != T.WEIGHTS_SUM
    n_off = int(off.sum())
    if n_off:
        r, c = np.argwhere(off)[0]
        problems.append(f"{n_off} cells do not sum to 255, first at row {r}, col {c} ({int(total[r, c])})")
    ok = f"{total.size} cells sum to 255"
    return Outcome(not problems, n_off, _first(problems, ok), "layers/surface_*.tif")


@REGISTRY.check(
    "ground.surfaces_present", "no surface is empty everywhere unless the table says it may be, the listed "
    "shares are the layers', and the class layer is the strongest surface per cell",
    stage="gating", threshold=0, unit="problems",
)
def surfaces_present(pkg: SitePackage) -> Outcome:
    if "ground" not in pkg.manifest:
        return no_result("no result: no ground masks in this package, nothing to check")
    w8 = stack(pkg)
    problems, shares = [], {}
    for s, row, listed in zip(SURFACES, w8, pkg.manifest["ground"]["surfaces"], strict=True):
        share = float(row.mean(dtype=np.float64) / T.WEIGHTS_SUM)
        shares[s["name"]] = round(share, 6)
        if not row.any() and not s["may_be_empty"]:
            problems.append(f"{s['name']} is empty everywhere, and the table says it may not be")
        if abs(listed["share"] - share) > T.SHARE_TOL:
            problems.append(f"{s['name']}: site.json says share {listed['share']}, the layer gives {share}")
    import rasterio

    with rasterio.open(pkg.path(CLASS_FILE)) as ds:
        cls = ds.read(1)
    want = strongest(w8, tuple(s["id"] for s in SURFACES))
    wrong = int((cls != want).sum())
    if wrong:
        problems.append(f"{wrong} cells of the class layer are not the strongest surface")
    return Outcome(not problems, len(problems), _first(problems, f"shares {shares}"), CLASS_FILE)


@REGISTRY.check(
    "unreal.paint_layers",
    "build.json lists one paint layer per surface in the table's order, and each image "
    "is 8-bit, the height image's size, north up, and equal to its surface layer",
    stage="gating", threshold=0, unit="cells",
)
def paint_layers(pkg: SitePackage) -> Outcome:
    if "ground" not in pkg.manifest:
        return no_result("no result: no ground masks in this package, nothing to check")
    listed = [(p["name"], p["file"]) for p in pkg.build.get("paint_layers", [])]
    want = [(n, paint_file(n)) for n in NAMES]
    if listed != want:
        note = f"build.json lists paint layers {listed}, want {want}"
        return Outcome(False, None, note, "unreal/build.json")
    problems, worst = [], 0
    for n, f in want:
        try:
            img = read_png8(pkg.path(f))
        except ValueError as e:
            problems.append(str(e))
            continue
        if img.shape != pkg.height_png.shape:
            problems.append(f"{f} is {img.shape}, the height image {pkg.height_png.shape}")
            continue
        diff = int((img != pkg.surfaces[n][0]).sum())
        worst = max(worst, diff)
        if diff:
            problems.append(f"{f}: {diff} cells differ from layers/surface_{n}.tif")
    return Outcome(not problems, worst, _first(problems, f"{len(want)} images equal their layers"), "unreal/")


@REGISTRY.check(
    "ground.shares",
    "the share of the site per surface, for a person to judge. no labelled points exist yet, "
    "so nothing here says the masks are right (rung v3)",
    stage="measured", unit="share",
)
def ground_shares(pkg: SitePackage) -> Outcome:
    if "ground" not in pkg.manifest:
        return no_result("no result: no ground masks in this package, nothing to check")
    shares = {s["name"]: round(s["share"], 4) for s in pkg.manifest["ground"]["surfaces"]}
    text = ", ".join(f"{k} {v * 100:.1f}%" for k, v in shares.items())
    return Outcome(True, shares, text)
