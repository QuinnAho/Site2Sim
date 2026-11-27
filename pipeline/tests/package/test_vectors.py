"""vectors: clipped to the site square in site metres, attributes kept, rows in order, same bytes on a
rerun. the overture files here are synthetic: no real overture rows go in git."""

import json

import numpy as np
import pyarrow.parquet as pq
import pyproj
import pytest
import shapely
from pkg_helpers import (
    OVERTURE_FILES,
    json_writer,
    small_request,
    synthetic_overture_rows,
    write_overture,
    write_raw,
    write_slot,
)

from site2sim.fetch import file_sha256
from site2sim.process import run_process
from site2sim.process.site_grid import site_grid
from site2sim.process.vector_grid import clip_to_square, read_site_vector

MODULES = {"elevation": "usgs_3dep", "vectors": "overture"}


def test_clip_keeps_the_inside_part_of_the_same_dimension():
    h = 10.0
    # a 4 x 2 box straddling the east edge keeps its west half: 2 x 2 = 4 m2
    cut = clip_to_square(shapely.box(8, -1, 12, 1), h)
    print(cut.wkt, cut.area)
    assert cut.area == pytest.approx(4.0)
    # a box that only touches the edge from outside leaves a line, which is dropped
    assert clip_to_square(shapely.box(10, 0, 12, 2), h) is None
    assert clip_to_square(shapely.box(20, 0, 22, 2), h) is None
    # a line across the whole square keeps 20 m
    line = clip_to_square(shapely.LineString([(-30, 0), (30, 0)]), h)
    print(line.wkt)
    assert line.length == pytest.approx(20.0)
    # a bow tie is repaired before the cut: two triangles of 1 m2 each
    bow = clip_to_square(shapely.Polygon([(0, 0), (2, 2), (2, 0), (0, 2)]), h)
    print(bow.wkt, bow.area)
    assert bow.is_valid and bow.area == pytest.approx(2.0)


@pytest.fixture
def built(tmp_path):
    req = small_request(modules=MODULES)
    write_raw(tmp_path, req)
    write_overture(tmp_path, req)
    return req, run_process(req, root=tmp_path)


def test_overture_files_land_in_site_metres_clipped_and_sorted(built):
    req, res = built
    h = req.site_half_m
    counts = {v.vf.id: (v.vf.features_raw, v.vf.features_kept) for v in res.vectors}
    print(counts)
    # building: inside, cut, outside, touching -> 2 kept. segment: 1 crossing. the rest are empty
    assert counts["building"] == (4, 2) and counts["segment"] == (1, 1) and counts["water"] == (0, 0)
    t, geoms, meta = read_site_vector(res.site / "layers" / "vectors" / "building.parquet")
    print(t.column("id").to_pylist(), [g.wkt for g in geoms], t.column("bbox").to_pylist())
    assert t.column("id").to_pylist() == ["b1", "b2"]
    assert t.column("names").to_pylist() == [{"primary": "inside"}, {"primary": "cut"}]
    assert t.column("sources").to_pylist()[0] == [{"dataset": "test", "license": "CC0"}]
    # b1 was the box (-3, -3, -1, -1) in site metres, through lon/lat and back: millimetres at most
    assert np.allclose(shapely.bounds(geoms[0]), [-3, -3, -1, -1], atol=1e-3)
    # b2 was (h - 2, -1, h + 2, 1), cut at the east edge
    assert np.allclose(shapely.bounds(geoms[1]), [h - 2, -1, h, 1], atol=1e-3)
    # the covering column is recomputed in the site frame
    assert t.column("bbox").to_pylist()[1]["xmax"] == pytest.approx(h, abs=1e-3)
    col = meta["columns"]["geometry"]
    assert pyproj.CRS.from_json_dict(col["crs"]).equals(pyproj.CRS(site_grid(req).crs))
    assert col["encoding"] == "WKB" and col["geometry_types"] == ["Polygon"]


def test_manifest_lists_each_vector_file(built):
    req, res = built
    m = json.loads((res.site / "site.json").read_text(encoding="utf-8"))
    ids = [v["id"] for v in m["vectors"]]
    print(ids, m["vectors"][0]["features"])
    assert ids == list(OVERTURE_FILES)
    seg = next(v for v in m["vectors"] if v["id"] == "segment")
    assert seg["features"] == {"raw": 1, "kept": 1}
    assert seg["raw"]["file"] == "raw/vectors/segment.parquet"
    assert seg["sha256"] == file_sha256(res.site / seg["file"])


def test_a_rerun_gives_the_same_bytes(built, tmp_path):
    req, res = built
    first = {v.file: v.sha256 for v in res.vectors}
    again = {v.file: v.sha256 for v in run_process(req, root=res.site.parent).vectors}
    print(list(first.values())[:2], list(again.values())[:2])
    assert first == again


def test_geojson_hydrography_is_clipped_with_its_properties(tmp_path):
    from pkg_helpers import lonlat

    req = small_request(modules={"elevation": "usgs_3dep", "hydrography": "usgs_3dhp"})
    write_raw(tmp_path, req)
    h = req.site_half_m

    def fc(feats):
        return {"type": "FeatureCollection", "features": feats}

    line = lonlat(req, shapely.LineString([(0, -2 * h), (0, 2 * h)]))
    feats = [
        {"type": "Feature", "properties": {"OBJECTID": 9, "gnisidlabel": "far creek"},
         "geometry": shapely.geometry.mapping(lonlat(req, shapely.Point(5 * h, 0).buffer(1).exterior))},
        {"type": "Feature", "properties": {"OBJECTID": 3, "gnisidlabel": "test creek"},
         "geometry": shapely.geometry.mapping(line)},
    ]
    write_slot(tmp_path, req, "hydrography", "usgs_3dhp", {
        "flowlines.geojson": json_writer(fc(feats)), "waterbodies.geojson": json_writer(fc([])),
    })
    res = run_process(req, root=tmp_path)
    counts = {v.vf.id: (v.vf.features_raw, v.vf.features_kept) for v in res.vectors}
    t = pq.read_table(res.site / "layers" / "vectors" / "flowlines.parquet")
    print(counts, t.to_pylist()[0]["gnisidlabel"])
    assert counts == {"flowlines": (2, 1), "waterbodies": (0, 0)}
    assert t.column("OBJECTID").to_pylist() == [3]
    assert t.column("gnisidlabel").to_pylist() == ["test creek"]
    _, geoms, _ = read_site_vector(res.site / "layers" / "vectors" / "flowlines.parquet")
    # 2h of line inside the square
    assert geoms[0].length == pytest.approx(2 * h, abs=1e-3)


def test_synthetic_rows_are_what_the_helper_says():
    rows = synthetic_overture_rows(10.0)
    assert [r["id"] for r in rows["building"]] == ["b2", "b1", "b3", "b4"]
