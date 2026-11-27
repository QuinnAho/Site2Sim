"""overture: the pin, stable files, per-file licences in the record, the failures.

the rows are made here. no real overture rows are kept in the repo (they are openstreetmap data, odbl).
"""

import json
import re

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from fetch_helpers import small_request

from site2sim.fetch import MODULES, FetchError, run_slot, tuning
from site2sim.fetch import overture as m
from site2sim.request import parse_request

GEO = json.dumps(
    {"version": "1.0.0", "primary_column": "geometry", "columns": {"geometry": {"bbox": [0, 0, 1, 1]}}}
)


def req_for():
    return parse_request(small_request(modules={"vectors": "overture"}))


def table(ids, dataset="OpenStreetMap", lic="ODbL-1.0"):
    return pa.table(
        {
            "id": pa.array(ids, pa.string()),
            "geometry": pa.array([b"\x01" * 3] * len(ids), pa.binary()),
            "sources": pa.array([[{"dataset": dataset, "license": lic}]] * len(ids)),
        }
    ).replace_schema_metadata({b"geo": GEO.encode()})


def fake_overture(monkeypatch, tables=None, releases=None):
    seen = []

    def read_type(otype, bounds, release):
        seen.append((otype, release))
        return (tables or {}).get(otype, table(["b", "a", "c"]))

    monkeypatch.setattr(m, "read_type", read_type)
    monkeypatch.setattr(m, "release_ids", lambda: releases or ["2026-11-18.0", "2026-10-21.0"])
    return seen


def test_pin_is_an_explicit_release_id():
    print(tuning.OVERTURE_RELEASE)
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}\.\d+", tuning.OVERTURE_RELEASE)
    assert tuning.OVERTURE_RELEASE == "2026-11-18.0"


def test_types_are_the_cli_names_confirmed_by_running_it():
    assert list(tuning.OVERTURE_TYPES) == [
        "building", "building_part", "segment", "water", "land_use", "land_cover", "infrastructure",
    ]


def test_stable_table_sorts_by_id_and_drops_the_dataset_bbox():
    t = m.stable_table(table(["b", "a", "c"]))
    print(t["id"].to_pylist())
    # worked by hand: b, a, c sorted by id is a, b, c
    assert t["id"].to_pylist() == ["a", "b", "c"]
    geo = json.loads(t.schema.metadata[b"geo"])
    assert "bbox" not in geo["columns"]["geometry"]
    assert m.stable_table(table([])).num_rows == 0


def test_source_counts():
    rows = [
        [{"dataset": "A", "license": "L"}, {"dataset": "B", "license": "M"}],
        [{"dataset": "A", "license": "L"}],
        None,
    ]
    # worked by hand: A|L appears in 2 rows, B|M in 1, the null row adds nothing
    assert m.source_counts(pa.table({"sources": pa.array(rows)})) == {"A | L": 2, "B | M": 1}


def test_record_fields_and_per_file_licence(tmp_path, monkeypatch):
    seen = fake_overture(
        monkeypatch,
        {
            "land_cover": table(["x"], "ESA WorldCover", "CC-BY-4.0"),
            "segment": table(["s2", "s1"], "TomTom", "ODbL-1.0"),
            "building_part": table([]),
        },
    )
    out = tmp_path / "out"
    out.mkdir()
    rec = m.fetch(req_for(), out)
    print(json.dumps(rec.extra["files"], indent=1)[:900])
    assert {r for _, r in seen} == {"2026-11-18.0"}
    assert [t for t, _ in seen] == list(tuning.OVERTURE_TYPES)
    assert rec.source.release == "2026-11-18.0"
    assert [f.name for f in rec.files] == [f"{t}.parquet" for t in tuning.OVERTURE_TYPES]
    ex = rec.extra["files"]
    assert ex["land_cover.parquet"]["row_sources"] == {"ESA WorldCover | CC-BY-4.0": 1}
    assert ex["segment.parquet"]["rows"] == 2 and ex["segment.parquet"]["theme_license"] == "ODbL"
    assert ex["building_part.parquet"]["rows"] == 0
    assert "ESA WorldCover" in rec.source.credit and "TomTom" in rec.source.credit
    assert "OpenStreetMap contributors" in rec.source.credit
    assert rec.source.license_url == "https://docs.overturemaps.org/attribution/"
    assert "60 days" in rec.extra["release_note"]
    assert pq.read_table(out / "segment.parquet")["id"].to_pylist() == ["s1", "s2"]


def test_rerun_gives_the_same_hashes(sites, monkeypatch):
    fake_overture(monkeypatch, {"building": table(["b", "a", "c"])})
    r1, _ = run_slot(req_for(), "vectors")
    fake_overture(monkeypatch, {"building": table(["c", "b", "a"])})  # the source sent another order
    r2, _ = run_slot(req_for(), "vectors")
    print([f.sha256[:12] for f in r1.files])
    assert [f.sha256 for f in r1.files] == [f.sha256 for f in r2.files]


def test_release_that_does_not_exist_fails_and_leaves_nothing(sites, monkeypatch):
    fake_overture(monkeypatch, releases=["2026-12-16.0"])
    with pytest.raises(FetchError, match="2026-11-18.0 is not published") as e:
        run_slot(req_for(), "vectors")
    print(e.value)
    assert not (sites / "test_site").exists()


def test_unknown_dataset_without_credit_text_fails(sites, monkeypatch):
    fake_overture(monkeypatch, {"water": table(["w"], "Some New Dataset", "X-1.0")})
    with pytest.raises(FetchError, match="credit text was not read") as e:
        run_slot(req_for(), "vectors")
    print(e.value)
    assert not (sites / "test_site").exists()


def test_too_many_rows_and_too_many_bytes_fail(monkeypatch, tmp_path):
    fake_overture(monkeypatch)
    monkeypatch.setattr(m, "OVERTURE_MAX_ROWS", 2)
    with pytest.raises(FetchError, match="rows"):
        m.fetch(req_for(), tmp_path)
    monkeypatch.setattr(m, "OVERTURE_MAX_ROWS", 100)
    monkeypatch.setattr(m, "OVERTURE_MAX_BYTES", 10)
    with pytest.raises(FetchError, match="bytes"):
        m.fetch(req_for(), tmp_path)


def test_registered():
    assert MODULES["vectors"] == {"overture": "site2sim.fetch.overture"}
    assert MODULES["hydrography"] == {"usgs_3dhp": "site2sim.fetch.usgs_3dhp"}
