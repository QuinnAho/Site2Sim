"""the checkpoints: named landscape vertices with the height the level must have there, and some with
their paint weights, so a read-back of the built level can be judged against the package.

the pick is pure and seeded: the same height image, weights and seed give the same file. every
number comes from the images and build.json's own location, scale and encoding, the same numbers
the engine step builds from.
"""

from __future__ import annotations

import numpy as np

from site2sim.process import checkpoint_tuning as C

RULE = (
    "vertices inside a border margin: the highest, the lowest, the steepest kept apart, per paint layer "
    "the vertex nearest the middle of where it is strongest plus seeded picks there, then seeded picks "
    "anywhere. weight points: each layer's middle, seeded blends, then seeded picks anywhere"
)


def vertex_cm(build: dict, col: int, row: int, value: int) -> tuple[float, float, float]:
    """engine x, y, z in cm of a vertex as build.json places it. row 0 is north, engine y points south."""
    loc, sc, enc = build["location_cm"], build["scale_cm"], build["height_encoding"]
    x = loc["x"] + col * sc["x"]
    y = loc["y"] + row * sc["y"]
    z = loc["z"] + (int(value) - enc["mid_value"]) * sc["z"] / enc["steps_per_scale"]
    return float(x), float(y), float(z)


def start_block(values: np.ndarray, build: dict) -> dict:
    """where a player starts: over the centre vertex, a fixed height above the ground there, facing north."""
    r, c = (values.shape[0] - 1) // 2, (values.shape[1] - 1) // 2
    x, y, z = vertex_cm(build, c, r, values[r, c])
    return {"location_cm": {"x": x, "y": y, "z": z + C.START_ABOVE_GROUND_CM}, "yaw_deg": C.START_YAW_DEG,
            "ground_cm": z, "vertex": {"col": c, "row": r}}


def slope_deg(values: np.ndarray, build: dict) -> np.ndarray:
    sc, enc = build["scale_cm"], build["height_encoding"]
    z_cm = values.astype(np.float64) * sc["z"] / enc["steps_per_scale"]
    dz_dy, dz_dx = np.gradient(z_cm, sc["y"], sc["x"])
    return np.degrees(np.arctan(np.hypot(dz_dx, dz_dy)))


def _interior(n_rows: int, n_cols: int, margin: int) -> np.ndarray:
    m = np.zeros((n_rows, n_cols), bool)
    m[margin:n_rows - margin, margin:n_cols - margin] = True
    return m


def _middle(cells: np.ndarray) -> tuple[int, int]:
    """the cell nearest the centroid of cells (k x 2 of row, col), the first on a tie."""
    c = cells.mean(axis=0)
    i = int(np.argmin(((cells - c) ** 2).sum(axis=1)))
    return int(cells[i, 0]), int(cells[i, 1])


def _steep(slope: np.ndarray, inside: np.ndarray, count: int, spacing: int) -> list[tuple[int, int]]:
    s = np.where(inside, slope, -np.inf)
    order = np.argsort(-s, axis=None, kind="stable")
    kept: list[tuple[int, int]] = []
    for flat in order:
        if not np.isfinite(s.flat[flat]) or len(kept) == count:
            break
        r, c = divmod(int(flat), s.shape[1])
        if all(max(abs(r - kr), abs(c - kc)) >= spacing for kr, kc in kept):
            kept.append((r, c))
    return kept


class _Picks:
    """named cells in pick order, never the same cell twice."""

    def __init__(self, shape: tuple[int, int]) -> None:
        self.items: list[tuple[str, int, int, str]] = []
        self.used = np.zeros(shape, bool)

    def add(self, name: str, r: int, c: int, why: str) -> bool:
        if self.used[r, c]:
            return False
        self.used[r, c] = True
        self.items.append((name, r, c, why))
        return True

    def seeded(self, rng, cells: np.ndarray, count: int, stem: str, why: str) -> None:
        """up to count unused cells of cells (k x 2), drawn by rng, named stem_001.."""
        free = cells[~self.used[cells[:, 0], cells[:, 1]]] if len(cells) else cells
        if not len(free) or count <= 0:
            return
        pick = rng.choice(len(free), size=min(count, len(free)), replace=False)
        start = sum(1 for n, *_ in self.items if n.startswith(f"{stem}_"))
        for k, i in enumerate(sorted(int(i) for i in pick)):
            self.add(f"{stem}_{start + k + 1:03d}", int(free[i, 0]), int(free[i, 1]), why)


def pick_checkpoints(values: np.ndarray, weights: np.ndarray | None, names: list[str], build: dict,
                     seed: int) -> dict:
    """the checkpoints document for a height image (rows, cols uint16, row 0 north) and paint weights
    (layers, rows, cols uint8, or None), placed by build.json's numbers."""
    n_rows, n_cols = values.shape
    inside = _interior(n_rows, n_cols, C.MARGIN_VERTICES)
    cells_in = np.argwhere(inside)
    rng = np.random.default_rng(seed)
    hp = _Picks(values.shape)
    v_in = np.where(inside, values.astype(np.int64), -1)
    hp.add("high", *map(int, np.unravel_index(int(np.argmax(v_in)), values.shape)), "highest vertex")
    v_in = np.where(inside, values.astype(np.int64), 1 << 20)
    hp.add("low", *map(int, np.unravel_index(int(np.argmin(v_in)), values.shape)), "lowest vertex")
    for k, (r, c) in enumerate(_steep(slope_deg(values, build), inside, C.STEEP_POINTS,
                                      C.STEEP_SPACING_VERTICES)):
        hp.add(f"steep_{k + 1:03d}", r, c, "among the steepest ground")
    middles: dict[str, tuple[int, int]] = {}
    strongest = None
    if weights is not None:
        strongest = np.argmax(weights, axis=0)
        for i, name in enumerate(names):
            cells = np.argwhere(inside & (strongest == i) & (weights[i] > 0))
            if not len(cells):
                continue
            middles[name] = _middle(cells)
            hp.add(f"{name}_middle", *middles[name], f"middle of where {name} is strongest")
            hp.seeded(rng, cells, C.PER_LAYER_HEIGHT_POINTS - 1, name, f"{name} is strongest")
    hp.seeded(rng, cells_in, C.HEIGHT_POINTS - len(hp.items), "any", "seeded pick anywhere")

    wp = _Picks(values.shape)
    if weights is not None:
        for name, (r, c) in middles.items():
            wp.add(f"{name}_middle", r, c, f"middle of where {name} is strongest")
        top = weights.max(axis=0)
        blend = inside & (top <= C.BLEND_MAX_WEIGHT) & ((weights > 0).sum(axis=0) >= 2)
        wp.seeded(rng, np.argwhere(blend), C.BLEND_POINTS, "blend", "layers blend here")
        wp.seeded(rng, cells_in, C.WEIGHT_POINTS - len(wp.items), "any", "seeded pick anywhere")

    def point(name, r, c, why):
        x, y, z = vertex_cm(build, c, r, values[r, c])
        return {"name": name, "col": c, "row": r, "x_cm": x, "y_cm": y, "z_cm": z,
                "value": int(values[r, c]), "why": why}

    heights = [point(*it) for it in hp.items]
    wts = []
    for name, r, c, why in wp.items:
        p = point(name, r, c, why)
        p["weights"] = {n: int(weights[i, r, c]) for i, n in enumerate(names)}
        wts.append(p)
    enc, sc = build["height_encoding"], build["scale_cm"]
    return {
        "schema_version": C.CHECKPOINTS_VERSION,
        "site_id": build["site_id"],
        "engine_axes": build["engine_axes"],
        "rule": RULE,
        "seed": int(seed),
        "height_step_cm": sc["z"] / enc["steps_per_scale"],
        "paint_layers": list(names) if weights is not None else [],
        "heights": heights,
        "weights": wts,
    }
