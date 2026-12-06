"""the checks of lane gp step 4 part 1: the two terrain fields the cover groups name.

scores.cliff_foot: the layer is on the site grid, finite, 0 to 1, and 0 on every cell that is not lower than
its nearest cliff cell and on every cell past the reach. scores.channel: on the site grid, finite, 0 to 1, and
0 outside the bound of the mapped flowlines and waterbodies. a package without the layer says "no result".
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

from site2sim.checks.registry import Outcome, no_result
from site2sim.process import score_channel
from site2sim.process import score_tuning as S
from site2sim.process.score_steep import CLIFF
from site2sim.process.site_grid import site_grid
from site2sim.process.vector_grid import read_site_vector
from site2sim.validate.package_checks import REGISTRY, _first
from site2sim.validate.subject import SitePackage


def range_problems(name: str, a: np.ndarray) -> list[str]:
    if not np.isfinite(a).all() or a.min() < 0 or a.max() > 1:
        return [f"{name}: {float(np.nanmin(a)):.3f} .. {float(np.nanmax(a)):.3f} is outside 0 .. 1"]
    return []


def cliff_foot_problems(field: np.ndarray, steep: np.ndarray, height: np.ndarray, pitch_m: float,
                        reach_m: float = S.CLIFF_FOOT_REACH_M) -> list[str]:
    """pure: cells with a value that are not lower than their nearest cliff cell, or are past the reach."""
    out = range_problems("cliff_foot", field)
    on = field > 0
    cliff = steep == CLIFF
    if not cliff.any():
        return out + ([f"cliff_foot: {int(on.sum())} cells have a value and the site has no cliff"]
                      if on.any() else [])
    dist, idx = ndimage.distance_transform_edt(~cliff, sampling=pitch_m, return_indices=True)
    not_lower = on & ~(height.astype(np.float64) < height.astype(np.float64)[idx[0], idx[1]])
    far = on & (dist >= reach_m)
    if not_lower.any():
        out.append(f"cliff_foot: {int(not_lower.sum())} cells have a value and are not lower than their "
                   "nearest cliff cell")
    if far.any():
        out.append(f"cliff_foot: {int(far.sum())} cells have a value {reach_m:g} m or more from a cliff")
    return out


def channel_problems(field: np.ndarray, zone: np.ndarray) -> list[str]:
    """pure: cells with a value outside the bound of the mapped lines."""
    out = range_problems("channel", field)
    outside = (field > 0) & ~zone
    if outside.any():
        out.append(f"channel: {int(outside.sum())} cells have a value outside the bound of the mapped "
                   "flowlines and waterbodies")
    return out


def mean_offset_m(channel_cells: np.ndarray, line_cells: np.ndarray, pitch_m: float) -> float | None:
    """the mean distance from each channel cell to the nearest mapped line cell, None with no cells of
    either."""
    if not channel_cells.any() or not line_cells.any():
        return None
    d = ndimage.distance_transform_edt(~line_cells, sampling=pitch_m)
    return float(d[channel_cells].mean())


def _need(pkg: SitePackage, *ids: str):
    if all(pkg.has_layer(i) for i in ids):
        return None
    return no_result("no result: this package has no " + " and ".join(ids) + " layer")


def zone_of(pkg: SitePackage) -> np.ndarray:
    g = site_grid(pkg.request)
    geoms = []
    for v in pkg.vectors:
        if v["id"] in score_channel.VECTOR_IDS:
            geoms += list(read_site_vector(pkg.path(v["file"]))[1])
    return score_channel.stream_zone(geoms, (g.rows, g.cols), g.transform)


@REGISTRY.check("scores.cliff_foot", "the cliff_foot layer is on the site grid, 0 to 1, and 0 on every cell "
                "that is not lower than its nearest cliff cell and past the reach",
                stage="gating", threshold=0, unit="problems")
def cliff_foot(pkg: SitePackage) -> Outcome:
    miss = _need(pkg, "cliff_foot", "steep")
    if miss:
        return miss
    g = site_grid(pkg.request)
    a, tr, _, _ = pkg.rasters["cliff_foot"]
    if a.shape != (g.rows, g.cols) or tr != g.transform:
        return Outcome(False, 1, "cliff_foot: not on the site grid", "layers/cliff_foot.tif")
    problems = cliff_foot_problems(a, pkg.rasters["steep"][0], pkg.height(), pkg.request.pitch_m)
    ok = f"over 0.5 on {float((a > 0.5).mean()) * 100:.2f}% of the site, 0 above every cliff"
    return Outcome(not problems, len(problems), _first(problems, ok), "layers/cliff_foot.tif")


@REGISTRY.check("scores.channel", "the channel layer is on the site grid, 0 to 1, and 0 outside the bound of "
                "the mapped flowlines and waterbodies",
                stage="gating", threshold=0, unit="problems")
def channel(pkg: SitePackage) -> Outcome:
    miss = _need(pkg, "channel")
    if miss:
        return miss
    g = site_grid(pkg.request)
    a, tr, _, _ = pkg.rasters["channel"]
    if a.shape != (g.rows, g.cols) or tr != g.transform:
        return Outcome(False, 1, "channel: not on the site grid", "layers/channel.tif")
    problems = channel_problems(a, zone_of(pkg))
    ok = f"over 0.5 on {float((a > 0.5).mean()) * 100:.2f}% of the site, 0 outside the bound"
    return Outcome(not problems, len(problems), _first(problems, ok), "layers/channel.tif")


__all__ = ["cliff_foot_problems", "channel_problems", "mean_offset_m"]
