"""helpers for the package tests: a small site with a raw elevation window the test makes."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import rasterio
import shapely
from rasterio.transform import Affine

from site2sim.fetch import Record, Source, file_entry, write_record
from site2sim.frames.site_frame import site_to_geo
from site2sim.request import Request, parse_request, site_hash

TEST_SOURCE = dict(
    address=["https://example.invalid/data"], release="2020-01-01", license="public domain",
    license_url="https://example.invalid/terms", accuracy="none stated",
)

ROOT = Path(__file__).resolve().parents[3]
GOLDEN = ROOT / "fixtures" / "sites" / "hocking_hills_gorge"

# a neutral public point, not a real site
LAT, LON = 45.0, 6.0


def small_request(**over) -> Request:
    # radius 10 at 1 m: 20 quads wanted, the smallest layout is 3 x 1 x 7 = 21 quads, 22 vertices,
    # so the grid runs from -10.5 to 10.5 m and its corner sits at -11 m
    d = {
        "site_id": "test_site",
        "centre": {"lat": LAT, "lon": LON},
        "radius_m": 10,
        "pitch_m": 1.0,
        "seed": 7,
        "fetch_margin_m": 3,
        "modules": {"elevation": "usgs_3dep"},
    }
    d.update(over)
    return parse_request(d)


def plane(east, north):
    # h = 200 + 0.5 e - 0.25 n, so the centre is 200 m and the north-west vertex
    # (-10.5, 10.5) is 200 - 5.25 - 2.625 = 192.125 m
    return 200.0 + 0.5 * np.asarray(east) - 0.25 * np.asarray(north)


def write_raw(sites: Path, req: Request, half_m: float = 13.5, crs: str | None = None, hole=None) -> Path:
    """a raw/elevation window of the plane, in the site frame's own projection, with its record."""
    out = sites / req.site_id / "raw" / "elevation"
    out.mkdir(parents=True, exist_ok=True)
    n = int(round(2 * half_m))
    # pixel centres at -half + 0.5 .. half - 0.5
    e = -half_m + 0.5 + np.arange(n)
    nn = half_m - 0.5 - np.arange(n)
    data = plane(e[None, :], nn[:, None]).astype(np.float32)
    if hole is not None:
        data[hole] = -999999.0
    path = out / "elevation.tif"
    with rasterio.open(
        path, "w", driver="GTiff", width=n, height=n, count=1, dtype="float32",
        crs=crs or req.frame.crs, transform=Affine(1.0, 0, -half_m, 0, -1.0, half_m), nodata=-999999.0,
    ) as ds:
        ds.write(data, 1)
    rec = Record(
        slot="elevation", module="usgs_3dep", module_version=1, site_sha256=site_hash(req),
        site_id=req.site_id, files=[file_entry(path, data)],
        source=Source(
            name="test dem", address=["https://example.invalid/dem.tif"], release="2020-01-01",
            license="public domain", license_url="https://example.invalid/terms", credit="test credit",
            accuracy="none stated",
        ),
        native={"crs": crs or req.frame.crs}, vertical_datum="NAVD88",
    )
    write_record(rec, out)
    return out


def golden_sites(tmp: Path) -> Path:
    """a sites folder in tmp holding the golden fixture's request and raw window, nothing else."""
    sites = tmp / "sites"
    dst = sites / "hocking_hills_gorge"
    shutil.copytree(GOLDEN / "raw", dst / "raw")
    return sites


def write_slot(sites: Path, req: Request, slot: str, module: str, files: dict,
               native: dict | None = None) -> Path:
    """a raw slot with a record. files maps a name to a function that writes that file at a path, and may
    return the array whose hash the record keeps."""
    out = sites / req.site_id / "raw" / slot
    out.mkdir(parents=True, exist_ok=True)
    entries = []
    for name, write in files.items():
        data = write(out / name)
        entries.append(file_entry(out / name, data))
    rec = Record(
        slot=slot, module=module, module_version=1, site_sha256=site_hash(req), site_id=req.site_id,
        files=entries, source=Source(name=f"test {slot}", credit=f"test credit for {slot}", **TEST_SOURCE),
        native=native or {}, vertical_datum=None,
    )
    write_record(rec, out)
    return out


def tif_writer(data: np.ndarray, transform: Affine, crs: str, nodata=None):
    def write(path: Path):
        d = data if data.ndim == 3 else data[None]
        with rasterio.open(path, "w", driver="GTiff", width=d.shape[2], height=d.shape[1], count=d.shape[0],
                           dtype=d.dtype.name, crs=crs, transform=transform, nodata=nodata) as ds:
            ds.write(d)
        return data
    return write


def json_writer(d: dict):
    def write(path: Path):
        path.write_text(json.dumps(d), encoding="utf-8")
    return write


def lonlat(req: Request, geom):
    """a geometry in site metres moved to lon/lat, the way the raw vector files hold it."""
    def move(xy):
        lat, lon = site_to_geo(req.frame, xy[:, 0], xy[:, 1])
        return np.column_stack([lon, lat])
    return shapely.transform(geom, move)


def parquet_writer(req: Request, rows: list[dict]):
    """an overture-like geoparquet file: an id, a name, a nested sources list and a lon/lat bbox per row.
    rows carry their geometry in site metres under "geom"."""
    def write(path: Path):
        geoms = [lonlat(req, r["geom"]) for r in rows]
        b = shapely.bounds(np.array(geoms, dtype=object)) if geoms else np.zeros((0, 4))
        t = pa.table({
            "id": pa.array([r["id"] for r in rows], pa.string()),
            "names": pa.array([{"primary": r.get("name")} for r in rows],
                              pa.struct([("primary", pa.string())])),
            "sources": pa.array([[{"dataset": "test", "license": "CC0"}] for _ in rows],
                                pa.list_(pa.struct([("dataset", pa.string()), ("license", pa.string())]))),
            "geometry": pa.array([shapely.to_wkb(g) for g in geoms], pa.binary()),
            "bbox": pa.StructArray.from_arrays(
                [pa.array(b[:, i], pa.float64()) for i in (0, 2, 1, 3)],
                names=["xmin", "xmax", "ymin", "ymax"]),
        })
        geo = {"version": "1.1.0", "primary_column": "geometry",
               "columns": {"geometry": {"encoding": "WKB", "geometry_types": []}}}
        pq.write_table(t.replace_schema_metadata({"geo": json.dumps(geo)}), path)
    return write


# the overture files the vectors slot holds. two kept features, one cut at the edge, one outside, one
# polygon that only touches the square's edge from outside, and an empty file
OVERTURE_FILES = ("building", "building_part", "segment", "water", "land_use", "land_cover", "infrastructure")


def synthetic_overture_rows(half: float) -> dict[str, list[dict]]:
    h = half
    return {
        "building": [
            # listed out of id order on purpose, so the writer has to sort
            {"id": "b2", "name": "cut", "geom": shapely.box(h - 2, -1, h + 2, 1)},
            {"id": "b1", "name": "inside", "geom": shapely.box(-3, -3, -1, -1)},
            {"id": "b3", "name": "outside", "geom": shapely.box(h + 5, 0, h + 8, 3)},
            {"id": "b4", "name": "touches", "geom": shapely.box(h, 4, h + 3, 6)},
        ],
        "segment": [
            {"id": "s1", "name": "road", "geom": shapely.LineString([(-2 * h, 0), (2 * h, 0)])},
        ],
    }


def write_overture(sites: Path, req: Request) -> Path:
    rows = synthetic_overture_rows(req.site_half_m)
    files = {f"{n}.parquet": parquet_writer(req, rows.get(n, [])) for n in OVERTURE_FILES}
    return write_slot(sites, req, "vectors", "overture", files, {"crs": "EPSG:4326"})


# a public point near the golden gorge, about 1 km east and 0.7 km north of it, to anchor the gorge on
GOLDEN_ANCHOR = {"lat": 39.43, "lon": -82.56}


def golden_anchored(tmp: Path, anchor: dict = GOLDEN_ANCHOR) -> tuple[Path, Request]:
    """the golden sites folder with its request on a world anchor. the raw windows were fetched without
    one, so their records take the anchored request's geometry hash. the window's 16 m margin covers the
    grid, which moves by under half a pitch and turns by about 0.01 degrees on the anchor's frame."""
    from site2sim.request import load_request

    base = load_request(GOLDEN / "request.json")
    req = parse_request({**base.to_dict(), "anchor": anchor})
    sites = golden_sites(tmp)
    for rec in (sites / req.site_id / "raw").glob("*/fetch.json"):
        d = json.loads(rec.read_text(encoding="utf-8"))
        d["site_sha256"] = site_hash(req)
        rec.write_text(json.dumps(d, indent=2), encoding="utf-8")
    return sites, req


def golden_with_vectors(tmp: Path) -> tuple[Path, Request]:
    """the golden sites folder plus a synthetic overture slot, and the request that names it."""
    from site2sim.request import load_request

    base = load_request(GOLDEN / "request.json")
    req = parse_request({**base.to_dict(), "modules": {**base.modules, "vectors": "overture"}})
    sites = golden_sites(tmp)
    write_overture(sites, req)
    return sites, req


# the geoid heights found at the example site's centre (fetch record of the reference, step 4 of lane 1c),
# reused so the synthetic reference has a datum gap of the real size: -34.02 - -34.72 = +0.70 m
GEOID_NAVD88_M = -34.0219
GEOID_EGM2008_M = -34.7242


def hills(east, north):
    # gentle hills, at most about 7 degrees: 5 m and 4 m waves of 300 m and 350 m, on a 1% tilt east
    e, n = np.asarray(east, float), np.asarray(north, float)
    return 300.0 + 5 * np.sin(2 * np.pi * e / 300) + 4 * np.cos(2 * np.pi * n / 350) + 0.01 * e


def open_ground_sites(tmp: Path, canopy_m: int = 0, site_id: str = "open_ground") -> tuple[Path, Request]:
    """a bare 400 m site with gentle hills, no canopy, and a 1 arc second reference of the same hills
    averaged over its cells and raised by the datum gap. rung v1 has about 200 cells to compare here.
    canopy_m above the open-ground limit covers it all in forest, so v1 has nothing to compare."""
    from site2sim.frames.site_frame import geo_to_site
    from site2sim.request import geo_bounds

    req = small_request(site_id=site_id, radius_m=200, fetch_margin_m=100,
                        modules={"elevation": "usgs_3dep", "canopy": "meta_chm_v2",
                                 "ref_elevation": "copernicus_glo30"})
    sites = tmp / "sites"
    half = req.fetch_half_m
    n = int(round(2 * half))
    e = -half + 0.5 + np.arange(n)
    data = hills(e[None, :], (half - 0.5 - np.arange(n))[:, None]).astype(np.float32)
    tr = Affine(1.0, 0, -half, 0, -1.0, half)
    out = sites / req.site_id / "raw" / "elevation"
    out.mkdir(parents=True)
    tif_writer(data, tr, req.frame.crs, -999999.0)(out / "elevation.tif")
    write_record(Record(
        slot="elevation", module="usgs_3dep", module_version=1, site_sha256=site_hash(req),
        site_id=req.site_id,
        files=[file_entry(out / "elevation.tif", data)],
        source=Source(name="test dem", credit="test credit", **TEST_SOURCE),
        native={"crs": req.frame.crs}, vertical_datum="NAVD88",
    ), out)
    write_slot(sites, req, "canopy", "meta_chm_v2",
               {"canopy.tif": tif_writer(np.full((n, n), canopy_m, np.uint8), tr, req.frame.crs)})
    # the reference: 1 arc second cells over the fetch square, each the mean of 5 x 5 points inside it
    px = 1 / 3600
    lon0, lat0, lon1, lat1 = geo_bounds(req.frame, half)
    c0, r0 = np.floor(lon0 / px) * px, np.ceil(lat1 / px) * px
    cols, rows = int(np.ceil((lon1 - c0) / px)), int(np.ceil((r0 - lat0) / px))
    sub = (np.arange(5) + 0.5) / 5
    lon = c0 + (np.arange(cols)[:, None] + sub[None, :]).ravel() * px
    lat = r0 - (np.arange(rows)[:, None] + sub[None, :]).ravel() * px
    lo, la = np.meshgrid(lon, lat)
    ee, nn = geo_to_site(req.frame, la, lo)
    ref = hills(ee, nn).reshape(rows, 5, cols, 5).mean(axis=(1, 3)) + (GEOID_NAVD88_M - GEOID_EGM2008_M)
    ref = ref.astype(np.float32)
    rout = sites / req.site_id / "raw" / "ref_elevation"
    rout.mkdir(parents=True)
    tif_writer(ref, Affine(px, 0, c0, 0, -px, r0), "EPSG:4326")(rout / "ref_elevation.tif")
    write_record(Record(
        slot="ref_elevation", module="copernicus_glo30", module_version=1, site_sha256=site_hash(req),
        site_id=req.site_id, files=[file_entry(rout / "ref_elevation.tif", ref)],
        source=Source(name="test reference", credit="test credit for the reference", **TEST_SOURCE),
        native={"crs": "EPSG:4326"}, vertical_datum="EGM2008",
        extra={"geoid_at_centre": {"EGM2008": {"geoid_m": GEOID_EGM2008_M},
                                   "NAVD88": {"geoid_m": GEOID_NAVD88_M}}},
    ), rout)
    return sites, req
