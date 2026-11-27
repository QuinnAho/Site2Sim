"""pure functions of the report: what kind a layer is, colour ramps, shading, class colours, scale and
coordinate maths. no file or page work in here."""

from __future__ import annotations

import colorsys
import math

import numpy as np

from site2sim.report import tuning as T


def is_vector_entry(entry: dict) -> bool:
    f = str(entry.get("file", "")).lower()
    named = f.endswith((".parquet", ".geoparquet"))
    return named or entry.get("kind") == "vector" or "geometry_type" in entry


def classify_layer(entry: dict, count: int | None = None, dtype: str | None = None,
                   has_table: bool = False) -> str:
    """one of vector, height, ramp, imagery, class, none. from the manifest entry and the file's shape."""
    if is_vector_entry(entry):
        return "vector"
    if count is None or dtype is None:
        return "none"
    lid = str(entry.get("id", "")).lower()
    units = str(entry.get("units") or "").lower()
    if dtype == "uint8" and count >= T.IMAGERY_MIN_BANDS:
        return "imagery"
    if count != 1:
        return "none"
    if has_table or units in T.CLASS_UNITS:
        return "class"
    if not dtype.startswith(("float", "int", "uint")):
        return "none"
    if not dtype.startswith("float") and not units:
        return "class"
    if units in T.METRE_UNITS and any(h in lid for h in T.HEIGHT_ID_HINTS):
        return "height"
    return "ramp"


def ramp_name(entry: dict) -> str:
    return T.RAMP_BY_UNITS.get(str(entry.get("units") or "").lower(), "generic")


def interp_stops(stops, t):
    """rgb (float, 0..255) at t in 0..1 along the stops, any array shape in, shape + (3,) out."""
    t = np.clip(np.asarray(t, dtype=np.float64), 0.0, 1.0)
    xs = [s[0] for s in stops]
    return np.stack([np.interp(t, xs, [s[k] for s in stops]) for k in (1, 2, 3)], axis=-1)


def ramp_indices(values: np.ndarray, lo: float, hi: float, levels: int = T.RAMP_LEVELS) -> np.ndarray:
    """uint8 palette index per cell: 0 for a non-finite value, 1 .. levels from lo to hi (clipped)."""
    v = np.asarray(values, dtype=np.float64)
    ok = np.isfinite(v)
    span = (hi - lo) if hi > lo else 1.0
    t = np.clip((np.where(ok, v, lo) - lo) / span, 0.0, 1.0)
    idx = 1 + np.rint(t * (levels - 1)).astype(np.int64)
    return np.where(ok, idx, 0).astype(np.uint8)


def ramp_palette(stops, levels: int = T.RAMP_LEVELS) -> list[int]:
    """flat palette for a P image: entry 0 is a placeholder (drawn transparent), then the ramp."""
    rgb = np.rint(interp_stops(stops, np.linspace(0.0, 1.0, levels))).astype(np.uint8)
    return [0, 0, 0, *rgb.reshape(-1).tolist()]


def hillshade(h: np.ndarray, pitch: float, azimuth_deg: float, altitude_deg: float,
              exaggeration: float) -> np.ndarray:
    """0..1 light on each cell. rows run north to south. light azimuth is clockwise from north."""
    h = np.asarray(h, dtype=np.float64) * exaggeration
    dz_dn, dz_de = np.gradient(h, pitch)  # axis 0 is south, axis 1 is east
    dz_dn = -dz_dn  # to metres north
    inv = 1.0 / np.sqrt(dz_de**2 + dz_dn**2 + 1.0)
    az, alt = math.radians(azimuth_deg), math.radians(altitude_deg)
    le, ln, lu = math.sin(az) * math.cos(alt), math.cos(az) * math.cos(alt), math.sin(alt)
    return np.clip((-dz_de * le - dz_dn * ln + lu) * inv, 0.0, 1.0)


def relief_rgb(h: np.ndarray, lo: float, hi: float, pitch: float):
    """uint8 rgb of height tint times shading, and a bool mask of the cells that have a height."""
    ok = np.isfinite(h)
    filled = np.where(ok, h, lo)
    light = hillshade(filled, pitch, T.LIGHT_AZIMUTH_DEG, T.LIGHT_ALTITUDE_DEG, T.VERTICAL_EXAGGERATION)
    t = (filled - lo) / ((hi - lo) if hi > lo else 1.0)
    tint = interp_stops(T.RELIEF_TINT, t)
    # a flat cell gets sin(altitude) light, so divide that out and flat ground keeps its tint
    rel = np.clip(light / math.sin(math.radians(T.LIGHT_ALTITUDE_DEG)), 0, 1.3)
    gain = T.SHADE_AMBIENT + (1.0 - T.SHADE_AMBIENT) * rel
    return np.clip(np.rint(tint * gain[..., None]), 0, 255).astype(np.uint8), ok


def parse_class_table(obj) -> dict[int, dict]:
    """code -> {name, colour or None} from a dict, a list of dicts or a list of pairs. junk gives {}."""
    out: dict[int, dict] = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            try:
                code = int(k)
            except (TypeError, ValueError):
                continue
            if isinstance(v, dict):
                nk = next((n for n in T.CLASS_NAME_KEYS if n in v), None)
                out[code] = {"name": str(v[nk]) if nk else str(code), "colour": v.get("colour")}
            else:
                out[code] = {"name": None if v is None else str(v), "colour": None}
    elif isinstance(obj, list):
        for row in obj:
            if isinstance(row, dict):
                ck = next((k for k in T.CLASS_CODE_KEYS if k in row), None)
                nk = next((k for k in T.CLASS_NAME_KEYS if k in row), None)
                if ck is None:
                    continue
                try:
                    code = int(row[ck])
                except (TypeError, ValueError):
                    continue
                name = row[nk] if nk else str(code)
                out[code] = {"name": None if name is None else str(name), "colour": row.get("colour")}
            elif isinstance(row, (list, tuple)) and len(row) >= 2:
                try:
                    out[int(row[0])] = {"name": str(row[1]), "colour": None}
                except (TypeError, ValueError):
                    continue
    return out


def class_colour(code: int, given: str | None = None) -> str:
    """the colour a class code is drawn with: its own if valid, else by code, always the same."""
    if isinstance(given, str) and len(given) == 7 and given.startswith("#"):
        try:
            int(given[1:], 16)
            return given.lower()
        except ValueError:
            pass
    # golden-angle hue by code, lightness alternating so codes next to each other still differ
    h = (code * T.CLASS_HUE_STEP) % 360.0 / 360.0
    r, g, b = colorsys.hls_to_rgb(h, (0.45, 0.60, 0.35)[code % 3], 0.65)
    return f"#{round(r * 255):02x}{round(g * 255):02x}{round(b * 255):02x}"


def hex_to_rgb(c: str) -> tuple[int, int, int]:
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def vector_colour(index: int) -> str:
    return T.VECTOR_COLOURS[index % len(T.VECTOR_COLOURS)]


def grid_box(transform: list[float], width: int, height: int) -> dict:
    """west, north edge and size in metres from the manifest's six-number transform."""
    a, _b, c, _d, e, f = transform
    return {"x0": c, "y0": f, "pitch": a, "w": width, "h": height,
            "east": c + a * width, "south": f + e * height}


def latlon_lattice(frame, box: dict, n: int, to_geo) -> dict:
    """an n by n lattice of latitude and longitude over the grid, row 0 north. the page interpolates it."""
    es = np.linspace(box["x0"], box["east"], n)
    ns = np.linspace(box["y0"], box["south"], n)
    ee, nn = np.meshgrid(es, ns)
    lat, lon = to_geo(frame, ee, nn)
    return {"n": n, "lat": np.round(lat, 7).tolist(), "lon": np.round(lon, 7).tolist()}


def display_number(v):
    """a measured number for the page: floats to a few significant digits, whole numbers as they are.
    display only, the report file keeps every digit."""
    if v is None:
        return None
    if isinstance(v, bool) or isinstance(v, int):
        return v
    return float(f"{v:.{T.DISPLAY_DIGITS}g}")


def share_text(count: int, total: int) -> str:
    p = 100.0 * count / total
    return "under 0.1%" if p < 0.05 else f"{p:.1f}%"


def share_percent(share: float) -> str:
    """a 0 to 1 share as a percentage, the same wording as share_text."""
    p = 100.0 * share
    return "under 0.1%" if p < 0.05 else f"{p:.1f}%"


def weight_rgba(weights: np.ndarray, colour: str) -> np.ndarray:
    """one surface's 0 to 255 weight as its own colour, with the weight as opacity."""
    w = np.asarray(weights)
    out = np.zeros(w.shape + (4,), dtype=np.uint8)
    out[..., :3] = hex_to_rgb(colour)
    out[..., 3] = w.astype(np.uint8)
    return out


def tree_pixels(east, north, radius_m, box: dict, scale: float, min_px: float):
    """dot centres and radii in picture pixels, from site metres. a missing radius gets the minimum."""
    px = (np.asarray(east, dtype=np.float64) - box["x0"]) / box["pitch"]
    py = (box["y0"] - np.asarray(north, dtype=np.float64)) / box["pitch"]
    r = np.asarray(radius_m, dtype=np.float64) * scale / box["pitch"]
    r = np.where(np.isfinite(r), np.maximum(r, min_px), min_px)
    return px, py, r
