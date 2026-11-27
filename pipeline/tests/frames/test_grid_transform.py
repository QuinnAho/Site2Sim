"""grid transform: pixel centres sit on landscape vertices, centred on the origin, north up."""

import pytest
from rasterio.transform import Affine

from site2sim.frames.grid_transform import grid_transform, vertex_xy


def pixel_centre(t: Affine, i: int, j: int) -> tuple[float, float]:
    # i is the column, j the row. the centre of pixel (i, j) is at (i + 0.5, j + 0.5) in pixel space.
    return t @ (i + 0.5, j + 0.5)


def test_2017_at_1m_coefficients():
    # worked by hand: x0 = -(2016 / 2) * 1 = -1008, ytop = +1008.
    # the transform's corner is half a pixel out: (-1008.5, 1008.5), pitch 1, y down.
    t = grid_transform(2017, 1.0)
    print(t)
    assert t == Affine(1.0, 0.0, -1008.5, 0.0, -1.0, 1008.5)


@pytest.mark.parametrize(
    "i, j, want",
    [
        # worked by hand: vertex (i, j) is (-1008 + i, 1008 - j)
        (0, 0, (-1008.0, 1008.0)),  # north-west
        (2016, 0, (1008.0, 1008.0)),  # north-east
        (0, 2016, (-1008.0, -1008.0)),  # south-west
        (2016, 2016, (1008.0, -1008.0)),  # south-east
        (1008, 1008, (0.0, 0.0)),  # centre
    ],
)
def test_2017_pixel_centres_are_vertices(i, j, want):
    t = grid_transform(2017, 1.0)
    got = pixel_centre(t, i, j)
    print(f"pixel ({i}, {j}) centre {got}, vertex {vertex_xy(2017, 1.0, i, j)}, want {want}")
    assert got == pytest.approx(want, abs=1e-9)
    assert vertex_xy(2017, 1.0, i, j) == pytest.approx(want, abs=1e-9)


def test_pitch_2_small_grid():
    # worked by hand: n = 3, p = 2. x0 = -(2 / 2) * 2 = -2, ytop = 2, corner (-3, 3).
    # pixel (2, 1) centre: x = -2 + 2 * 2 = 2, y = 2 - 1 * 2 = 0
    t = grid_transform(3, 2.0)
    print(t, pixel_centre(t, 2, 1))
    assert t == Affine(2.0, 0.0, -3.0, 0.0, -2.0, 3.0)
    assert pixel_centre(t, 2, 1) == pytest.approx((2.0, 0.0))


def test_non_square_grid():
    # worked by hand: 5 columns, 3 rows at 1 m. x0 = -2, ytop = +1, corner (-2.5, 1.5).
    t = grid_transform(5, 1.0, rows=3)
    print(t)
    assert t == Affine(1.0, 0.0, -2.5, 0.0, -1.0, 1.5)
    assert pixel_centre(t, 4, 2) == pytest.approx((2.0, -1.0))


def test_bad_inputs_are_refused():
    with pytest.raises(ValueError):
        grid_transform(1, 1.0)
    with pytest.raises(ValueError):
        grid_transform(2017, 0.0)
