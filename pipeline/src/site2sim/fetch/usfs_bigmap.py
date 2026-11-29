"""forest type group from the usfs bigmap 2018 map (30 m class codes), read from an image service.

the class window is on the service's own grid (web mercator, 30 unit pixels). the code to name table is
the list in the service's own description.
"""

from __future__ import annotations

import re
from pathlib import Path

from site2sim.fetch import FetchError, Record, Source, file_entry
from site2sim.fetch import imageserver as isv
from site2sim.fetch.tuning import BIGMAP_UNNAMED_CODES
from site2sim.request import Request, site_hash

NAME = "usfs_bigmap"
VERSION = 1
SLOT = "forest_type"
OUT_NAME = "forest_type.tif"
CLASSES_NAME = "classes.json"

SERVICE = (
    "https://imagery.geoplatform.gov/iipp/rest/services/Vegetation/"
    "USFS_FIA_BIGMAP_CONUS_ForestTypeGroup_2018/ImageServer"
)
PIXEL_TYPE = "U16"

# the terms, as read on 2026-11-27 in the service's own metadata
LICENSE = (
    "public domain (U.S. government work), copyright waived worldwide by the U.S. Forest Service under CC0"
)
LICENSE_URL = SERVICE + "/metadata"
CREDIT = "USDA Forest Service, Forest Inventory and Analysis program, BIGMAP forest type group 2018"
RELEASE = "map of FIA plots measured 2014-2018, service item updated 2025-01-31"
ACCURACY = "not stated in the service description or metadata, which point to the cited papers"

_ROW = re.compile(r"<p[^>]*>(?:&nbsp;|\s)*(\d{1,3})(?:&nbsp;|\s)+([^<]+?)\s*</p>")


def parse_names(reply: dict) -> dict[int, str]:
    """code to name from the list in the service description."""
    names = {int(c): n.strip() for c, n in _ROW.findall(str(reply.get("serviceDescription") or ""))}
    if not names:
        raise FetchError("service description has no code and name list")
    return names


def names_for(codes: list[int], table: dict[int, str]) -> dict[int, str | None]:
    """a name for every code present. only the codes listed in tuning may go without a name."""
    out: dict[int, str | None] = {}
    for c in codes:
        if c in table:
            out[c] = table[c]
        elif c in BIGMAP_UNNAMED_CODES:
            out[c] = None
        else:
            raise FetchError(f"code {c} is in the window but the service does not name it")
    return out


def fetch(req: Request, out_dir: Path) -> Record:
    reply = isv.get_json(SERVICE + "?f=json")
    info = isv.parse_service(reply)
    if info.band_count != 1 or info.pixel_type != PIXEL_TYPE:
        raise FetchError(
            f"service is {info.band_count} bands of {info.pixel_type}, expected 1 of {PIXEL_TYPE}"
        )
    table = parse_names(reply)
    grid = isv.grid_of(info)
    win = isv.window_on_grid(grid, req.frame, req.fetch_half_m, info.epsg, centre=req.centre_m)
    isv.check_inside(grid, win, [info.extent])
    data, chunks = isv.export_window(SERVICE, info, grid, win, bands=1, pixel_type=PIXEL_TYPE)
    counts = isv.class_counts(data)
    names = names_for(sorted(counts), table)
    tif, classes = Path(out_dir) / OUT_NAME, Path(out_dir) / CLASSES_NAME
    isv.write_raster(tif, data, info.epsg, isv.window_transform(grid, win), info.nodata)
    isv.write_classes(classes, SERVICE + "?f=json (serviceDescription)", names)
    return Record(
        slot=SLOT,
        module=NAME,
        module_version=VERSION,
        site_sha256=site_hash(req),
        site_id=req.site_id,
        files=[file_entry(tif, data), file_entry(classes)],
        source=Source(
            name="USFS BIGMAP forest type group 2018, CONUS",
            address=[SERVICE],
            release=RELEASE,
            license=LICENSE,
            license_url=LICENSE_URL,
            credit=CREDIT,
            accuracy=ACCURACY,
        ),
        native=isv.native_dict(info.epsg, grid, win, data, info.nodata, "web mercator unit"),
        vertical_datum=None,
        extra={
            "asked": isv.asked_dict(info, grid, PIXEL_TYPE, chunks),
            "fetch_half_m": req.fetch_half_m,
            "class_counts": {str(k): v for k, v in counts.items()},
            "unnamed_codes": [c for c, n in names.items() if n is None],
            "names_from": "the code list in the service description",
        },
    )
