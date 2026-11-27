"""rung v2, registration between pairs of layers from different sources. pure numpy.

each pair is two fields on the site grid that should light up in the same places: water as the
terrain sees it (flat) and as the imagery sees it (wet), mapped roads and bare ribbons in the image,
mapped streams and the terrain's low lines. the shift search is the one in registration.py, run on the
whole site and on each quarter, so a rotation or a scale error shows as quarters that disagree.
"""

from __future__ import annotations

import numpy as np

from site2sim.validate.registration import best_shift, box_mean


def block_mean(a: np.ndarray, k: int) -> np.ndarray:
    """mean over k x k blocks, the ragged edge cut off. k 1 leaves it as it is."""
    if k <= 1:
        return a.astype(np.float32)
    r, c = (a.shape[0] // k) * k, (a.shape[1] // k) * k
    return a[:r, :c].astype(np.float64).reshape(r // k, k, c // k, k).mean(axis=(1, 3)).astype(np.float32)


def water_index(green: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """(green - nir) / (green + nir), 0 where both are 0. open water is dark in near infrared."""
    g, n = green.astype(np.float32), nir.astype(np.float32)
    s = g + n
    return np.where(s > 0, (g - n) / np.where(s > 0, s, 1), 0).astype(np.float32)


def flat(slope: np.ndarray, max_deg: float) -> np.ndarray:
    """1 where the terrain is flat, as a lidar model makes a water surface."""
    return (slope <= max_deg).astype(np.float32)


def lowness(height: np.ndarray, k: int) -> np.ndarray:
    """how far a cell sits under its k x k neighbourhood's mean: high in valleys and stream beds."""
    return (box_mean(height, k) - height).astype(np.float32)


QUARTERS = ("nw", "ne", "sw", "se")


def quarter_views(a: np.ndarray) -> dict[str, np.ndarray]:
    r, c = a.shape[0] // 2, a.shape[1] // 2
    return {"nw": a[:r, :c], "ne": a[:r, c:], "sw": a[r:, :c], "se": a[r:, c:]}


def match(ref: np.ndarray, mov: np.ndarray, max_shift: int, cell_m: float, min_psr: float,
          min_cells: int) -> dict:
    """the shift of mov against ref in metres east and north, with how sharp the match is.

    weak when mov has too few lit cells to place, the peak is on the search edge or does not stand out
    of the surface: a weak match is no result, never a confident zero.
    """
    lit = int(np.count_nonzero(mov > 0))
    if lit < min_cells or min(ref.shape) <= 2 * max_shift + 2:
        return {"weak": True, "why": f"{lit} cells to match, fewer than {min_cells}" if lit < min_cells
                else "the area is too small for the search", "lit_cells": lit}
    r = best_shift(ref, mov, max_shift)
    psr = r["sharpness_psr"]
    weak = psr is None or psr < min_psr or r["peak_on_search_edge"]
    why = ("peak on the search edge" if r["peak_on_search_edge"] else
           f"sharpness {psr if psr is None else round(psr, 2)} under {min_psr}" if weak else "")
    # a peak dy rows down means mov's content sits south of ref's
    return {"weak": bool(weak), "why": why, "lit_cells": lit, "east_m": r["dx_sub_cells"] * cell_m,
            "north_m": -r["dy_sub_cells"] * cell_m, "peak_r": r["peak_r"], "zero_r": r["zero_r"],
            "sharpness_psr": psr}


def site_and_quarters(ref: np.ndarray, mov: np.ndarray, max_shift: int, cell_m: float, min_psr: float,
                      min_cells: int) -> dict:
    """the match on the whole site and on each quarter, and how far apart the trusted quarters are."""
    out = {"site": match(ref, mov, max_shift, cell_m, min_psr, min_cells)}
    qr, qm = quarter_views(ref), quarter_views(mov)
    for q in QUARTERS:
        out[q] = match(qr[q], qm[q], max_shift, cell_m, min_psr, min_cells)

    def spread(pts):
        return max((float(np.hypot(a[0] - b[0], a[1] - b[1])) for a in pts for b in pts), default=None)

    good = [(out[q]["east_m"], out[q]["north_m"]) for q in QUARTERS if not out[q]["weak"]]
    # a turn smears each quarter's match too, so the spread of every quarter's peak is kept as a hint
    seen = [(out[q]["east_m"], out[q]["north_m"]) for q in QUARTERS if "east_m" in out[q]]
    out["quarters_trusted"] = len(good)
    out["quarter_spread_m"] = spread(good)
    out["quarter_spread_all_m"] = spread(seen)
    return out
