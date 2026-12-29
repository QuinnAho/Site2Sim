"""fetch slot: each module brings one source's window for a site into raw/<slot>/, untouched.

a module is one file with `NAME`, `VERSION` and `fetch(request, out_dir) -> Record`. it writes its
files into out_dir and returns the record. add one line to MODULES to register it.
the glue here writes the record and swaps the folder in only when everything worked.
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib
import json
import os
import shutil
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from site2sim.request import Request

# slot -> module name -> python module (imported on demand)
MODULES = {
    "biome": {"landfire_evt": "site2sim.fetch.landfire_evt"},
    "canopy": {"meta_chm_v2": "site2sim.fetch.meta_chm_v2"},
    "elevation": {"usgs_3dep": "site2sim.fetch.usgs_3dep"},
    "forest_type": {"usfs_bigmap": "site2sim.fetch.usfs_bigmap"},
    "hydrography": {"usgs_3dhp": "site2sim.fetch.usgs_3dhp"},
    "imagery": {
        "naip_usgs": "site2sim.fetch.naip_usgs",
        "naip_mirror": "site2sim.fetch.naip_mirror",
    },
    "ref_elevation": {"copernicus_glo30": "site2sim.fetch.copernicus_glo30"},
    "vectors": {"overture": "site2sim.fetch.overture"},
}

RECORD_NAME = "fetch.json"
REPO_ROOT = Path(__file__).resolve().parents[4]


class FetchError(RuntimeError):
    """a loud failure: no cover, a hole, unread terms, a service that will not answer."""


@dataclass
class Source:
    name: str
    address: list[str]  # where the bytes came from
    release: str  # release or publication date as the source states it
    license: str
    license_url: str
    credit: str
    accuracy: str  # stated accuracy, or where the source says to look for it


@dataclass
class FileEntry:
    name: str
    sha256: str  # the file's bytes
    bytes: int
    data_sha256: str | None = None  # the pixel values, so a re-encode can still match


@dataclass
class Record:
    slot: str
    module: str
    module_version: int
    site_sha256: str  # the site's geometry only, not the whole request, so a new slot keeps old records
    site_id: str
    files: list[FileEntry]
    source: Source
    native: dict  # crs, bounds, pixel size, shape, transform of the window as written
    vertical_datum: str | None
    schema: int = 1  # the record's own format number
    extra: dict = field(default_factory=dict)


def sites_dir() -> Path:
    return Path(os.environ.get("S2S_SITES_DIR", REPO_ROOT / "sites"))


def cache_dir() -> Path:
    return Path(os.environ.get("S2S_CACHE_DIR", REPO_ROOT / "cache"))


def get_module(slot: str, name: str):
    if slot not in MODULES:
        raise FetchError(f"unknown slot {slot!r}, known: {sorted(MODULES)}")
    if name not in MODULES[slot]:
        raise FetchError(f"unknown module {name!r} for slot {slot!r}, known: {sorted(MODULES[slot])}")
    return importlib.import_module(MODULES[slot][name])


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def array_sha256(a: np.ndarray) -> str:
    """hash of the values, shape and dtype, little endian, so the same data gives the same hash."""
    a = np.ascontiguousarray(a, dtype=a.dtype.newbyteorder("<"))
    h = hashlib.sha256(f"{a.dtype.str}|{'x'.join(map(str, a.shape))}|".encode())
    h.update(a.tobytes())
    return h.hexdigest()


def file_entry(path: Path, data: np.ndarray | None = None) -> FileEntry:
    return FileEntry(
        name=path.name,
        sha256=file_sha256(path),
        bytes=path.stat().st_size,
        data_sha256=None if data is None else array_sha256(data),
    )


def check_source(src: Source) -> None:
    """a module whose terms were not read has empty terms fields, and that is a loud failure."""
    empty = [k for k in ("name", "license", "license_url", "credit") if not getattr(src, k).strip()]
    if empty or not src.address:
        missing = ", ".join(empty) or "address"
        raise FetchError(f"source terms not recorded ({missing}), so nothing is written")


def record_dict(rec: Record) -> dict:
    return asdict(rec)


def write_record(rec: Record, out_dir: Path) -> Path:
    check_source(rec.source)
    p = Path(out_dir) / RECORD_NAME
    p.write_text(json.dumps(record_dict(rec), indent=2) + "\n", encoding="utf-8")
    return p


@contextlib.contextmanager
def atomic_dir(target: Path):
    """yield a temp folder beside target. on success it replaces target, on failure nothing is left."""
    target = Path(target)
    # remember which parents this call makes, so a failure can take them away again
    made = [p for p in [target.parent, *target.parent.parents] if not p.exists()]
    tmp = target.parent / f".{target.name}.partial"
    old = target.parent / f".{target.name}.old"
    try:
        tmp.parent.mkdir(parents=True, exist_ok=True)
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir()
        yield tmp
        # windows will not rename over a folder, so move the old one aside first
        shutil.rmtree(old, ignore_errors=True)
        if target.exists():
            target.rename(old)
        tmp.rename(target)
        shutil.rmtree(old, ignore_errors=True)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        if old.exists() and not target.exists():
            old.rename(target)
        for p in made:  # nearest first
            with contextlib.suppress(OSError):
                p.rmdir()
        raise


def run_slot(req: Request, slot: str, root: Path | None = None) -> tuple[Record, Path]:
    """fetch one slot of the request into <root>/<site id>/raw/<slot>/."""
    if slot not in req.modules:
        raise FetchError(f"the request names no module for slot {slot!r}")
    mod = get_module(slot, req.modules[slot])
    target = (sites_dir() if root is None else Path(root)) / req.site_id / "raw" / slot
    with atomic_dir(target) as tmp:
        rec = mod.fetch(req, tmp)
        write_record(rec, tmp)
    return rec, target
