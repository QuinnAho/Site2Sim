"""helpers for the package tests: a small site with a raw elevation window the test makes."""

from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import Affine

from site2sim.fetch import Record, Source, file_entry, write_record
from site2sim.request import Request, parse_request, request_hash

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
        slot="elevation", module="usgs_3dep", module_version=1, request_sha256=request_hash(req),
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
