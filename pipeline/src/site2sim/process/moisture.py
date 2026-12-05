"""moisture layer: the integrated moisture index (iverson et al 1997, peters 2026) from the height layer.

0 to 100, higher is wetter. made on a coarse grid (nature_tuning.N2_CELL_M) because at 1 m the curvature
and flow terms are noise, then brought back to the site grid by a cubic spline. every part is a pure function.
the recipe is docs/03 Species by Landform, recipe and question 2. the flags (ridge, gorge) come from the same
coarse grid, so the species picker and the validator read one analysis.

the sink fill is hand-rolled on numpy (priority flood, barnes 2014), because the libraries that do it each
add a heavy dependency for about sixty lines.

version 2, the flow term (the streaks). d8 (o'callaghan and mark 1984) sends a cell's whole flow to its one
steepest neighbour, so on an even slope the paths run side by side and print as parallel streaks. the
recipe taken: multiple flow direction. a cell sends its flow to every lower neighbour in proportion to
tan(slope) ** p (freeman 1991, p 1.1, the other 1991 form uses contour length weights and p 1). kopecky, macek
and wild 2021 (science of the total environment 757, 143785) compared ways to compute a wetness index
against measured soil moisture and found the single flow d8 explained under half of what the multiple flow
fd8 did, best with an exponent near 1 and a flow width of one cell, which is the form used here (no contour
length factor, so a diagonal neighbour is not favoured). tarboton's d-infinity (1997) was read about and not
taken, it spreads to two neighbours only and would leave narrower streaks. read from the abstracts and
method names, the papers' full text was not reachable. the d8 flow stays selectable (N2_FLOW_METHOD) and
still feeds the ridge flag, whose cell count threshold was set against it. the way back to the site grid
is a cubic spline (N2_UPSAMPLE), because the bilinear one has a kink at each 10 m cell centre. routing alone
did not clear the stripes: the 10 m curvature and hillshade terms carry the lidar's ripples, so the index
gets a small gaussian on the coarse grid (N2_SMOOTH_CELLS) before it is brought back.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass

import numpy as np
from scipy import ndimage

from site2sim.process import nature_tuning as N
from site2sim.process.site_grid import DerivedRule

NAME = "moisture"
VERSION = 2

RULE = DerivedRule(
    layer="moisture",
    inputs=("height",),
    dtype="float32",
    units="index 0 to 100, higher is wetter",
    method="integrated moisture index from the height layer: block mean to a 10 m grid, sinks under 2 m "
           "filled, 0.50 hillshade (sun azimuth 22.5, altitude 45), 0.35 flow accumulation (multiple "
           "flow direction after freeman 1991, exponent 1.1, log, capped), 0.15 "
           "curvature (logistic), gaussian (sigma 0.7 cell) on the coarse index, "
           "cubic spline back to the site grid. iverson 1997, peters 2026",
)

NEIGHBOURS = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))


def block_mean(h: np.ndarray, k: int) -> np.ndarray:
    """the mean of each k x k block, the remainder at the south and east edge dropped."""
    if k == 1:
        return h.astype(np.float64)
    r, c = (h.shape[0] // k) * k, (h.shape[1] // k) * k
    return h[:r, :c].astype(np.float64).reshape(r // k, k, c // k, k).mean(axis=(1, 3))


def _axis_weights(n_fine: int, n_coarse: int, k: int):
    pos = np.clip((np.arange(n_fine) + 0.5) / k - 0.5, 0, n_coarse - 1)
    lo = np.minimum(np.floor(pos).astype(np.int64), max(n_coarse - 2, 0))
    hi = np.minimum(lo + 1, n_coarse - 1)
    return lo, hi, pos - lo


def upsample_bilinear(c: np.ndarray, shape: tuple[int, int], k: int) -> np.ndarray:
    """a coarse grid (cells of k fine cells, centres half a cell in) read at every fine cell centre."""
    rl, rh, rw = _axis_weights(shape[0], c.shape[0], k)
    cl, ch, cw = _axis_weights(shape[1], c.shape[1], k)
    rows = c[rl] * (1 - rw)[:, None] + c[rh] * rw[:, None]
    return rows[:, cl] * (1 - cw) + rows[:, ch] * cw


def upsample_nearest(c: np.ndarray, shape: tuple[int, int], k: int) -> np.ndarray:
    r = np.minimum(np.arange(shape[0]) // k, c.shape[0] - 1)
    q = np.minimum(np.arange(shape[1]) // k, c.shape[1] - 1)
    return c[np.ix_(r, q)]


def upsample_cubic(c: np.ndarray, shape: tuple[int, int], k: int) -> np.ndarray:
    """the same read as upsample_bilinear with a cubic spline, which has no kink at the cell centres. a
    spline can overshoot a sharp edge, so the result is held inside the coarse grid's own range."""
    r = np.clip((np.arange(shape[0]) + 0.5) / k - 0.5, 0, c.shape[0] - 1)
    q = np.clip((np.arange(shape[1]) + 0.5) / k - 0.5, 0, c.shape[1] - 1)
    rr, qq = np.meshgrid(r, q, indexing="ij")
    out = ndimage.map_coordinates(c.astype(np.float64), [rr, qq], order=3, mode="nearest")
    return np.clip(out, c.min(), c.max())


UPSAMPLERS = {"cubic": upsample_cubic, "bilinear": upsample_bilinear}


def upsample_index(c: np.ndarray, shape: tuple[int, int], k: int) -> np.ndarray:
    """the index back on the site grid by the method nature_tuning names."""
    return UPSAMPLERS[N.N2_UPSAMPLE](c, shape, k)


def priority_flood(z: np.ndarray, eps: float = 0.0) -> np.ndarray:
    """z raised to the lowest level water could reach the edge at (barnes 2014). with eps above 0 every cell
    ends strictly above the cell it drains to, so flats drain too."""
    rows, cols = z.shape
    out = z.astype(np.float64).copy()
    seen = np.zeros(z.shape, bool)
    heap = []
    for r in range(rows):
        for c in range(cols):
            if r in (0, rows - 1) or c in (0, cols - 1):
                seen[r, c] = True
                heap.append((out[r, c], r, c))
    heapq.heapify(heap)
    while heap:
        level, r, c = heapq.heappop(heap)
        for dr, dc in NEIGHBOURS:
            rr, cc = r + dr, c + dc
            if 0 <= rr < rows and 0 <= cc < cols and not seen[rr, cc]:
                seen[rr, cc] = True
                out[rr, cc] = max(out[rr, cc], level + eps)
                heapq.heappush(heap, (out[rr, cc], rr, cc))
    return out


def fill_shallow_sinks(z: np.ndarray, max_depth_m: float, eps: float) -> np.ndarray:
    """z with every depression whose deepest cell is under max_depth_m filled (and slightly tilted so flats
    drain). a deeper one stays a sink: it is a pond or a sinkhole, and water ends there."""
    filled = priority_flood(z)
    depth = filled - z
    labels, n = ndimage.label(depth > 0, structure=np.ones((3, 3)))
    if n == 0:
        return priority_flood(z, eps)
    deepest = np.asarray(ndimage.maximum(depth, labels, index=np.arange(1, n + 1)))
    shallow = np.concatenate([[False], deepest < max_depth_m])[labels]
    tilted = priority_flood(z, eps)
    return np.where(shallow | (labels == 0), tilted, z)


def d8_accumulation(z: np.ndarray, cell_m: float) -> np.ndarray:
    """the number of cells draining through each cell (itself included) along the steepest descent. a cell
    on the grid's edge drains inward or stays where it is."""
    rows, cols = z.shape
    pad = np.pad(z, 1, mode="edge")  # the edge is a rim, a cell there drains in only
    best = np.zeros(z.shape)
    recv = np.full(z.shape, -1, np.int64)
    idx = np.arange(rows * cols).reshape(rows, cols)
    for dr, dc in NEIGHBOURS:
        nb = pad[1 + dr:1 + dr + rows, 1 + dc:1 + dc + cols]
        drop = (z - nb) / (cell_m * (np.sqrt(2) if dr and dc else 1.0))
        take = drop > best
        best = np.where(take, drop, best)
        rr = np.arange(rows)[:, None] + dr
        cc = np.arange(cols)[None, :] + dc
        inside = (rr >= 0) & (rr < rows) & (cc >= 0) & (cc < cols)
        target = np.where(inside, idx[np.clip(rr, 0, rows - 1), np.clip(cc, 0, cols - 1)], -1)
        recv = np.where(take, target, recv)
    flat_recv = recv.ravel().tolist()
    acc = np.ones(rows * cols)
    order = np.argsort(-z.ravel(), kind="stable").tolist()
    for i in order:
        r = flat_recv[i]
        if r >= 0:
            acc[r] += acc[i]
    return acc.reshape(rows, cols)


def mfd_weights(z: np.ndarray, cell_m: float, exponent: float) -> np.ndarray:
    """freeman 1991: the share of a cell's flow sent to each of its 8 neighbours (in NEIGHBOURS order),
    tan(slope) ** exponent over the sum of the lower neighbours'. a cell with no lower neighbour has all
    zero (a sink or the rim, it keeps its flow)."""
    rows, cols = z.shape
    pad = np.pad(z, 1, mode="edge")
    w = np.zeros((8, rows, cols))
    for n, (dr, dc) in enumerate(NEIGHBOURS):
        nb = pad[1 + dr:1 + dr + rows, 1 + dc:1 + dc + cols]
        drop = (z - nb) / (cell_m * (np.sqrt(2) if dr and dc else 1.0))
        rr = np.arange(rows)[:, None] + dr
        cc = np.arange(cols)[None, :] + dc
        inside = (rr >= 0) & (rr < rows) & (cc >= 0) & (cc < cols)  # the padded rim is not a receiver
        w[n] = np.where((drop > 0) & inside, np.abs(drop) ** exponent, 0.0)
    total = w.sum(axis=0)
    return np.divide(w, total, out=np.zeros_like(w), where=total > 0)


def mfd_accumulation(z: np.ndarray, cell_m: float, exponent: float) -> np.ndarray:
    """the cells' worth of flow through each cell (itself included), shared down every lower neighbour by
    mfd_weights, highest cell first."""
    rows, cols = z.shape
    w = mfd_weights(z, cell_m, exponent)
    acc = np.ones(rows * cols)
    flat_w = w.reshape(8, -1)
    order = np.argsort(-z.ravel(), kind="stable").tolist()
    for i in order:
        r, c = divmod(i, cols)
        a = acc[i]
        for n, (dr, dc) in enumerate(NEIGHBOURS):
            share = flat_w[n, i]
            if share > 0.0:
                acc[(r + dr) * cols + c + dc] += a * share
    return acc.reshape(rows, cols)


def gradients(z: np.ndarray, cell_m: float) -> tuple[np.ndarray, np.ndarray]:
    """horn's 3 x 3 gradients, dz/d(east) and dz/d(north), of a north-up grid. the edge is padded by odd
    reflection, which extends a plane exactly."""
    p = np.pad(z.astype(np.float64), 1, mode="reflect", reflect_type="odd")
    a, b, c = p[:-2, :-2], p[:-2, 1:-1], p[:-2, 2:]
    d, f = p[1:-1, :-2], p[1:-1, 2:]
    g, h, i = p[2:, :-2], p[2:, 1:-1], p[2:, 2:]
    dx = ((c + 2 * f + i) - (a + 2 * d + g)) / (8 * cell_m)
    dy_south = ((g + 2 * h + i) - (a + 2 * b + c)) / (8 * cell_m)
    return dx, -dy_south


def hillshade(z: np.ndarray, cell_m: float, azimuth_deg: float, altitude_deg: float) -> np.ndarray:
    """0 to 255: the sun vector dotted with the surface normal, a face turned from the sun reads 0."""
    dx, dy = gradients(z, cell_m)
    az, alt = np.radians(azimuth_deg), np.radians(altitude_deg)
    sun = (np.sin(az) * np.cos(alt), np.cos(az) * np.cos(alt), np.sin(alt))
    dot = (-dx * sun[0] - dy * sun[1] + sun[2]) / np.sqrt(1 + dx * dx + dy * dy)
    return 255.0 * np.maximum(dot, 0.0)


def hillshade_score(hs: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return 100.0 * np.clip((hs - lo) / (hi - lo), 0.0, 1.0)


def flow_score(cells: np.ndarray, cell_m: float, cap_km2: float) -> np.ndarray:
    """log scale from one cell (0) to the capped upslope area (100). the cap is an area, so it does not
    move with the cell size."""
    cap_cells = max(cap_km2 * 1e6 / cell_m**2, 2.0)
    return 100.0 * np.clip(np.log(np.maximum(cells, 1.0)) / np.log(cap_cells), 0.0, 1.0)


def curvature(z: np.ndarray, cell_m: float) -> np.ndarray:
    """in the arcgis convention, per 100 m: negative where the ground is concave (a bowl), positive where it
    is convex (a dome). the four neighbours' mean less the cell, over the cell size squared, times minus 100.
    """
    p = np.pad(z.astype(np.float64), 1, mode="reflect", reflect_type="odd")
    lap = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] - 4 * p[1:-1, 1:-1]) / cell_m**2
    return -100.0 * lap


def curvature_score(curv: np.ndarray, clip: float, steepness: float) -> np.ndarray:
    """logistic decay: a bowl scores near 100, a dome near 0, flat 50."""
    return 100.0 / (1.0 + np.exp(steepness * np.clip(curv, -clip, clip)))


def combine(hs: np.ndarray, flow: np.ndarray, curv: np.ndarray, weights: dict) -> np.ndarray:
    return weights["hillshade"] * hs + weights["flow"] * flow + weights["curvature"] * curv


@dataclass
class Analysis:
    """the coarse grid's numbers: the index and what the flags read."""
    k: int
    cell_m: float
    imi: np.ndarray
    flow_cells: np.ndarray
    tpi_m: np.ndarray
    slope_deg: np.ndarray
    relief_m: np.ndarray
    ridge: np.ndarray
    gorge: np.ndarray


def analyse(height: np.ndarray, pitch_m: float) -> Analysis:
    k = max(1, int(round(N.N2_CELL_M / pitch_m)))
    cell = k * pitch_m
    z = block_mean(height, k)
    s = fill_shallow_sinks(z, N.N2_SINK_MAX_M, N.N2_FLAT_EPS_M)
    d8 = d8_accumulation(s, cell)
    flow = d8 if N.N2_FLOW_METHOD == "d8" else mfd_accumulation(s, cell, N.N2_FLOW_EXPONENT)
    hs = hillshade_score(hillshade(z, cell, N.N2_SUN_AZIMUTH_DEG, N.N2_SUN_ALTITUDE_DEG),
                         *N.N2_HILLSHADE_LINE)
    imi = combine(hs, flow_score(flow, cell, N.N2_FLOW_CAP_KM2),
                  curvature_score(curvature(z, cell), N.N2_CURV_CLIP, N.N2_CURV_STEEPNESS), N.N2_WEIGHTS)
    if N.N2_SMOOTH_CELLS > 0:
        imi = ndimage.gaussian_filter(imi, N.N2_SMOOTH_CELLS, mode="nearest")
    dx, dy = gradients(z, cell)
    slope = np.degrees(np.arctan(np.hypot(dx, dy)))
    tr = 2 * int(round(N.N2_TPI_RADIUS_M / cell)) + 1
    tpi = z - ndimage.uniform_filter(z, size=tr, mode="nearest")
    rr = 2 * int(round(N.N2_RELIEF_RADIUS_M / cell)) + 1
    relief = (ndimage.maximum_filter(z, size=rr, mode="nearest")
              - ndimage.minimum_filter(z, size=rr, mode="nearest"))
    return Analysis(k, cell, imi, flow, tpi, slope, relief,
                    ridge=ridge_flag(d8, tpi), gorge=gorge_flag(slope, relief))


def ridge_flag(flow_cells: np.ndarray, tpi_m: np.ndarray) -> np.ndarray:
    """little water drains through it and it stands over its surroundings."""
    return (flow_cells <= N.N2_RIDGE_FLOW_MAX_CELLS) & (tpi_m >= N.N2_RIDGE_TPI_M)


def gorge_flag(slope_deg: np.ndarray, relief_m: np.ndarray) -> np.ndarray:
    """steep ground with a large relief round it."""
    return (slope_deg >= N.N2_GORGE_SLOPE_DEG) & (relief_m >= N.N2_GORGE_RELIEF_M)


def imi_grid(height: np.ndarray, pitch_m: float) -> np.ndarray:
    """the index on the height layer's own grid."""
    a = analyse(height, pitch_m)
    return upsample_index(a.imi, height.shape, a.k)


def derive(inputs: dict[str, np.ndarray], pitch_m: float) -> np.ndarray:
    return np.clip(imi_grid(inputs["height"], pitch_m), 0.0, 100.0).astype(RULE.dtype)
