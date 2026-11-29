"""world anchor: two sites on one anchor share one frame and one vertex lattice, so they tile with no seam.

worked by hand where it can be. the place is a neutral public point, not a real site.
"""

import math

import numpy as np
import pyproj
import pytest

from site2sim.frames.anchor import (
    ENGINE_HALF_WORLD_MAX_CM,
    far_corner_m,
    grid_centre,
    pitches_off_lattice,
    snap_first_vertex,
)
from site2sim.frames.engine_coords import CM_PER_M
from site2sim.frames.grid_transform import grid_transform, vertex_xy
from site2sim.frames.site_frame import SiteFrame, geo_to_site, site_to_geo
from site2sim.frames.tuning import ANCHOR_MAX_DISTANCE_M, ANCHOR_MAX_SCALE_ERROR
from site2sim.process.site_grid import site_grid
from site2sim.request import RequestError, geo_bounds, parse_request, request_hash, site_hash

ANCHOR = {"lat": 45.0, "lon": 6.0}
# the example site's latitude, for the seam two frames leave
EXAMPLE_LAT, EXAMPLE_LON = 39.43, -82.54


def request(lat, lon, anchor=ANCHOR, radius=10, pitch=1.0, site_id="tile"):
    d = {"site_id": site_id, "centre": {"lat": lat, "lon": lon}, "radius_m": radius, "pitch_m": pitch,
         "seed": 7, "fetch_margin_m": 3, "modules": {"elevation": "usgs_3dep"}}
    if anchor is not None:
        d["anchor"] = anchor
    return parse_request(d)


def vertices(req):
    """every vertex of the request's grid in site metres, (rows, cols) arrays."""
    g = site_grid(req)
    cols, rows = np.meshgrid(np.arange(g.cols), np.arange(g.rows))
    return g.transform @ (cols + 0.5, rows + 0.5)


def test_snap_by_hand():
    # 22 vertices at 1 m: half is 10.5. a centre at (100.3, -40.8) wants its first vertex at
    # (89.8, -30.3), which snaps to (90, -30), so the middle lands at (100.5, -40.5)
    x0, ytop = snap_first_vertex(100.3, -40.8, 22, 1.0)
    print("first vertex", x0, ytop, "middle", grid_centre(x0, ytop, 22, 1.0))
    assert (x0, ytop) == (90.0, -30.0)
    assert grid_centre(x0, ytop, 22, 1.0) == (100.5, -40.5)
    # at 2.5 m pitch the lattice is every 2.5 m
    assert snap_first_vertex(10.0, 0.0, 5, 2.5) == (5.0, 5.0)


def test_far_corner_by_hand():
    # a 3-4-5 triangle: middle at (2, 3), half 1, far corner at (3, 4), 5 m out
    assert far_corner_m(2.0, -3.0, 1.0) == 5.0


def test_no_anchor_is_the_old_frame_and_grid():
    req = request(45.1, 6.1, anchor=None)
    n = req.layout.vertices
    print("vertices", n, "centre", req.centre_m, "first", req.first_vertex_m)
    assert req.frame == SiteFrame(45.1, 6.1)
    assert req.centre_m == (0.0, 0.0)
    assert req.first_vertex_m == vertex_xy(n, 1.0, 0, 0)
    assert site_grid(req).transform == grid_transform(n, 1.0)
    assert "anchor" not in req.to_dict()


def test_anchor_changes_the_hashes_and_no_anchor_keeps_them():
    plain = request(45.001, 6.001, anchor=None)
    anchored = request(45.001, 6.001)
    assert request_hash(plain) != request_hash(anchored)
    assert site_hash(plain) != site_hash(anchored)
    # a request without the key hashes as it always did: the canonical text has no anchor in it
    assert request_hash(parse_request(plain.to_dict())) == request_hash(plain)


def test_the_frame_is_the_anchors_and_the_grid_sits_at_the_offset():
    req = request(45.001, 6.002)
    e, n = geo_to_site(req.frame, 45.001, 6.002)
    print("site centre in the anchor's frame", e, n, "grid middle", req.centre_m)
    assert req.frame == SiteFrame(45.0, 6.0)
    # the middle is the centre snapped, under half a pitch away per axis
    assert abs(req.centre_m[0] - e) <= 0.5 and abs(req.centre_m[1] - n) <= 0.5
    x0, ytop = req.first_vertex_m
    assert pitches_off_lattice(x0, 1.0) == 0.0 and pitches_off_lattice(ytop, 1.0) == 0.0


def test_two_neighbours_tile_with_no_seam():
    a = request(45.001, 6.002, site_id="tile_a")
    n, p = a.layout.vertices, a.pitch_m
    width = (n - 1) * p
    # b's centre one grid width east of a's, written in lat and lon as a person would
    lat_b, lon_b = site_to_geo(a.frame, a.centre_m[0] + width, a.centre_m[1])
    b = request(float(lat_b), float(lon_b), site_id="tile_b")
    print("a middle", a.centre_m, "b middle", b.centre_m, "width", width)
    assert b.frame.crs == a.frame.crs
    xa, ya = vertices(a)
    xb, yb = vertices(b)
    # both lattices are whole metres from the anchor, exactly
    for x in (xa, ya, xb, yb):
        assert np.all(np.round(x / p) * p == x)
    # a's east column and b's west column are the same points
    print("a east edge x", xa[0, -1], "b west edge x", xb[0, 0])
    assert np.array_equal(xa[:, -1], xb[:, 0]) and np.array_equal(ya[:, -1], yb[:, 0])
    # a point's site metres agree in both to 1 mm: the same frame, so the same numbers
    pa = geo_to_site(a.frame, 45.0012, 6.0023)
    pb = geo_to_site(b.frame, 45.0012, 6.0023)
    d = math.hypot(pa[0] - pb[0], pa[1] - pb[1])
    print("one point in both frames", pa, pb, "apart", d)
    assert d < 0.001


def test_another_pitch_is_another_lattice():
    a = request(45.001, 6.002)
    c = request(45.001, 6.002, pitch=0.7, site_id="tile_c")
    xc, yc = vertices(c)
    off = float(np.max(np.abs(xc / a.pitch_m - np.round(xc / a.pitch_m))))
    print("pitch 0.7 vertices off the 1 m lattice by up to", off, "pitches")
    # on purpose: a site with another pitch does not tile with the 1 m ones
    assert off > 0.1


def test_the_fetch_window_still_covers_the_grid_with_its_margin():
    req = request(45.01, 6.02)
    lon0, lat0, lon1, lat1 = geo_bounds(req.frame, req.fetch_half_m, centre=req.centre_m)
    x0, ytop = req.first_vertex_m
    span = (req.layout.vertices - 1) * req.pitch_m
    m = req.fetch_margin_m
    corners_e = np.array([x0 - m, x0 + span + m, x0 + span + m, x0 - m])
    corners_n = np.array([ytop + m, ytop + m, ytop - span - m, ytop - span - m])
    lat, lon = site_to_geo(req.frame, corners_e, corners_n)
    print("window", (lon0, lat0, lon1, lat1), "grid corners plus margin", list(zip(lon, lat, strict=True)))
    tol = 1e-12
    assert np.all((lon >= lon0 - tol) & (lon <= lon1 + tol) & (lat >= lat0 - tol) & (lat <= lat1 + tol))


def test_out_of_the_limit_says_the_distance_and_the_limit():
    # 0.4 degrees of latitude is about 44 km north of the anchor
    with pytest.raises(RequestError, match=r"far corner is \d+ m from its anchor, the limit is 25000 m"):
        request(45.4, 6.0)


def test_bad_anchor_is_a_request_error():
    for bad in ({"lat": 45.0}, {"lat": 95.0, "lon": 6.0}, {"lat": "45", "lon": 6.0}, [45.0, 6.0]):
        with pytest.raises(RequestError):
            request(45.0, 6.0, anchor=bad)


def test_the_limit_holds_the_scale_and_the_engine_bound():
    frame = SiteFrame(EXAMPLE_LAT, EXAMPLE_LON)
    # proj's own scale factor at the limit, east and north of the anchor
    proj = pyproj.Proj(frame.crs)
    worst = 0.0
    for e, n in ((ANCHOR_MAX_DISTANCE_M, 0.0), (0.0, ANCHOR_MAX_DISTANCE_M)):
        lat, lon = site_to_geo(frame, e, n)
        f = proj.get_factors(lon, lat)
        worst = max(worst, abs(f.meridional_scale - 1), abs(f.parallel_scale - 1))
    # by hand: 25 km / 6371 km squared, halved, is 7.7e-6
    print("scale error at the limit", worst, "budget", ANCHOR_MAX_SCALE_ERROR)
    assert 7.0e-6 < worst < ANCHOR_MAX_SCALE_ERROR
    far_cm = ANCHOR_MAX_DISTANCE_M * CM_PER_M
    print("far corner at the limit", far_cm, "cm, engine half world", ENGINE_HALF_WORLD_MAX_CM, "cm")
    assert far_cm < ENGINE_HALF_WORLD_MAX_CM


def test_offset_alone_leaves_a_seam_one_frame_does_not():
    # two 2 km sites 2 km apart at the example latitude, each on its own frame, put side by side by the
    # offset between their centres. the frames disagree by the meridian convergence, so the shared edge
    # does not meet. by hand: 2 km east is 4.06e-4 rad of longitude, times sin(39.43) is 2.58e-4 rad of
    # turn about b's centre, so the edge's middle, 1 km from it, is 0.26 m off and a corner, 1.41 km
    # from it, 0.365 m
    fa = SiteFrame(EXAMPLE_LAT, EXAMPLE_LON)
    lat_b, lon_b = site_to_geo(fa, 2000.0, 0.0)
    fb = SiteFrame(float(lat_b), float(lon_b))
    off_e, off_n = geo_to_site(fa, fb.lat0, fb.lon0)
    edge_n = np.linspace(-1000.0, 1000.0, 201)
    edge_e = np.full_like(edge_n, 1000.0)
    lat, lon = site_to_geo(fa, edge_e, edge_n)
    be, bn = geo_to_site(fb, lat, lon)
    seam = np.hypot(be - (edge_e - off_e), bn - (edge_n - off_n))
    print(f"offset ({off_e:.3f}, {off_n:.3f}) m, seam on the shared edge max {seam.max():.3f} m, "
          f"at the middle {seam[100]:.4f} m")
    assert 0.25 < seam[100] < 0.27 and 0.355 < seam.max() < 0.375
    # on one anchor the edge is the same numbers in both sites, so the seam is zero by construction
