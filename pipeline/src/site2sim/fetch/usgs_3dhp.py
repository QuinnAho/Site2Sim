"""streams and water bodies from the usgs 3d hydrography program (3dhp) service.

two layers of one arcgis map service, each asked for what intersects the fetch window, as geojson
in lon/lat (wgs84, the service's own geometry, no clipping). the service is paged, so we page.
"""

from __future__ import annotations

import json
import urllib.parse
from pathlib import Path

from site2sim.fetch import FetchError, Record, Source, file_entry
from site2sim.fetch.download import get_json
from site2sim.fetch.tuning import ARCGIS_MAX_PAGES, ARCGIS_PAGE_SIZE
from site2sim.request import Request, geo_bounds, site_hash

NAME = "usgs_3dhp"
VERSION = 1
SLOT = "hydrography"

SERVICE = "https://hydro.nationalmap.gov/arcgis/rest/services/3DHP_all/MapServer"
LAYERS = {"flowlines": 50, "waterbodies": 60}  # output file stem -> layer id
CRS = "EPSG:4326"

# the terms, as read on 2026-11-27: the usgs credits page says usgs data is in the public domain,
# and the service description says the data are open and asks products to acknowledge the usgs
LICENSE = "public domain"
LICENSE_URL = "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits"
CREDIT = "U.S. Geological Survey, The National Map, 3D Hydrography Program (3DHP)"
ACCURACY = (
    "not stated. the service says it is not for site-specific regulatory use. where no "
    "elevation-derived hydrography exists the lines come from the older NHD (workunitid NHD)"
)


def layer_url(layer: int) -> str:
    return f"{SERVICE}/{layer}/query"


def query_url(layer: int, bounds: tuple[float, float, float, float], offset: int = 0) -> str:
    """one page of a layer: every feature that intersects the box, in a fixed order."""
    q = {
        "where": "1=1",
        "geometry": ",".join(f"{v:.7f}" for v in bounds),
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "*",
        "outSR": "4326",
        "orderByFields": "OBJECTID",
        "resultOffset": str(offset),
        "resultRecordCount": str(ARCGIS_PAGE_SIZE),
        "f": "geojson",
    }
    return layer_url(layer) + "?" + urllib.parse.urlencode(q, quote_via=urllib.parse.quote)


def check_page(reply: dict, url: str) -> list[dict]:
    # arcgis answers an error with http 200 and an error object
    if not isinstance(reply, dict):
        raise FetchError(f"hydrography reply is not an object: {str(reply)[:200]}")
    if "error" in reply:
        raise FetchError(f"hydrography service error for {url}: {reply['error']}")
    if reply.get("type") != "FeatureCollection" or not isinstance(reply.get("features"), list):
        raise FetchError(f"hydrography reply is not a feature collection: {str(reply)[:200]}")
    return reply["features"]


def fetch_layer(layer: int, bounds: tuple[float, float, float, float]) -> list[dict]:
    """all features of a layer in the box. keeps asking while the service says it has more."""
    feats: list[dict] = []
    for _ in range(ARCGIS_MAX_PAGES):
        url = query_url(layer, bounds, len(feats))
        reply = get_json(url)
        page = check_page(reply, url)
        feats.extend(page)
        if not reply.get("exceededTransferLimit"):
            break
        if not page:
            raise FetchError(f"layer {layer} says more is left but sent an empty page")
    else:
        raise FetchError(f"layer {layer} still has more after {ARCGIS_MAX_PAGES} pages")
    ids = [f.get("id") for f in feats]
    if len(set(ids)) != len(ids):
        raise FetchError(f"layer {layer} sent a feature twice, paging went wrong")
    return sorted(feats, key=lambda f: f["id"])


def collection_bytes(feats: list[dict]) -> bytes:
    """stable text: sorted keys, one feature per line, so a rerun gives the same bytes."""
    lines = [json.dumps(f, sort_keys=True, ensure_ascii=False, separators=(",", ":")) for f in feats]
    body = ',\n'.join(lines)
    return ('{"type":"FeatureCollection","features":[\n' + body + "\n]}\n").encode("utf-8")


def service_credit() -> str:
    """the service's own credit line, which says when the data was refreshed."""
    info = get_json(SERVICE + "?f=pjson")
    if "error" in info or not info.get("copyrightText"):
        raise FetchError(f"hydrography service gave no credit text: {str(info)[:200]}")
    return info["copyrightText"]


def fetch(req: Request, out_dir: Path) -> Record:
    bounds = geo_bounds(req.frame, req.fetch_half_m, centre=req.centre_m)
    credit_text = service_credit()
    files, counts, types, units = [], {}, {}, {}
    for stem, layer in LAYERS.items():
        feats = fetch_layer(layer, bounds)
        path = Path(out_dir) / f"{stem}.geojson"
        path.write_bytes(collection_bytes(feats))
        files.append(file_entry(path))
        counts[stem] = len(feats)
        types[stem] = {}
        for f in feats:
            t = (f.get("properties") or {}).get("featuretypelabel")
            types[stem][t] = types[stem].get(t, 0) + 1
        units[stem] = sorted({(f.get("properties") or {}).get("workunitid") for f in feats} - {None})
    return Record(
        slot=SLOT,
        module=NAME,
        module_version=VERSION,
        site_sha256=site_hash(req),
        site_id=req.site_id,
        files=files,
        source=Source(
            name="USGS 3DHP (3D Hydrography Program), 3DHP_all map service",
            address=[SERVICE + "?f=pjson"] + [query_url(i, bounds) for i in LAYERS.values()],
            release=credit_text,
            license=LICENSE,
            license_url=LICENSE_URL,
            credit=CREDIT,
            accuracy=ACCURACY,
        ),
        native={
            "crs": CRS,
            "bounds": list(bounds),
            "pixel_size": None,
            "format": "geojson, lon/lat, as the service sends it, not clipped",
        },
        vertical_datum=None,
        extra={
            "layers": {k: v for k, v in LAYERS.items()},
            "feature_counts": counts,
            "feature_types": types,
            "workunits": units,
            "fetch_half_m": req.fetch_half_m,
            "page_size": ARCGIS_PAGE_SIZE,
        },
    )
