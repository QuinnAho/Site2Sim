"""engine coordinates: site metres to unreal centimetres with the y flip, and heading to yaw."""

import numpy as np
import pytest

from site2sim.frames.engine_coords import (
    engine_to_site,
    heading_to_yaw,
    site_to_engine,
    yaw_to_heading,
)
from site2sim.frames.site_frame import SiteFrame, geo_to_site


def test_axes_hand_worked():
    # worked by hand: X = east * 100, Y = -north * 100, Z = up * 100
    got = site_to_engine(1.0, 2.0, 3.0)
    print(got)
    assert got == pytest.approx((100.0, -200.0, 300.0))


def test_worked_example_in_engine_units():
    # worked by hand: east 788.34 m -> X 78,834 cm. north 1000.24 m -> Y -100,024 cm.
    # (the lane note says -100,019, which is the due-north distance, see test_site_frame.)
    east, north = geo_to_site(SiteFrame(45.0, 6.0), 45.0090, 6.0100)
    x, y, z = site_to_engine(east, north, 0.0)
    print(f"X={x:.1f} cm, Y={y:.1f} cm, Z={z:.1f} cm")
    assert x == pytest.approx(78_834, abs=1)
    assert y == pytest.approx(-100_024, abs=1)


def test_round_trip_arrays():
    east = np.array([0.0, -12.5, 788.34])
    north = np.array([0.0, 40.0, -1000.24])
    up = np.array([0.0, 1.5, -3.0])
    back = engine_to_site(*site_to_engine(east, north, up))
    print(back)
    for a, b in zip(back, (east, north, up), strict=True):
        assert np.allclose(a, b, atol=1e-12)


@pytest.mark.parametrize(
    "heading, yaw",
    [
        # worked by hand: yaw = heading - 90, wrapped into (-180, 180]
        (0.0, -90.0),
        (90.0, 0.0),
        (180.0, 90.0),
        (270.0, 180.0),
        (360.0, -90.0),
        (-90.0, 180.0),  # -180 is outside the half-open range, so 180
        (45.0, -45.0),
        (315.0, -135.0),  # 225 wraps to -135
    ],
)
def test_heading_to_yaw(heading, yaw):
    got = heading_to_yaw(heading)
    print(f"heading {heading} -> yaw {got}")
    assert got == pytest.approx(yaw)


def test_yaw_to_heading_inverse():
    # worked by hand: heading = yaw + 90 in [0, 360). yaw 180 -> 270, yaw -90 -> 0
    headings = np.array([0.0, 45.0, 90.0, 180.0, 270.0, 359.5])
    back = yaw_to_heading(heading_to_yaw(headings))
    print(back, yaw_to_heading(180.0), yaw_to_heading(-90.0))
    assert np.allclose(back, headings)
    assert yaw_to_heading(180.0) == pytest.approx(270.0)
    assert yaw_to_heading(-90.0) == pytest.approx(0.0)


def test_yaw_array_stays_in_range():
    yaw = heading_to_yaw(np.linspace(-720.0, 720.0, 1441))
    print(yaw.min(), yaw.max())
    assert yaw.min() > -180.0
    assert yaw.max() <= 180.0
