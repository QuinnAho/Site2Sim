"""the site package: its folder names, file names and the all-or-nothing write.

these names are an interface (lane 1c, "names are an interface"). the engine step and every
later layer read them, so they change only with a decision log entry and a schema bump.
"""

from __future__ import annotations

import contextlib
import json
import shutil
from pathlib import Path

SCHEMA_VERSION = "0.10.0"
RULES_COPY = "land_use_rules.json"

MANIFEST = "site.json"
RAW_DIR = "raw"
LAYERS_DIR = "layers"
VECTORS_DIR = "layers/vectors"
UNREAL_DIR = "unreal"
VALIDATION_DIR = "validation"
BUILD_JSON = "unreal/build.json"
HEIGHT_PNG = "unreal/height.png"
REPORT = "validation/report.json"
ATTRIBUTION = "ATTRIBUTION.md"

# what process owns inside a site folder. raw/ belongs to fetch and is never touched here
OWNED = (LAYERS_DIR, UNREAL_DIR, VALIDATION_DIR, MANIFEST, ATTRIBUTION, RULES_COPY)

STAGE = ".package.partial"
OLD = ".package.old"


def json_bytes(d: dict) -> bytes:
    # \n on every platform and a fixed key order, so the bytes and their hash never depend on the machine
    return (json.dumps(d, indent=2, sort_keys=False, ensure_ascii=False) + "\n").encode("utf-8")


def write_json(path: Path, d: dict) -> None:
    Path(path).write_bytes(json_bytes(d))


def read_json(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def inside(folder: Path, rel: str) -> Path:
    """folder / rel, refusing a path that climbs out of the folder."""
    p = (Path(folder) / rel).resolve()
    if not p.is_relative_to(Path(folder).resolve()):
        raise ValueError(f"{rel!r} points outside the package")
    return p


@contextlib.contextmanager
def staged(site: Path):
    """yield an empty stage folder. on success its contents replace what process owns in site/.

    a failure leaves the site exactly as it was. a stale validation/ goes too, since its report
    described the package being replaced.
    """
    site = Path(site)
    stage, old = site / STAGE, site / OLD
    for p in (stage, old):
        shutil.rmtree(p, ignore_errors=True)
    stage.mkdir(parents=True)
    moved: list[str] = []
    placed: list[str] = []
    try:
        yield stage
        old.mkdir()
        for name in OWNED:
            if (site / name).exists():
                (site / name).rename(old / name)
                moved.append(name)
        for name in OWNED:
            if (stage / name).exists():
                (stage / name).rename(site / name)
                placed.append(name)
    except BaseException:
        # undo in reverse: take out what was placed, put back what was moved aside
        for name in placed:
            p = site / name
            shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)
        for name in moved:
            (old / name).rename(site / name)
        shutil.rmtree(stage, ignore_errors=True)
        shutil.rmtree(old, ignore_errors=True)
        raise
    shutil.rmtree(stage, ignore_errors=True)
    shutil.rmtree(old, ignore_errors=True)
