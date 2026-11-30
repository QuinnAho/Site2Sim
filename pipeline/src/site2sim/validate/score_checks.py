"""the checks of lane gp step 1: the four ground score layers (light, wet, steep, open_ground) are on the
site grid, in range or a known class, and every class shows on the site. each prints its share per class.

a package without the score layers passes none of them: it says "no result".
"""

from __future__ import annotations

import numpy as np

from site2sim.checks.registry import Outcome, no_result
from site2sim.process import score_tuning as S
from site2sim.process.site_grid import site_grid
from site2sim.validate.package_checks import REGISTRY, _first
from site2sim.validate.subject import SitePackage

# layer id -> its class codes and names. wet is a 0 to 1 score, not classes
CLASSES = {
    "light": {i: n for i, n in enumerate(S.LIGHT_CLASSES)},
    "steep": {i: n for i, n in enumerate(S.STEEP_CLASSES)},
    "open_ground": {i: n for i, n in enumerate(S.OPEN_CLASSES, start=1)},
}
# open ground holds this code where the cell is not a gap
NODATA = {"open_ground": S.OPEN_NODATA}
# wet in three bins: under the first edge, to the second, above
WET_BINS = (0.33, 0.66)
WET_BIN_NAMES = ("dry", "mid", "wet")
LAYERS = ("light", "wet", "steep", "open_ground")


def no_scores(pkg: SitePackage):
    if all(pkg.has_layer(i) for i in LAYERS):
        return None
    return no_result("no result: no score layers in this package")


def shares(a: np.ndarray, codes: dict[int, str], nodata: int | None = None) -> dict[str, float]:
    """share of the cells per class name, nodata counted under 'nodata'."""
    out = {n: float((a == c).mean()) for c, n in codes.items()}
    if nodata is not None:
        out["nodata"] = float((a == nodata).mean())
    return out


def wet_bins(w: np.ndarray) -> np.ndarray:
    """0, 1 or 2 per cell: under 0.33, to 0.66, above."""
    return np.digitize(w, WET_BINS, right=True).astype(np.uint8)


def class_problems(name: str, a: np.ndarray, codes: dict[int, str], nodata: int | None) -> list[str]:
    known = set(codes) | ({nodata} if nodata is not None else set())
    bad = sorted({int(v) for v in np.unique(a)} - known)
    return [f"{name}: codes {bad} are not a known class"] if bad else []


def missing_classes(sh: dict[str, float]) -> list[str]:
    return [n for n, v in sh.items() if v == 0.0]


def _one(pkg: SitePackage, lid: str) -> Outcome:
    miss = no_scores(pkg)
    if miss:
        return miss
    g = site_grid(pkg.request)
    a, tr, _, _ = pkg.rasters[lid]
    problems = []
    if a.shape != (g.rows, g.cols) or tr != g.transform:
        problems.append(f"{lid}: not on the site grid")
    if lid == "wet":
        if not np.isfinite(a).all() or a.min() < 0 or a.max() > 1:
            problems.append(f"wet: {float(np.nanmin(a)):.3f} .. {float(np.nanmax(a)):.3f} is outside 0 .. 1")
        sh = {n: float((wet_bins(a) == i).mean()) for i, n in enumerate(WET_BIN_NAMES)}
    else:
        problems += class_problems(lid, a, CLASSES[lid], NODATA.get(lid))
        sh = shares(a, CLASSES[lid], NODATA.get(lid))
    note = ", ".join(f"{n} {v * 100:.1f}%" for n, v in sh.items())
    return Outcome(not problems, sh, _first(problems, note), f"layers/{lid}.tif")


@REGISTRY.check("scores.light", "the light layer is on the site grid and holds only gap, edge and closed; "
                "the share per class is printed", stage="measured", unit="share")
def light(pkg: SitePackage) -> Outcome:
    return _one(pkg, "light")


@REGISTRY.check("scores.wet", "the wet layer is on the site grid, finite and between 0 and 1; the share in "
                "three bins is printed", stage="measured", unit="share")
def wet(pkg: SitePackage) -> Outcome:
    return _one(pkg, "wet")


@REGISTRY.check("scores.steep", "the steep layer is on the site grid and holds only flat, slope, talus and "
                "cliff; the share per class is printed", stage="measured", unit="share")
def steep(pkg: SitePackage) -> Outcome:
    return _one(pkg, "steep")


@REGISTRY.check("scores.open_ground", "the open ground layer is on the site grid and holds only grass, bare, "
                "rock and no data; the share per class is printed", stage="measured", unit="share")
def open_ground(pkg: SitePackage) -> Outcome:
    return _one(pkg, "open_ground")


@REGISTRY.check("scores.classes_present", "every class of every score layer shows on the site, a class with "
                "no cell fails (a likely threshold bug, or a site too small to hold it)",
                stage="measured", unit="classes with no cell")
def classes_present(pkg: SitePackage) -> Outcome:
    miss = no_scores(pkg)
    if miss:
        return miss
    gone = []
    for lid in ("light", "steep", "open_ground"):
        a = pkg.rasters[lid][0]
        gone += [f"{lid}.{n}" for n in missing_classes(shares(a, CLASSES[lid]))]
    wb = wet_bins(pkg.rasters["wet"][0])
    gone += [f"wet.{n}" for i, n in enumerate(WET_BIN_NAMES) if not (wb == i).any()]
    return Outcome(not gone, len(gone), f"no cell of: {', '.join(gone)}" if gone else "every class shows")
