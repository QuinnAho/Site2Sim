"""biome from the landfire existing vegetation type (30 m class codes), read from the usgs image service.

the class window is on the service's own grid. the code to name table is the product's own attribute
table (a csv on landfire.gov), checked against the names in the service's legend.
"""

from __future__ import annotations

import csv
import hashlib
import io
from pathlib import Path

from site2sim.fetch import FetchError, Record, Source, file_entry
from site2sim.fetch import imageserver as isv
from site2sim.request import Request, site_hash

NAME = "landfire_evt"
VERSION = 1
SLOT = "biome"
OUT_NAME = "evt.tif"
CLASSES_NAME = "classes.json"

SERVICE = "https://lfps.usgs.gov/arcgis/rest/services/Landfire_LF2024/LF2024_EVT_CONUS/ImageServer"
TABLE_URL = "https://www.landfire.gov/sites/default/files/CSV/2024/LF2024_EVT.csv"
METADATA_URL = "https://www.landfire.gov/sites/default/files/metadata/2024/CONUS/LF2024_EVT_CONUS.xml"
PIXEL_TYPE = "S16"

# the terms, as read on 2026-11-27 in the product metadata (see the lane note, result)
LICENSE = "no access or use constraints stated in the product metadata (U.S. government data)"
CREDIT = (
    "LANDFIRE 2024 Existing Vegetation Type (EVT) CONUS, LF 2024, U.S. Department of the Interior, "
    "Geological Survey, and U.S. Department of Agriculture, Forest Service. https://doi.org/10.5066/P1XVKXRL"
)
RELEASE = "2025-05-15"
ACCURACY = (
    "attributes were tested for consistency across products and not validated against in person "
    "observations (product metadata, attribute accuracy)"
)


def parse_table(text: str) -> dict[int, str]:
    """value to name from the product's attribute table."""
    rows = csv.DictReader(io.StringIO(text.lstrip("﻿")))
    try:
        return {int(r["VALUE"]): r["EVT_NAME"] for r in rows}
    except (KeyError, ValueError) as e:
        raise FetchError(f"attribute table has no VALUE and EVT_NAME columns: {e}") from e


def parse_legend(reply: dict) -> set[str]:
    """the class names the service's legend carries (it has no codes)."""
    try:
        return {x["label"] for x in reply["layers"][0]["legend"]}
    except (KeyError, IndexError, TypeError) as e:
        raise FetchError(f"service legend has no labels: {str(reply)[:160]}") from e


def names_for(codes: list[int], table: dict[int, str], legend: set[str]) -> dict[int, str]:
    """a name for every code present, each one checked against the service legend."""
    out = {}
    for c in codes:
        if c not in table:
            raise FetchError(f"code {c} is in the window but not in the attribute table")
        if table[c] not in legend:
            raise FetchError(f"code {c} is {table[c]!r} in the table, which the service legend does not list")
        out[c] = table[c]
    return out


def fetch(req: Request, out_dir: Path) -> Record:
    info = isv.parse_service(isv.get_json(SERVICE + "?f=json"))
    if info.band_count != 1 or info.pixel_type != PIXEL_TYPE:
        raise FetchError(
            f"service is {info.band_count} bands of {info.pixel_type}, expected 1 of {PIXEL_TYPE}"
        )
    grid = isv.grid_of(info)
    win = isv.window_on_grid(grid, req.frame, req.fetch_half_m, info.epsg, centre=req.centre_m)
    isv.check_inside(grid, win, [info.extent])
    data, chunks = isv.export_window(SERVICE, info, grid, win, bands=1, pixel_type=PIXEL_TYPE)
    counts = isv.class_counts(data)
    if info.nodata is not None and int(info.nodata) in counts:
        raise FetchError(f"window has {counts[int(info.nodata)]} cells with no value, nothing written")
    table_bytes = isv.get_bytes(TABLE_URL)
    legend = parse_legend(isv.get_json(SERVICE + "/legend?f=json"))
    names = names_for(sorted(counts), parse_table(table_bytes.decode("utf-8")), legend)
    tif, classes = Path(out_dir) / OUT_NAME, Path(out_dir) / CLASSES_NAME
    isv.write_raster(tif, data, info.epsg, isv.window_transform(grid, win), info.nodata)
    isv.write_classes(classes, TABLE_URL, names)
    return Record(
        slot=SLOT,
        module=NAME,
        module_version=VERSION,
        site_sha256=site_hash(req),
        site_id=req.site_id,
        files=[file_entry(tif, data), file_entry(classes)],
        source=Source(
            name="LANDFIRE 2024 Existing Vegetation Type, CONUS",
            address=[SERVICE, TABLE_URL, SERVICE + "/legend"],
            release=RELEASE,
            license=LICENSE,
            license_url=METADATA_URL,
            credit=CREDIT,
            accuracy=ACCURACY,
        ),
        native=isv.native_dict(info.epsg, grid, win, data, info.nodata, "metre"),
        vertical_datum=None,
        extra={
            "asked": isv.asked_dict(info, grid, PIXEL_TYPE, chunks),
            "fetch_half_m": req.fetch_half_m,
            "class_counts": {str(k): v for k, v in counts.items()},
            "names_from": "the product attribute table, each name checked against the service legend",
            "table_sha256": hashlib.sha256(table_bytes).hexdigest(),
        },
    )
