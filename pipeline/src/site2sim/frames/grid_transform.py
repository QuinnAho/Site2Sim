"""grid transform: a raster whose pixel centres sit exactly on the landscape vertices.

the grid is centred on the site origin and row 0 is the north edge, the usual north-up raster.
a site on a world anchor gives its own first vertex instead (transform_at), off the origin.
"""

from __future__ import annotations

from rasterio.transform import Affine


def first_vertex(cols: int, pitch_m: float, rows: int | None = None) -> tuple[float, float]:
    """site (east, north) of vertex (0, 0), the north-west corner, of a grid centred on the origin."""
    rows = cols if rows is None else rows
    _check(cols, rows, pitch_m)
    return _origin(cols, rows, pitch_m)


def _origin(cols: int, rows: int, pitch_m: float) -> tuple[float, float]:
    # the first vertex (north-west), not the raster corner
    x0 = -(cols - 1) / 2 * pitch_m
    ytop = (rows - 1) / 2 * pitch_m
    return x0, ytop


def _check(cols: int, rows: int, pitch_m: float) -> None:
    if cols < 2 or rows < 2:
        raise ValueError("a grid needs at least 2 vertices per axis")
    if pitch_m <= 0:
        raise ValueError("pitch must be positive")


def grid_transform(cols: int, pitch_m: float, rows: int | None = None) -> Affine:
    """the affine for `cols` x `rows` vertices at `pitch_m`, in site metres."""
    rows = cols if rows is None else rows
    _check(cols, rows, pitch_m)
    return transform_at(*_origin(cols, rows, pitch_m), pitch_m)


def transform_at(x0: float, ytop: float, pitch_m: float) -> Affine:
    """the affine of a north-up grid whose first vertex (north-west) is at (x0, ytop) site metres."""
    if pitch_m <= 0:
        raise ValueError("pitch must be positive")
    # the affine maps pixel corners, so the corner sits half a pixel out from the first vertex.
    # that half pixel is the one thing that must never drift.
    return Affine(pitch_m, 0.0, x0 - pitch_m / 2, 0.0, -pitch_m, ytop + pitch_m / 2)


def vertex_xy(cols: int, pitch_m: float, i, j, rows: int | None = None):
    """site (east, north) of vertex column i, row j. scalars or arrays."""
    rows = cols if rows is None else rows
    _check(cols, rows, pitch_m)
    x0, ytop = _origin(cols, rows, pitch_m)
    return x0 + i * pitch_m, ytop - j * pitch_m
