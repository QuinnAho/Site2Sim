"""buildings, roads, water, land and infrastructure from a pinned overture maps release.

one geoparquet file per overture type, for what intersects the fetch window, in lon/lat as the
release has it (no clipping, no reprojection). the release id is pinned in tuning.py.
overture keeps public files about 60 days, so a pin only holds while its release is published.
"""

from __future__ import annotations

import collections
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from site2sim.fetch import FetchError, Record, Source, file_entry
from site2sim.fetch.tuning import (
    OVERTURE_MAX_BYTES,
    OVERTURE_MAX_ROWS,
    OVERTURE_RELEASE,
    OVERTURE_TYPES,
    PARQUET_COMPRESSION,
)
from site2sim.request import Request, geo_bounds, site_hash

NAME = "overture"
VERSION = 1
SLOT = "vectors"
CRS = "EPSG:4326"

# the terms, as read on 2026-11-27 on the attribution page. the theme licence is the page's
# "license for theme". a row's own sources[] says which dataset it came from and under what licence
ATTRIBUTION_URL = "https://docs.overturemaps.org/attribution/"
THEME_LICENSE = {"base": "ODbL", "buildings": "ODbL", "transportation": "ODbL"}
# dataset name as it appears in sources[].dataset -> credit text from the page
CREDITS = {
    "OpenStreetMap": "© OpenStreetMap contributors. Available under the Open Database License.",
    "Microsoft ML Buildings": "Global ML Building Footprints, licensed by Microsoft under the ODbL.",
    "TomTom": "Data from TomTom.",
    "ESA WorldCover": "© ESA WorldCover project 2020 / Contains modified Copernicus Sentinel data (2020).",
    "Esri Community Maps": "Esri Community Maps contributors.",
    "Google Open Buildings": "Google Open Buildings.",
    "USGS 3DEP": "USGS 3D Elevation Program Digital Elevation Program.",
}
BASE_CREDIT = "Overture Maps Foundation"


def release_ids() -> list[str]:
    from overturemaps.core import get_available_releases

    return get_available_releases()[0]


def read_type(overture_type: str, bounds: tuple[float, float, float, float], release: str) -> pa.Table:
    """every row of a type that intersects the box, in the release's own schema."""
    from overturemaps.core import record_batch_reader

    reader = record_batch_reader(overture_type, bounds, release)
    if reader is None:
        raise FetchError(f"overture gave no reader for {overture_type} in {release}")
    return reader.read_all()


def stable_table(t: pa.Table) -> pa.Table:
    """rows sorted by id, and the file-level bbox taken out of the geo metadata (it was the dataset's)."""
    if t.num_rows:
        t = t.take(pc.sort_indices(t["id"]))
    meta = dict(t.schema.metadata or {})
    if b"geo" in meta:
        import json

        geo = json.loads(meta[b"geo"])
        for col in geo.get("columns", {}).values():
            col.pop("bbox", None)
        meta[b"geo"] = json.dumps(geo, sort_keys=True).encode("utf-8")
    return t.replace_schema_metadata(meta)


def source_counts(t: pa.Table) -> dict:
    """rows per (dataset, licence), from each row's own sources list."""
    c: collections.Counter = collections.Counter()
    if "sources" in t.schema.names:
        for srcs in t["sources"].to_pylist():
            for s in srcs or []:
                c[(s.get("dataset"), s.get("license"))] += 1
    return {f"{d} | {lic}": n for (d, lic), n in sorted(c.items(), key=lambda kv: str(kv[0]))}


def fetch(req: Request, out_dir: Path) -> Record:
    release = OVERTURE_RELEASE
    if release not in release_ids():
        raise FetchError(
            f"overture release {release} is not published. public files are kept about 60 days, "
            "so pick a current release in tuning.py and check the schema changes"
        )
    bounds = geo_bounds(req.frame, req.fetch_half_m, centre=req.centre_m)
    files, per_file, datasets, total_bytes = [], {}, set(), 0
    for otype, theme in OVERTURE_TYPES.items():
        t = stable_table(read_type(otype, bounds, release))
        if t.num_rows > OVERTURE_MAX_ROWS:
            raise FetchError(f"overture {otype} gave {t.num_rows} rows, over {OVERTURE_MAX_ROWS}")
        path = Path(out_dir) / f"{otype}.parquet"
        pq.write_table(t, path, compression=PARQUET_COMPRESSION)
        total_bytes += path.stat().st_size
        if total_bytes > OVERTURE_MAX_BYTES:
            raise FetchError(f"overture files passed {OVERTURE_MAX_BYTES} bytes, stopping")
        files.append(file_entry(path))
        counts = source_counts(t)
        datasets |= {k.split(" | ")[0] for k in counts}
        per_file[path.name] = {
            "type": otype,
            "theme": theme,
            "theme_license": THEME_LICENSE[theme],
            "rows": t.num_rows,
            "row_sources": counts,
        }
    unknown = sorted(datasets - set(CREDITS) - {"None"})
    if unknown:
        raise FetchError(f"overture rows come from {unknown}, whose credit text was not read")
    credit = BASE_CREDIT + ". " + " ".join(CREDITS[d] for d in sorted(datasets) if d in CREDITS)
    return Record(
        slot=SLOT,
        module=NAME,
        module_version=VERSION,
        site_sha256=site_hash(req),
        site_id=req.site_id,
        files=files,
        source=Source(
            name="Overture Maps Foundation, geoparquet release",
            address=[
                f"s3://overturemaps-us-west-2/release/{release}/theme={th}/type={ty}/"
                for ty, th in OVERTURE_TYPES.items()
            ],
            release=release,
            license="ODbL-1.0 for most rows, CC-BY-4.0 for ESA WorldCover rows. per file in extra.files",
            license_url=ATTRIBUTION_URL,
            credit=credit,
            accuracy="not stated. every row says its source dataset and confidence in sources[]",
        ),
        native={
            "crs": CRS,
            "bounds": list(bounds),
            "pixel_size": None,
            "format": "geoparquet, lon/lat, rows sorted by id, not clipped",
        },
        vertical_datum=None,
        extra={
            "files": per_file,
            "release": release,
            "release_note": "files are kept about 60 days, so reruns hold while this release is published",
            "tool": "overturemaps python package, record_batch_reader with an explicit release",
            "fetch_half_m": req.fetch_half_m,
        },
    )
