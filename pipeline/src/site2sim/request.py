"""a site request: what to build and which module fills each slot. read it, check it, derive the geometry.

pure apart from load_request, which only reads the file.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from site2sim.fetch.tuning import EDGE_POINTS, FETCH_MARGIN_M
from site2sim.frames.landscape_layout import Layout, layout_for_extent
from site2sim.frames.site_frame import SiteFrame, site_to_geo

SITE_ID = re.compile(r"^[a-z0-9_]{1,64}$")
KEYS = {"site_id", "centre", "radius_m", "pitch_m", "seed", "fetch_margin_m", "modules", "rules"}


class RequestError(ValueError):
    pass


@dataclass(frozen=True)
class Request:
    site_id: str
    lat: float
    lon: float
    radius_m: float
    pitch_m: float
    seed: int
    fetch_margin_m: float
    modules: dict[str, str]  # slot -> module name
    rules: str | None = None  # land-use rules file, as written in the request, relative to it
    rules_base: Path | None = field(default=None, compare=False)  # the request file's folder

    @property
    def rules_path(self) -> Path | None:
        if self.rules is None:
            return None
        return (self.rules_base or Path.cwd()) / self.rules

    @property
    def frame(self) -> SiteFrame:
        return SiteFrame(self.lat, self.lon)

    @property
    def layout(self) -> Layout:
        return layout_for_extent(2 * self.radius_m, self.pitch_m)

    @property
    def site_half_m(self) -> float:
        # the square the landscape really spans, which is a little over the radius once the
        # layout rounds up to whole sections
        return (self.layout.vertices - 1) / 2 * self.pitch_m

    @property
    def fetch_half_m(self) -> float:
        return self.site_half_m + self.fetch_margin_m

    def to_dict(self) -> dict:
        return {
            "site_id": self.site_id,
            "centre": {"lat": self.lat, "lon": self.lon},
            "radius_m": self.radius_m,
            "pitch_m": self.pitch_m,
            "seed": self.seed,
            "fetch_margin_m": self.fetch_margin_m,
            "modules": dict(sorted(self.modules.items())),
            **({"rules": self.rules} if self.rules is not None else {}),
        }


def _number(d: dict, key: str, positive: bool = True) -> float:
    v = d.get(key)
    if isinstance(v, bool) or not isinstance(v, int | float) or not math.isfinite(v):
        raise RequestError(f"{key} must be a finite number, got {v!r}")
    if positive and v <= 0:
        raise RequestError(f"{key} must be positive, got {v}")
    return float(v)


def parse_request(d: dict, base: Path | None = None) -> Request:
    if not isinstance(d, dict):
        raise RequestError("a request is a json object")
    unknown = set(d) - KEYS
    if unknown:
        raise RequestError(f"unknown keys {sorted(unknown)}")
    missing = (KEYS - {"fetch_margin_m", "rules"}) - set(d)
    if missing:
        raise RequestError(f"missing keys {sorted(missing)}")

    site_id = d["site_id"]
    if not isinstance(site_id, str) or not SITE_ID.match(site_id):
        raise RequestError(f"site_id must be 1-64 of a-z, 0-9 and _, got {site_id!r}")
    centre = d["centre"]
    if not isinstance(centre, dict) or set(centre) != {"lat", "lon"}:
        raise RequestError("centre must be {lat, lon}")
    lat = _number(centre, "lat", positive=False)
    lon = _number(centre, "lon", positive=False)
    seed = d["seed"]
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise RequestError(f"seed must be an integer, got {seed!r}")
    margin = _number(d, "fetch_margin_m", positive=False) if "fetch_margin_m" in d else FETCH_MARGIN_M
    if margin < 0:
        raise RequestError(f"fetch_margin_m must not be negative, got {margin}")
    modules = d["modules"]
    if (
        not isinstance(modules, dict)
        or not modules
        or not all(isinstance(k, str) and isinstance(v, str) for k, v in modules.items())
    ):
        raise RequestError("modules must map each slot name to one module name")

    rules = d.get("rules")
    if "rules" in d and (not isinstance(rules, str) or not rules):
        raise RequestError(f"rules must be a path to a land-use rules file, got {rules!r}")

    req = Request(
        site_id=site_id,
        lat=lat,
        lon=lon,
        radius_m=_number(d, "radius_m"),
        pitch_m=_number(d, "pitch_m"),
        seed=seed,
        fetch_margin_m=margin,
        modules=dict(modules),
        rules=rules,
        rules_base=base,
    )
    try:
        req.frame  # noqa: B018 - checks the centre range
        req.layout  # noqa: B018 - checks a landscape fits
    except ValueError as e:
        raise RequestError(str(e)) from e
    return req


def load_request(path: Path) -> Request:
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise RequestError(f"cannot read request {path}: {e}") from e
    return parse_request(d, Path(path).resolve().parent)


def request_hash(req: Request) -> str:
    """sha256 of the request in a canonical form, so key order and 1000 vs 1000.0 do not matter."""
    text = json.dumps(req.to_dict(), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def site_hash(req: Request) -> str:
    """sha256 of the geometry alone (site, centre, radius, pitch, margin), what a raw window depends on.

    no seed and no modules, so adding a slot to a request leaves earlier records valid.
    """
    d = req.to_dict()
    geo = {k: d[k] for k in ("site_id", "centre", "radius_m", "pitch_m", "fetch_margin_m")}
    text = json.dumps(geo, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def square_ring(half_m: float, n: int = EDGE_POINTS) -> tuple[np.ndarray, np.ndarray]:
    """east, north of points round a square of half side half_m, n per edge, corners included."""
    t = np.linspace(-half_m, half_m, n)
    full = np.full(n, half_m)
    east = np.concatenate([t, full, t[::-1], -full])
    north = np.concatenate([full, t[::-1], -full, t])
    return east, north


def geo_bounds(frame: SiteFrame, half_m: float, n: int = EDGE_POINTS) -> tuple[float, float, float, float]:
    """(min lon, min lat, max lon, max lat) of the square, edges included, not just corners."""
    lat, lon = site_to_geo(frame, *square_ring(half_m, n))
    return float(np.min(lon)), float(np.min(lat)), float(np.max(lon)), float(np.max(lat))
