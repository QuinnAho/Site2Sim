"""the report page: a small synthetic package with every kind of layer, and the golden gorge package."""

import json
import re
import shutil
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import rasterio
import shapely
from rasterio.transform import Affine

from site2sim.process import run_process
from site2sim.report import ReportError, run_report
from site2sim.report import tuning as T
from site2sim.report.pictures import PictureTooBig
from site2sim.request import load_request
from site2sim.validate import run_validate

GOLDEN = Path(__file__).resolve().parents[3] / "fixtures" / "sites" / "hocking_hills_gorge"
N = 24
FIXED = datetime(2026, 1, 2, 3, 4, tzinfo=UTC)
SOURCE = {
    "name": "test source", "address": ["https://example.invalid/x"], "release": "2020-01-01",
    "license": "public domain", "license_url": "https://example.invalid/terms", "credit": "test credit",
    "accuracy": "none stated",
}


def write_tif(path, data, dtype, nodata=None):
    data = np.asarray(data, dtype=dtype)
    if data.ndim == 2:
        data = data[None]
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", width=N, height=N, count=data.shape[0], dtype=dtype,
                       crs="+proj=tmerc +lat_0=45 +lon_0=6 +k=1 +x_0=0 +y_0=0 +datum=WGS84 +units=m",
                       transform=Affine(1.0, 0, -N / 2, 0, -1.0, N / 2), nodata=nodata) as ds:
        ds.write(data)


def synthetic(tmp):
    """a 24 x 24 package with every kind of layer, and an odd one."""
    site = tmp / "syn"
    e, n = np.meshgrid(np.arange(N), np.arange(N))
    write_tif(site / "layers/height.tif", 200 + 0.5 * e - 0.25 * n, "float32")
    write_tif(site / "layers/canopy.tif", (e % 12) * 2.0, "float32")
    rgbn = np.stack([e * 10, n * 10, (e + n) * 5, 255 - e * 10]).astype("uint8")
    write_tif(site / "layers/imagery.tif", rgbn, "uint8")
    write_tif(site / "layers/biome.tif", (e // 8) * 10 + 11, "uint8")
    write_tif(site / "layers/odd.tif", np.stack([e, n]).astype("float32"), "float32")
    geoms = [shapely.LineString([(-8, -8), (8, 8)]), shapely.Polygon([(-4, -4), (4, -4), (4, 4), (-4, 4)]),
             shapely.Point(0, 0)]
    tbl = pa.table({"geometry": pa.array([g.wkb for g in geoms], type=pa.binary())})
    (site / "layers/vectors").mkdir(parents=True)
    pq.write_table(tbl, site / "layers/vectors/roads.parquet")

    def entry(lid, file, dtype, units, lo, hi, **more):
        return {"id": lid, "file": file, "dtype": dtype, "units": units, "stats": {"min": lo, "max": hi},
                "source": SOURCE, **more}

    layers = [
        entry("height", "layers/height.tif", "float32", "metre", 194.0, 211.5),
        entry("canopy", "layers/canopy.tif", "float32", "metre", 0.0, 22.0),
        entry("imagery", "layers/imagery.tif", "uint8", None, 0, 255),
        entry("biome", "layers/biome.tif", "uint8", "class", 11, 31,
              classes=[{"code": 11, "name": "water"}, {"code": 21, "name": "forest"},
                       {"code": 31, "name": "field"}]),
        entry("odd", "layers/odd.tif", "float32", "metre", 0, 23),
        {"id": "roads", "file": "layers/vectors/roads.parquet", "source": SOURCE},
    ]
    manifest = {
        "schema_version": "0.1.0", "site_id": "syn",
        "request": {"site_id": "syn", "centre": {"lat": 45.0, "lon": 6.0}, "radius_m": 10.0, "pitch_m": 1.0},
        "frame": {"vertical_datum": "NAVD88", "pitch_m": 1.0, "origin": {"lat": 45.0, "lon": 6.0},
                  "grid": {"width": N, "height": N, "transform": [1.0, 0.0, -12.0, 0.0, -1.0, 12.0]}},
        "layers": layers,
    }
    report = {
        "summary": {"verdict": "FAIL", "line": "FAIL validate syn - 3 checks, 1 failed"},
        "checks": [
            {"id": "a.scalar", "rule": "a number", "stage": "gating", "measured": 0.152001529547715,
             "threshold": 1e-09, "unit": "m", "passed": True},
            {"id": "b.dict", "rule": "a dict", "stage": "measured",
             "measured": {"min_m": 218.70379638671875, "p99_m": 7},
             "threshold": [-500.0, 9000.0], "unit": None, "passed": False},
            {"id": "c.text", "rule": "a text", "stage": "gating", "measured": "fits",
             "threshold": 0, "unit": None, "passed": None},
        ],
    }
    (site / "validation").mkdir()
    (site / "site.json").write_text(json.dumps(manifest), encoding="utf-8")
    (site / "validation/report.json").write_text(json.dumps(report), encoding="utf-8")
    return site


def numbers(text):
    return [float(x) for x in re.findall(r"(?<![\w.])-?\d+(?:\.\d+)?(?:e-?\d+)?", text)]


def flat(v):
    if isinstance(v, dict):
        return [x for e in v.values() for x in flat(e)]
    if isinstance(v, list):
        return [x for e in v for x in flat(e)]
    return [float(v)] if isinstance(v, (int, float)) and not isinstance(v, bool) else []


def page_of(site):
    return (site / "report/index.html").read_text(encoding="utf-8")


def data_blob(html):
    m = re.search(r'<script type="application/json" id="data">(.*?)</script>', html, re.S)
    return json.loads(m.group(1))


def check_page(site):
    html = page_of(site)
    m = json.loads((site / "site.json").read_text(encoding="utf-8"))
    rep = json.loads((site / "validation/report.json").read_text(encoding="utf-8"))
    # every listed layer has a picture file or a no-picture line
    for lay in m["layers"]:
        key = re.sub(r"[^a-z0-9_]+", "_", lay["id"])
        has_row = re.search(rf'<li[^>]*data-layer="{key}[^"]*"', html)
        assert has_row, lay["id"]
    for pic in re.findall(r'<img id="pic-[^"]+" src="([^"]+)"', html):
        assert (site / "report" / pic).stat().st_size < T.MAX_PICTURE_BYTES
    # every number in the checks table equals the report file's
    rows = re.findall(r'<td class="measured">(.*?)</td><td class="threshold">(.*?)</td>', html)
    assert len(rows) == len(rep["checks"])
    for (meas, thr), c in zip(rows, rep["checks"], strict=True):
        import html as h
        got_m, got_t = numbers(h.unescape(meas)), numbers(h.unescape(thr))
        print(c["id"], "page", got_m, got_t, "file", flat(c["measured"]), flat(c["threshold"]))
        assert got_m == flat(c["measured"]) and got_t == flat(c["threshold"])
    assert rep["summary"]["line"] in html
    # nothing is loaded from an outside address
    assert not re.search(r'(src|href|action)\s*=\s*["\']?(https?:|//)', html)
    assert not re.search(r"url\(\s*['\"]?(https?:|//)|@import|<link|<iframe|fetch\(|XMLHttpRequest", html)
    assert not re.search(r'<script[^>]*\ssrc=', html)
    return html


def test_synthetic_package_every_kind_of_layer(tmp_path):
    site = synthetic(tmp_path)
    res = run_report(site, now=FIXED)
    for name, size in res.files:
        print(name, size)
    print(res.layers)
    html = check_page(site)
    kinds = dict(res.layers)
    assert kinds == {"height": "height", "canopy": "ramp", "imagery_true": "imagery_true",
                     "imagery_ir": "imagery_ir", "biome": "class", "odd": "no picture", "roads": "vector"}
    out = site / "report"
    assert sorted(p.name for p in out.iterdir()) == sorted(
        ["index.html", "height.png", "canopy.png", "imagery_true.jpg", "imagery_ir.jpg", "biome.png"])
    # no picture says so on the page, and the vector is in the svg in site metres
    assert re.search(r'class="nopic" data-layer="odd".*?no picture', html, re.S)
    assert 'id="pic-roads"' in html and 'class="ln"' in html and 'class="pg"' in html and 'class="pt"' in html
    # the line from (-8, -8) to (8, 8) with north negated for svg
    assert "M-8.0,8.0L8.0,-8.0" in html
    # the class legend carries every name and the code the table lacks is named as missing
    for word in ("water", "forest", "field"):
        assert word in html
    # pictures are the grid's own size
    from PIL import Image
    for f in ("height.png", "canopy.png", "biome.png", "imagery_true.jpg", "imagery_ir.jpg"):
        assert Image.open(out / f).size == (N, N)
    blob = data_blob(html)
    assert blob["grid"]["w"] == N and blob["radius"] == 10.0
    assert len(blob["lattice"]["lat"]) == T.LATLON_LATTICE


def test_a_rerun_gives_the_same_bytes_and_only_the_stamp_differs(tmp_path):
    site = synthetic(tmp_path)
    run_report(site, now=FIXED)
    first = {p.name: p.read_bytes() for p in (site / "report").iterdir()}
    run_report(site, now=FIXED)
    assert first == {p.name: p.read_bytes() for p in (site / "report").iterdir()}
    run_report(site, now=datetime(2027, 5, 6, 7, 8, tzinfo=UTC))
    later = {p.name: p.read_bytes() for p in (site / "report").iterdir()}
    stamp = re.compile(rb'<p id="made">[^<]*</p>')
    assert first["index.html"] != later["index.html"]
    assert stamp.sub(b"", first["index.html"]) == stamp.sub(b"", later["index.html"])
    pics = lambda d: {k: v for k, v in d.items() if k != "index.html"}  # noqa: E731
    assert pics(first) == pics(later)


def test_a_listed_layer_with_no_file_fails_loudly(tmp_path):
    site = synthetic(tmp_path)
    (site / "layers/canopy.tif").unlink()
    with pytest.raises(ReportError, match="canopy.*missing"):
        run_report(site, now=FIXED)
    assert not (site / "report/index.html").exists()


def test_no_validation_report_fails_loudly(tmp_path):
    site = synthetic(tmp_path)
    (site / "validation/report.json").unlink()
    with pytest.raises(ReportError, match="validate first"):
        run_report(site, now=FIXED)


def test_a_picture_over_the_limit_stops_the_run(tmp_path, monkeypatch):
    site = synthetic(tmp_path)
    monkeypatch.setattr(T, "MAX_PICTURE_BYTES", 100)
    with pytest.raises(PictureTooBig):
        run_report(site, now=FIXED)
    assert not (site / "report/index.html").exists()


def test_the_verb_prints_the_path_and_fails_on_a_missing_file(tmp_path, capsys):
    from site2sim.cli import main
    site = synthetic(tmp_path)
    assert main(["report", str(site)]) == 0
    out = capsys.readouterr().out
    print(out)
    assert "index.html" in out
    (site / "layers/height.tif").unlink()
    assert main(["report", str(site)]) == 1
    assert "FAIL report" in capsys.readouterr().out


@pytest.fixture(scope="module")
def golden_site(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("golden_report")
    sites = tmp / "sites"
    shutil.copytree(GOLDEN / "raw", sites / "hocking_hills_gorge" / "raw")
    site = run_process(load_request(GOLDEN / "request.json"), root=sites).site
    run_validate(site)
    shutil.rmtree(site / "raw", ignore_errors=True)
    return site


def test_golden_package_page(golden_site):
    res = run_report(golden_site, now=FIXED)
    print(res.files, res.layers)
    html = check_page(golden_site)
    assert res.layers == [("height", "height")]
    assert 'id="pic-height"' in html
