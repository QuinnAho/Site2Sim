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
    pq.write_table(tbl, site / "layers/vectors/segment.parquet")
    pq.write_table(pa.table({"geometry": pa.array([geoms[1].wkb], type=pa.binary())}),
                   site / "layers/vectors/land_use.parquet")
    nothing = pa.table({"geometry": pa.array([], type=pa.binary())})
    pq.write_table(nothing, site / "layers/vectors/empty.parquet")
    (site / "layers/biome.classes.json").write_text(
        json.dumps({"source": "x", "classes": {"11": "water", "21": None, "31": "field"}}), encoding="utf-8")

    def entry(lid, file, dtype, units, lo, hi, **more):
        return {"id": lid, "file": file, "dtype": dtype, "units": units, "stats": {"min": lo, "max": hi},
                "source": SOURCE, **more}

    layers = [
        entry("height", "layers/height.tif", "float32", "metre", 194.0, 211.5),
        entry("canopy", "layers/canopy.tif", "float32", "metre", 0.0, 22.0),
        entry("imagery", "layers/imagery.tif", "uint8", "digital number", 46, 254,
              bands=["red", "green", "blue", "nir"]),
        entry("biome", "layers/biome.tif", "uint8", "class code", 11, 31,
              classes={"file": "layers/biome.classes.json", "sha256": "0" * 64}),
        entry("odd", "layers/odd.tif", "float32", "metre", 0, 23),
        {"id": "cloud", "file": "layers/cloud.laz", "kind": "pointcloud", "source": SOURCE},
        {"id": "nofile", "source": SOURCE},
    ]
    vectors = [
        {"id": "segment", "file": "layers/vectors/segment.parquet", "format": "geoparquet",
         "features": {"raw": 5, "kept": 3}, "source": SOURCE},
        {"id": "land_use", "file": "layers/vectors/land_use.parquet", "features": {"raw": 1, "kept": 1},
         "source": SOURCE},
        {"id": "empty", "file": "layers/vectors/empty.parquet", "features": {"raw": 0, "kept": 0},
         "source": SOURCE},
    ]
    # ground: three surfaces whose weights sum to 255, and the class layer
    wts = np.zeros((3, N, N), dtype="uint8")
    wts[0], wts[1] = np.where(e < 12, 255, 55), np.where(e < 12, 0, 150)
    wts[2] = 255 - wts[0] - wts[1]
    cls = (np.argmax(wts, axis=0) + 1).astype("uint8")
    names = ("forest_floor", "grass", "rock")
    for i, nm in enumerate(names):
        write_tif(site / f"layers/surface_{nm}.tif", wts[i], "uint8")
    write_tif(site / "layers/surface_class.tif", cls, "uint8")
    colours = ("#3b5a2a", "#8fbf4a", "#8c8c8c")
    ground = {
        "module": "ground_rules", "method": "rules only: a test sentence", "inputs": {}, "parameters": {},
        "surfaces": [{"id": i + 1, "name": nm, "file": f"layers/surface_{nm}.tif",
                      "share": float((cls == i + 1).mean())} for i, nm in enumerate(names)],
        "class_layer": {"file": "layers/surface_class.tif"},
    }
    tr = [("detected", -5.0, 5.0, 3.0), ("detected", 4.0, 4.0, 2.0), ("filled", 0.0, -6.0, 2.5)]
    pq.write_table(pa.table({
        "id": [1, 2, 3], "origin": [t[0] for t in tr], "east_m": [t[1] for t in tr],
        "north_m": [t[2] for t in tr],
        "crown_radius_m": [t[3] for t in tr]}), site / "layers/trees.parquet")
    trees = {"method": "a tree test sentence", "seed": 7, "file": "layers/trees.parquet", "count": 3,
             "counts": {"detected": 2, "filled": 1}}
    manifest = {
        "schema_version": "0.3.0", "site_id": "syn",
        "classes": [{"id": i + 1, "name": nm, "colour": colours[i]} for i, nm in enumerate(names)],
        "ground": ground, "trees": trees,
        "future_block": {"anything": [1, 2]},
        "references": [{"id": "ref_elevation", "use": "validation only", "source": SOURCE}],
        "request": {"site_id": "syn", "centre": {"lat": 45.0, "lon": 6.0}, "radius_m": 10.0, "pitch_m": 1.0},
        "frame": {"vertical_datum": "NAVD88", "pitch_m": 1.0, "origin": {"lat": 45.0, "lon": 6.0},
                  "grid": {"width": N, "height": N, "transform": [1.0, 0.0, -12.0, 0.0, -1.0, 12.0]}},
        "layers": layers, "vectors": vectors,
    }
    report = {
        "summary": {"verdict": "FAIL", "line": "FAIL validate syn - 7 checks, 1 failed",
                    "no_result": ["e.weak"]},
        "rungs": [
            {"id": "V9", "name": "pairs", "compares": "two layers that see one thing",
             "against": "each other", "can_claim": "a shift over 2 cells",
             "cannot_claim": "absolute accuracy",
             "checks": [{"id": "registration.pair", "stage": "measured", "result": "pass",
                         "site": {"east_m": 0.5, "north_m": -2.0, "weak": False},
                         "nw": {"east_m": 0.7, "north_m": -1.9, "weak": False},
                         "ne": {"east_m": None, "north_m": None, "weak": True,
                                "why": "sharpness 1.2 under 3.0"},
                         "sw": {"east_m": 0.4, "north_m": -2.1, "weak": False},
                         "se": {"east_m": 0.6, "north_m": -2.2, "weak": False}},
                        {"id": "terrain.bias", "stage": "proven", "result": "pass", "bias_m": 0.25}]},
        ],
        "checks": [
            {"id": "a.scalar", "rule": "a number", "stage": "gating", "measured": 0.152001529547715,
             "threshold": 1e-09, "unit": "m", "passed": True},
            {"id": "b.dict", "rule": "a dict", "stage": "measured",
             "measured": {"min_m": 218.70379638671875, "p99_m": 7},
             "threshold": [-500.0, 9000.0], "unit": None, "passed": False},
            {"id": "c.text", "rule": "a text", "stage": "gating", "measured": "fits",
             "threshold": 0, "unit": None, "passed": None},
            {"id": "e.weak", "rule": "weak match", "stage": "measured", "unit": "cells", "threshold": 1.5,
             "passed": False, "result": "no_result",
             "measured": {"east_m": 0.5, "north_m": -2.0, "why": "sharpness 1.75 under 3.0"}},
            {"id": "f.gate", "rule": "a gating fail", "stage": "gating", "unit": None, "threshold": 0,
             "passed": False, "result": "fail", "measured": 4},
            {"id": "d.nested", "rule": "nested, no threshold", "stage": "measured", "unit": "share",
             "measured": {"a": 0.8781, "b": {"c": [1.5, 22.97], "d": 3}, "e": None},
             "threshold": None, "passed": True},
            {"id": "trees.stand", "rule": "stand", "stage": "measured", "unit": "trees", "threshold": None,
             "passed": True, "measured": {"canopy_ha": 1.5, "total_per_ha": 130.0}},
        ],
    }
    (site / "validation").mkdir()
    (site / "site.json").write_text(json.dumps(manifest), encoding="utf-8")
    (site / "validation/report.json").write_text(json.dumps(report), encoding="utf-8")
    return site


def numbers(text):
    return [float(x) for x in re.findall(r"(?<![\w.])-?\d+(?:\.\d+)?(?:e-?\d+)?", text)]


def flat(v):
    """the numbers in a json value, floats rounded the way the page rounds them (4 significant digits)."""
    if isinstance(v, dict):
        return [x for e in v.values() for x in flat(e)]
    if isinstance(v, list):
        return [x for e in v for x in flat(e)]
    if isinstance(v, str):  # a number inside a text copied from the file is in the file
        return numbers(v)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return []
    return [float(v) if isinstance(v, int) else float(f"{v:.4g}")]


def rep_of(site):
    return json.loads((site / "validation/report.json").read_text(encoding="utf-8"))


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
    for lay in [*m["layers"], *m.get("vectors", [])]:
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
                     "imagery_ir": "imagery_ir", "biome": "class", "odd": "no picture", "cloud": "no picture",
                     "nofile": "no picture", "ground_surfaces": "ground_class",
                     "surface_forest_floor": "ground_weight", "surface_grass": "ground_weight",
                     "surface_rock": "ground_weight", "trees_detected": "trees_detected",
                     "trees_filled": "trees_filled", "segment": "vector",
                     "land_use": "vector", "empty": "no picture"}
    out = site / "report"
    assert sorted(p.name for p in out.iterdir()) == sorted(
        ["index.html", "height.png", "canopy.png", "imagery_true.jpg", "imagery_ir.jpg", "biome.png",
         "ground_surfaces.png", "surface_forest_floor.png", "surface_grass.png", "surface_rock.png",
         "trees_detected.png", "trees_filled.png"])
    # no picture says so on the page, and the vector is in the svg in site metres
    assert re.search(r'class="nopic" data-layer="odd".*?no picture', html, re.S)
    assert re.search(r'class="nopic" data-layer="empty".*?no picture', html, re.S)
    assert 'id="pic-segment"' in html and 'id="pic-empty"' not in html
    assert 'class="ln"' in html and 'class="pg"' in html and 'class="pt"' in html
    # land use is outline only, the road file starts off and shows its kept count beside the name
    assert 'class="po"' in html and "segment, 3" in html and "3 kept of 5 before the clip" in html
    on = html.split('id="pic-segment"')[1][:60]
    off = html.split('id="pic-land_use"')[1][:60]
    assert "display:none" not in on and "display:none" in off
    # a failed measured check reads as measured, not as a failure, and the verdict is not shown as a failure
    assert "measured, over its starting value" in html
    # the line from (-8, -8) to (8, 8) with north negated for svg
    assert "M-8.0,8.0L8.0,-8.0" in html
    # the class legend carries every name and the code the table lacks is named as missing
    for word in ("water", "not named by the source", "field", "33.3%"):
        assert word in html
    # pictures are the grid's own size
    from PIL import Image
    for f in ("height.png", "canopy.png", "biome.png", "imagery_true.jpg", "imagery_ir.jpg"):
        assert Image.open(out / f).size == (N, N)
    # ground: one layer in the class table's own colours, the weights in a collapsed group, the method beside
    assert "ground surfaces" in html and "rules only: a test sentence" in html and "<details>" in html
    assert "#8fbf4a" in html and "ground surface weights (3, off by default)" in html
    for nm in ("forest_floor", "grass", "rock"):
        assert f'data-id="surface_{nm}"' in html and f'id="pic-surface_{nm}"' in html
        assert re.search(rf'id="pic-surface_{nm}"[^>]*display:none', html)
    pal = Image.open(out / "ground_surfaces.png")
    assert pal.size == (N, N)
    assert pal.convert("RGB").getpixel((2, 2)) in {(0x3b, 0x5a, 0x2a), (0x8f, 0xbf, 0x4a)}
    wt = Image.open(out / "surface_forest_floor.png")
    assert wt.mode == "RGBA" and wt.getpixel((0, 0)) == (0x3b, 0x5a, 0x2a, 255)
    # trees: two layers with their counts, a dot where each tree stands (site metres, north up)
    assert "trees, detected, 2" in html and "trees, filled, 1" in html and "seed 7" in html
    assert "a tree test sentence" in html and "130.0 per hectare" in html
    det = Image.open(out / "trees_detected.png").convert("RGBA")
    assert det.getpixel((int(-5 + N / 2), int(N / 2 - 5)))[3] == 255 and det.getpixel((0, N - 1))[3] == 0
    fil = Image.open(out / "trees_filled.png").convert("RGBA")
    assert fil.getpixel((int(N / 2), int(N / 2 + 6)))[3] == 255
    d_px, f_px = det.getpixel((int(-5 + N / 2), int(N / 2 - 5))), fil.getpixel((int(N / 2), int(N / 2 + 6)))
    assert d_px[:3] != f_px[:3]
    # four outcomes read differently, and a no result row carries its reason
    for cls in ("pass", "over", "fail", "nores"):
        assert f'<tr class="{cls}">' in html
    assert re.search(r'<tr class="nores">.*?no result: sharpness 1.75 under 3.0', html, re.S)
    assert "<td>FAIL</td>" in html and "measured, over its starting value" in html
    # the validation panel: words, the pair side by side with weak marked, and the reference listed
    assert "two layers that see one thing" in html and "absolute accuracy" in html
    assert "0.5 E, -2.0 N" in html and "\u2014 (weak)" in html and "<th>se</th>" in html
    assert "(used only by checks)" in html
    panel = re.search(r'<section id="validation">(.*?)</section>', html, re.S).group(1)
    import html as h
    text = h.unescape(re.sub(r"<[^>]+>", " ", panel))
    allowed = {x for c in rep_of(site)["rungs"] for x in flat(c)}
    for x in numbers(text):
        assert x in allowed, x
    # null is a dash and a nested value is readable, with the numbers still the file's
    assert "{c: [1.5, 22.97], d: 3}" in html and "e: —" in html
    # ground shares are on the page, read from the manifest
    assert "ground, grass" in html and "trees</th><td>3 trees, 2 detected and 1 filled" in html
    # an unknown top-level block and an unknown layer kind did not stop the page
    assert "kind &#x27;pointcloud&#x27; is not one this page knows" in html
    assert "the manifest gives it no file" in html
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
    kinds = dict(res.layers)
    assert kinds["height"] == "height" and kinds["slope"] == "ramp" and kinds["canopy"] == "ramp"
    assert kinds["biome"] == "class" and kinds["forest_type"] == "class"
    assert kinds["imagery_true"] == "imagery_true" and kinds["imagery_ir"] == "imagery_ir"
    assert 'id="pic-height"' in html
    # 0.3.0: the class layer, seven weights, two tree layers, null thresholds as dashes
    assert kinds["ground_surfaces"] == "ground_class" and kinds["trees_detected"] == "trees_detected"
    assert kinds["trees_filled"] == "trees_filled"
    assert sum(k.startswith("surface_") for k in kinds) == 7
    assert 'id="pic-ground_surfaces"' in html and 'class="threshold">—</td>' in html
