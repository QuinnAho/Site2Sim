"""usgs_3dhp: the query address, the paging rule, a saved reply parsed, stable bytes, the failures."""

import json
import urllib.parse

import pytest
from fetch_helpers import FIXTURES, small_request

from site2sim.cli import main
from site2sim.fetch import FetchError, run_slot
from site2sim.fetch import usgs_3dhp as m
from site2sim.request import parse_request

BOX = (-82.5546133, 39.4186682, -82.5253867, 39.4413309)


def saved(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def feat(i, **props):
    return {"type": "Feature", "id": i, "geometry": None, "properties": props}


def req_for():
    return parse_request(small_request(modules={"hydrography": "usgs_3dhp"}))


def fake_service(layers, monkeypatch, page=2):
    """a service that pages like arcgis: honours resultOffset and resultRecordCount."""
    calls = []

    def get_json(url):
        calls.append(url)
        if url.endswith("?f=pjson"):
            return {"copyrightText": "Credits: test, refreshed once."}
        u = urllib.parse.urlparse(url)
        q = urllib.parse.parse_qs(u.query)
        layer = int(u.path.split("/")[-2])
        feats = sorted(layers[layer], key=lambda f: f["id"])
        off, n = int(q["resultOffset"][0]), int(q["resultRecordCount"][0])
        reply = {"type": "FeatureCollection", "features": feats[off : off + n]}
        if off + n < len(feats):
            reply["exceededTransferLimit"] = True
        return reply

    monkeypatch.setattr(m, "get_json", get_json)
    monkeypatch.setattr(m, "ARCGIS_PAGE_SIZE", page)
    return calls


def test_query_url_has_the_window_and_the_page():
    url = m.query_url(50, BOX, 2500)
    print(url)
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    assert url.startswith("https://hydro.nationalmap.gov/arcgis/rest/services/3DHP_all/MapServer/50/query?")
    # worked by hand: west, south, east, north to 7 decimals, as the service wants for an envelope
    assert q["geometry"] == ["-82.5546133,39.4186682,-82.5253867,39.4413309"]
    assert q["inSR"] == ["4326"] and q["outSR"] == ["4326"] and q["f"] == ["geojson"]
    assert q["resultOffset"] == ["2500"] and q["orderByFields"] == ["OBJECTID"]
    assert m.query_url(60, BOX).split("/MapServer/")[1].startswith("60/query")


def test_paging_asks_until_nothing_is_left(monkeypatch):
    # worked by hand: 5 features, 2 per page: offsets 0, 2, 4 give 2 + 2 + 1, three calls
    calls = fake_service({50: [feat(i) for i in (9, 3, 7, 1, 5)]}, monkeypatch)
    got = m.fetch_layer(50, BOX)
    offsets = [urllib.parse.parse_qs(urllib.parse.urlparse(c).query)["resultOffset"][0] for c in calls]
    print([f["id"] for f in got], offsets)
    assert [f["id"] for f in got] == [1, 3, 5, 7, 9]
    assert offsets == ["0", "2", "4"]


def test_exactly_full_last_page_still_ends(monkeypatch):
    # 4 features, 2 per page: the second page is full but the service does not flag more
    calls = fake_service({50: [feat(i) for i in range(4)]}, monkeypatch)
    assert len(m.fetch_layer(50, BOX)) == 4
    assert len(calls) == 2


def test_zero_features_is_a_valid_answer(monkeypatch):
    fake_service({50: [], 60: []}, monkeypatch)
    assert m.fetch_layer(50, BOX) == []


def test_saved_replies_parse_and_record(tmp_path, monkeypatch):
    fl, wb = saved("3dhp_flowline_hocking_hills.json"), saved("3dhp_waterbody_hocking_hills.json")
    fake_service({50: fl["features"], 60: wb["features"]}, monkeypatch, page=2500)
    out = tmp_path / "out"
    out.mkdir()
    rec = m.fetch(req_for(), out)
    print(rec.extra["feature_counts"], rec.extra["feature_types"], [f.name for f in rec.files])
    # worked by hand: the flowline fixture keeps 4 features, the waterbody fixture all 3
    assert rec.extra["feature_counts"] == {"flowlines": 4, "waterbodies": 3}
    assert rec.extra["feature_types"]["waterbodies"] == {"Lake": 3}
    assert [f.name for f in rec.files] == ["flowlines.geojson", "waterbodies.geojson"]
    assert rec.source.license == "public domain" and rec.source.credit and rec.source.license_url
    assert rec.source.release == "Credits: test, refreshed once."
    assert rec.native["crs"] == "EPSG:4326"
    got = json.loads((out / "waterbodies.geojson").read_bytes())["features"]
    assert "Hocking Hills Reservoir" in {f["properties"]["gnisidlabel"] for f in got}


def test_output_bytes_are_stable():
    a = m.collection_bytes([feat(1), feat(2, b=1, a=2)])
    print(a)
    # worked by hand: sorted keys, no spaces, one feature per line
    want = (
        b'{"type":"FeatureCollection","features":[\n'
        b'{"geometry":null,"id":1,"properties":{},"type":"Feature"},\n'
        b'{"geometry":null,"id":2,"properties":{"a":2,"b":1},"type":"Feature"}\n'
        b"]}\n"
    )
    assert a == want
    assert json.loads(m.collection_bytes([]))["features"] == []


def test_rerun_gives_the_same_hashes(sites, monkeypatch):
    fl, wb = saved("3dhp_flowline_hocking_hills.json"), saved("3dhp_waterbody_hocking_hills.json")
    fake_service({50: fl["features"], 60: wb["features"]}, monkeypatch, page=2500)
    r1, _ = run_slot(req_for(), "hydrography")
    # the second run gets the features in the other order
    fake_service({50: fl["features"][::-1], 60: wb["features"][::-1]}, monkeypatch, page=2500)
    r2, _ = run_slot(req_for(), "hydrography")
    print([f.sha256[:12] for f in r1.files], [f.sha256[:12] for f in r2.files])
    assert [f.sha256 for f in r1.files] == [f.sha256 for f in r2.files]


def test_error_reply_fails_and_leaves_nothing(sites, monkeypatch):
    # arcgis answers an error with http 200 and an error object
    def reply(url):
        return {"copyrightText": "c"} if url.endswith("f=pjson") else {"error": {"code": 400}}

    monkeypatch.setattr(m, "get_json", reply)
    with pytest.raises(FetchError, match="service error") as e:
        run_slot(req_for(), "hydrography")
    print(e.value)
    assert not (sites / "test_site").exists()


def test_other_loud_failures(monkeypatch):
    monkeypatch.setattr(m, "get_json", lambda url: {"hello": 1})
    with pytest.raises(FetchError, match="not a feature collection"):
        m.fetch_layer(50, BOX)
    more = {"type": "FeatureCollection", "features": [], "exceededTransferLimit": True}
    monkeypatch.setattr(m, "get_json", lambda url: more)
    with pytest.raises(FetchError, match="empty page"):
        m.fetch_layer(50, BOX)
    # a service that never says done stops at the page cap
    never = {"type": "FeatureCollection", "features": [feat(1)], "exceededTransferLimit": True}
    monkeypatch.setattr(m, "get_json", lambda url: never)
    monkeypatch.setattr(m, "ARCGIS_MAX_PAGES", 5)
    with pytest.raises(FetchError, match="more after 5 pages"):
        m.fetch_layer(50, BOX)
    monkeypatch.setattr(m, "get_json", lambda url: {})
    with pytest.raises(FetchError, match="no credit text"):
        m.service_credit()


def test_duplicate_feature_fails(monkeypatch):
    # the same id on two pages means the paging order broke
    pages = [
        {"type": "FeatureCollection", "features": [feat(1)], "exceededTransferLimit": True},
        {"type": "FeatureCollection", "features": [feat(1)]},
    ]
    monkeypatch.setattr(m, "get_json", lambda url: pages.pop(0))
    with pytest.raises(FetchError, match="twice"):
        m.fetch_layer(50, BOX)


def test_command_line(tmp_path, sites, monkeypatch, capsys):
    fl, wb = saved("3dhp_flowline_hocking_hills.json"), saved("3dhp_waterbody_hocking_hills.json")
    fake_service({50: fl["features"], 60: wb["features"]}, monkeypatch, page=2500)
    p = tmp_path / "r.json"
    p.write_text(json.dumps(small_request(modules={"hydrography": "usgs_3dhp"})), encoding="utf-8")
    code = main(["fetch", str(p), "--slot", "hydrography"])
    out = capsys.readouterr().out
    print(out)
    assert code == 0 and "ok   hydrography: usgs_3dhp" in out
    assert (sites / "test_site" / "raw" / "hydrography" / "fetch.json").exists()
