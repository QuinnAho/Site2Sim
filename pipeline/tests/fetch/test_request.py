"""request: reading the example, the derived squares, the hash, and the fetch window's bounds."""

import json

import pytest
from fetch_helpers import ROOT, small_request

from site2sim.request import RequestError, geo_bounds, load_request, parse_request, request_hash, site_hash

EXAMPLE = ROOT / "examples" / "hocking_hills.json"


def test_example_request_reads():
    # worked by hand: radius 1000 m at 1 m is 2000 quads wanted, the smallest world partition layout
    # is 16 components x 2 sections x 63 quads = 2016 quads, 2017 vertices. the square is
    # 2016 / 2 = 1008 m each way, and with the 250 m margin the fetch square is 1258 m each way
    req = load_request(EXAMPLE)
    print(req, req.layout, req.layout.vertices, req.site_half_m, req.fetch_half_m)
    assert req.site_id == "hocking_hills"
    assert (req.frame.lat0, req.frame.lon0) == (39.43, -82.54)
    assert req.layout.vertices == 2017
    assert req.site_half_m == 1008.0
    assert req.fetch_half_m == 1258.0
    assert req.modules == {
        "biome": "landfire_evt",
        "canopy": "meta_chm_v2",
        "elevation": "usgs_3dep",
        "forest_type": "usfs_bigmap",
        "hydrography": "usgs_3dhp",
        "imagery": "naip_usgs",
        "ref_elevation": "copernicus_glo30",
        "vectors": "overture",
    }


def test_fetch_window_bounds_worked_by_hand():
    # worked by hand at 39.43 N, grs80/wgs84 a = 6,378,137, e2 = 0.00669438:
    # sin 39.43 = 0.6351346, e2 sin2 = 0.0027005, meridian radius M = a(1-e2) / (1-e2 sin2)^1.5
    # = 6,335,439.3 / 0.9959520 = 6,361,190 m. 1258 / M = 1.977611e-4 rad = 0.0113309 deg,
    # so the north edge, at its middle on the meridian, is 39.4413309.
    # the south corners sit lower than 39.43 - 0.0113309 by tan(phi) E^2 / (2 M N)
    # = 0.8223 * 1258^2 / (2 * 6,361,190 * 6,386,771) = 1.60e-8 rad = 0.0000009 deg, so 39.4186682.
    # longitude is widest at the north corners: N cos(39.4413309) = 6,386,771 * 0.7722756
    # = 4,932,338 m, 1258 / that = 2.55052e-4 rad = 0.0146134 deg, so -82.5546134 and -82.5253866
    req = load_request(EXAMPLE)
    w, s, e, n = geo_bounds(req.frame, req.fetch_half_m)
    print(f"fetch window lon {w:.7f}..{e:.7f} lat {s:.7f}..{n:.7f}")
    assert n == pytest.approx(39.4413309, abs=2e-7)
    assert s == pytest.approx(39.4186682, abs=2e-7)
    assert w == pytest.approx(-82.5546134, abs=2e-7)
    assert e == pytest.approx(-82.5253866, abs=2e-7)


def test_corners_alone_miss_the_edge_middle():
    # worked by hand: the north corners sit 0.0000009 deg below the north edge's middle (as above),
    # so a box from the four corners alone would cut a thin strip off the window
    req = load_request(EXAMPLE)
    n_edges = geo_bounds(req.frame, req.fetch_half_m)[3]
    n_corners = geo_bounds(req.frame, req.fetch_half_m, n=2)[3]
    print(f"north edge {n_edges:.8f}, corners only {n_corners:.8f}")
    assert n_edges - n_corners == pytest.approx(9.2e-7, abs=1e-7)


def test_hash_ignores_key_order_and_int_vs_float():
    # worked by hand: 1000 and 1000.0 both read as 1000.0, and the canonical json sorts keys
    a = parse_request(small_request(radius_m=10))
    b = parse_request(dict(reversed(list(small_request(radius_m=10.0).items()))))
    c = parse_request(small_request(seed=8))
    print(request_hash(a), request_hash(c))
    assert request_hash(a) == request_hash(b)
    assert request_hash(a) != request_hash(c)
    assert len(request_hash(a)) == 64


def test_site_hash_is_geometry_only():
    a = parse_request(small_request(radius_m=10))
    b = parse_request(dict(reversed(list(small_request(radius_m=10.0).items()))))
    print(site_hash(a))
    assert site_hash(a) == site_hash(b)
    assert len(site_hash(a)) == 64
    assert site_hash(a) != request_hash(a)
    # geometry moves it
    assert site_hash(a) != site_hash(parse_request(small_request(fetch_margin_m=99)))
    assert site_hash(a) != site_hash(parse_request(small_request(centre={"lat": 39.5, "lon": -82.5})))
    # seed and modules do not
    assert site_hash(a) == site_hash(parse_request(small_request(seed=8)))
    assert site_hash(a) == site_hash(parse_request(small_request(modules={"elevation": "x", "canopy": "y"})))


def test_margin_defaults_when_absent():
    # worked by hand: the default margin is 250 m (fetch tuning), so 10.5 + 250 = 260.5
    d = small_request()
    del d["fetch_margin_m"]
    req = parse_request(d)
    print(req.fetch_margin_m, req.fetch_half_m)
    assert req.fetch_margin_m == 250.0
    assert req.fetch_half_m == 260.5


@pytest.mark.parametrize(
    "change, words",
    [
        ({"site_id": "Hocking Hills"}, "site_id"),
        ({"radius_m": -5}, "radius_m"),
        ({"pitch_m": "1"}, "pitch_m"),
        ({"seed": 1.5}, "seed"),
        ({"fetch_margin_m": -1}, "fetch_margin_m"),
        ({"modules": {}}, "modules"),
        ({"centre": {"lat": 95.0, "lon": 6.0}}, "latitude"),
        ({"colour": "red"}, "unknown keys"),
        ({"radius_m": 20000}, "layout"),
    ],
)
def test_bad_requests_fail_with_the_reason(change, words):
    with pytest.raises(RequestError) as e:
        parse_request(small_request(**change))
    print(change, "->", e.value)
    assert words in str(e.value)


def test_missing_key_and_bad_file(tmp_path):
    d = small_request()
    del d["seed"]
    with pytest.raises(RequestError, match="missing keys"):
        parse_request(d)
    p = tmp_path / "broken.json"
    p.write_text("{not json", encoding="utf-8")
    with pytest.raises(RequestError, match="cannot read request"):
        load_request(p)
    p.write_text(json.dumps(small_request()), encoding="utf-8")
    assert load_request(p).site_id == "test_site"
