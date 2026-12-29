"""4-band aerial imagery from the usgs national map naip image service.

the service mosaic is web mercator, but each naip item keeps its own utm grid. we find the items under
the window in the service catalog and export in the items' own projection on their own pixel lattice,
locked to those items, so no pixel is stretched to a different grid. bands are red, green, blue, nir.
"""

from __future__ import annotations

import datetime as dt
import json
import urllib.parse
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from site2sim.fetch import FetchError, Record, Source, file_entry
from site2sim.fetch import imageserver as isv
from site2sim.fetch.tuning import CATALOG_MAX_ITEMS, NAIP_CHUNK_PX
from site2sim.request import Request, geo_bounds, site_hash

NAME = "naip_usgs"
VERSION = 1
SLOT = "imagery"
OUT_NAME = "imagery.tif"

SERVICE = "https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer"
PIXEL_TYPE = "U8"
BANDS = 4
BAND_NAMES = ["red", "green", "blue", "nir"]
CATALOG_FIELDS = (
    "OBJECTID,Name,Year,resolution_value,band_count,projection_name,projection_zone,datum,acquisition_date"
)

# the terms, as read on 2026-11-27 (see the lane note, result)
LICENSE = "public domain (U.S. government imagery), credit to the U.S. Geological Survey is asked"
LICENSE_URL = "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits"
CREDIT = (
    "NAIP imagery of the USDA Farm Service Agency, courtesy of the U.S. Geological Survey, "
    "The National Map: Orthoimagery"
)
ACCURACY = "not stated by the service, which gives the pixel size and acquisition date of each item only"


@dataclass(frozen=True)
class Item:
    oid: int
    name: str
    year: int
    acquired: str
    resolution_m: float
    bands: int
    projection: str  # as the catalog states it, for the record
    datum: str


def catalog_url(bounds: tuple[float, float, float, float]) -> str:
    env = dict(zip(("xmin", "ymin", "xmax", "ymax"), bounds, strict=True))
    env["spatialReference"] = {"wkid": 4326}
    q = {
        "geometry": json.dumps(env),
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "where": "Category=1",  # primary items only, not the overviews
        "outFields": CATALOG_FIELDS,
        "returnGeometry": "false",
        "f": "json",
    }
    return SERVICE + "/query?" + urllib.parse.urlencode(q)


def parse_items(reply: dict) -> list[Item]:
    """the naip items under the window, sorted by id. none fails, so does a reply that was cut short."""
    if not isinstance(reply, dict) or "features" not in reply:
        raise FetchError(f"naip catalog reply has no features: {str(reply)[:200]}")
    if reply.get("exceededTransferLimit") or len(reply["features"]) > CATALOG_MAX_ITEMS:
        raise FetchError("naip catalog lists too many items under the window, the site is too big")
    items = []
    for f in reply["features"]:
        a = f["attributes"]
        when = dt.datetime.fromtimestamp(a["acquisition_date"] / 1000, dt.UTC).date().isoformat()
        items.append(
            Item(
                oid=int(a["OBJECTID"]),
                name=a["Name"],
                year=int(a["Year"]),
                acquired=when,
                resolution_m=float(a["resolution_value"]),
                bands=int(a["band_count"]),
                projection=f"{a['projection_name']} {a['projection_zone']}",
                datum=a["datum"],
            )
        )
    if not items:
        raise FetchError("no naip imagery covers this site")
    return sorted(items, key=lambda i: i.oid)


def check_items(items: list[Item], infos: list[isv.ServiceInfo]) -> None:
    """the items must agree on bands, projection and pixel lattice, or the mosaic would blend grids."""
    for i, inf in zip(items, infos, strict=True):
        if inf.band_count != BANDS or inf.pixel_type != PIXEL_TYPE:
            raise FetchError(
                f"item {i.name} is {inf.band_count} bands of {inf.pixel_type}, "
                f"expected {BANDS} of {PIXEL_TYPE}"
            )
    first = infos[0]
    for i, inf in zip(items[1:], infos[1:], strict=True):
        if inf.epsg != first.epsg:
            raise FetchError(
                f"items {items[0].name} and {i.name} are in different projections "
                f"(epsg {first.epsg}, {inf.epsg})"
            )
        if not isv.same_lattice(isv.grid_of(first), isv.grid_of(inf)):
            raise FetchError(
                f"items {items[0].name} and {i.name} are on shifted pixel grids, no clean mosaic"
            )


def build(
    req: Request, root: isv.ServiceInfo, items: list[Item], infos: list[isv.ServiceInfo], out_dir: Path
) -> Record:
    check_items(items, infos)
    # the item gives the grid, the service gives the export limit
    info = replace(infos[0], max_width=root.max_width, max_height=root.max_height)
    grid = isv.grid_of(info)
    win = isv.window_on_grid(grid, req.frame, req.fetch_half_m, info.epsg, centre=req.centre_m)
    isv.check_inside(grid, win, [i.extent for i in infos])
    lock = {
        "bandIds": ",".join(str(b) for b in range(BANDS)),
        "mosaicRule": json.dumps(
            {
                "mosaicMethod": "esriMosaicLockRaster",
                "lockRasterIds": [i.oid for i in items],
                "mosaicOperation": "MT_FIRST",
            }
        ),
    }
    data, chunks = isv.export_window(
        SERVICE, info, grid, win, bands=BANDS, pixel_type=PIXEL_TYPE, extra=lock,
        max_px=(NAIP_CHUNK_PX, NAIP_CHUNK_PX),
    )
    blank = int((data == 0).all(axis=0).sum())  # item stats start at 1, so all four bands 0 is the blank
    if blank:
        raise FetchError(
            f"window has {blank} of {data.shape[1] * data.shape[2]} blank cells, nothing written"
        )
    path = Path(out_dir) / OUT_NAME
    isv.write_raster(path, data, info.epsg, isv.window_transform(grid, win))
    years = sorted({i.year for i in items})
    return Record(
        slot=SLOT,
        module=NAME,
        module_version=VERSION,
        site_sha256=site_hash(req),
        site_id=req.site_id,
        files=[file_entry(path, data)],
        source=Source(
            name="USGS National Map NAIP imagery",
            address=[SERVICE],
            release=", ".join(sorted({i.acquired for i in items})),
            license=LICENSE,
            license_url=LICENSE_URL,
            credit=CREDIT,
            accuracy=ACCURACY,
        ),
        native=isv.native_dict(info.epsg, grid, win, data, None, "metre"),
        vertical_datum=None,
        extra={
            "asked": isv.asked_dict(info, grid, PIXEL_TYPE, chunks, lock),
            "year": years[0] if len(years) == 1 else years,
            "native_pixel_size_m": items[0].resolution_m,
            "service_mosaic": {"epsg": root.epsg, "pixel_size": list(root.pixel_size)},
            "items": [i.__dict__ for i in items],
            "bands": BAND_NAMES,
            "blank_rule": "a cell with all four bands 0 is the service's blank, none are present",
            "fetch_half_m": req.fetch_half_m,
            "band_means": [float(np.mean(b)) for b in data],
        },
    )


def fetch(req: Request, out_dir: Path) -> Record:
    root = isv.parse_service(isv.get_json(SERVICE + "?f=json"))
    bounds = geo_bounds(req.frame, req.fetch_half_m, centre=req.centre_m)
    items = parse_items(isv.get_json(catalog_url(bounds)))
    infos = [isv.parse_item_info(isv.get_json(f"{SERVICE}/{i.oid}/info?f=json"), i.name) for i in items]
    rec = build(req, root, items, infos, out_dir)
    rec.source.address.insert(1, catalog_url(bounds))
    return rec
