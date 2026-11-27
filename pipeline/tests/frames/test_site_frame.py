"""site frame: the projection string and the two transforms, checked against hand-worked values."""

import numpy as np
import pytest

from site2sim.frames.site_frame import SiteFrame, geo_to_site, site_to_geo

# a neutral public point, not a real site
FRAME = SiteFrame(45.0, 6.0)


def test_crs_string_has_the_rounded_centre():
    # worked by hand: 45.12345678 rounds to 45.123457, 6.98765432 rounds to 6.987654
    frame = SiteFrame(45.12345678, 6.98765432)
    print(frame.crs)
    assert frame.lat0 == 45.123457
    assert frame.lon0 == 6.987654
    assert frame.crs == (
        "+proj=tmerc +lat_0=45.123457 +lon_0=6.987654 +k=1 +x_0=0 +y_0=0 "
        "+datum=WGS84 +units=m +no_defs +type=crs"
    )


def test_centre_maps_to_zero():
    # worked by hand: the projection origin is the centre, and x_0 = y_0 = 0
    east, north = geo_to_site(FRAME, 45.0, 6.0)
    print(f"centre -> east={east:.9f} north={north:.9f}")
    assert abs(east) < 1e-6
    assert abs(north) < 1e-6


def test_due_north_is_the_meridian_arc():
    # worked by hand: meridian radius at 45.0045 N is a(1-e2)/(1-e2 sin2)^1.5
    # = 6,335,439 / 0.994983 = 6,367,386 m, times radians(0.0090) = 0.000157080 gives 1000.19 m
    east, north = geo_to_site(FRAME, 45.0090, 6.0)
    print(f"0.0090 deg north -> east={east:.4f} north={north:.4f}")
    assert abs(east) < 1e-3
    assert north == pytest.approx(1000.19, abs=0.01)


def test_worked_example_north_east():
    # worked by hand at 45.009 N: prime vertical radius N = a / sqrt(1 - e2 sin2) = 6,388,840 m,
    # cos(45.009) = 0.706996, so east = radians(0.0100) * N * cos = 0.000174533 * 4,516,880 = 788.34 m.
    # north is the meridian arc 1000.19 m plus the tm curvature term N sin cos dlon^2 / 2
    # = 6,388,840 * 0.5000 * 3.0462e-8 / 2 = 0.049 m, so 1000.24 m (not 1000.19, that is due north only).
    east, north = geo_to_site(FRAME, 45.0090, 6.0100)
    print(f"worked example -> east={east:.4f} north={north:.4f}")
    assert east == pytest.approx(788.34, abs=0.01)
    assert north == pytest.approx(1000.24, abs=0.01)


def test_round_trip_is_exact_to_a_micrometre():
    # worked by hand: tm forward then inverse is exact to well under a millimetre at a few km
    east = np.array([-1500.0, 0.0, 788.34, 2500.0])
    north = np.array([1200.0, -3000.0, 1000.24, 0.0])
    lat, lon = site_to_geo(FRAME, east, north)
    east2, north2 = geo_to_site(FRAME, lat, lon)
    err = max(np.max(np.abs(east2 - east)), np.max(np.abs(north2 - north)))
    print(f"round trip max error {err:.3e} m")
    assert err < 1e-6


def test_centre_out_of_range_is_refused():
    with pytest.raises(ValueError):
        SiteFrame(91.0, 6.0)
    with pytest.raises(ValueError):
        SiteFrame(45.0, 181.0)
