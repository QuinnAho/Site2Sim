"""the cover maps: one density map per plant group, from the four ground scores and the paint layers.

for each landscape vertex and each group:

    cover = bound * light[class] * wet(w) * steep[class] * open[class] * field(f) for each named field

bound is the sum of the group's paint layers' weights, 0 to 1, so cover is exactly 0 where bound is 0 (the
paint layers set the bounds, D-022). light and steep are one factor per class of the score. wet is three
factors at wet 0, 0.5 and 1 with a straight line between. open is optional, one factor per open ground
class, and only a cell that has a class (code 1 to 4) is multiplied by it. a group may also name any number
of fields (cliff_foot, channel), each three factors at the field's 0, 0.5 and 1 with a straight line between,
like wet. a group naming none is made exactly as before. every factor is 0 to 1, so
cover never rises above bound. pure: arrays in, arrays out. the files are engine_cover.py's.
"""

from __future__ import annotations

import numpy as np

from site2sim.process import ground_cover_tuning as T

NAME = "ground_cover"
VERSION = 2
METHOD = ("cover = bound * light[class] * wet(w) * steep[class] * open[class] * field(f) per plant group, "
          "bound the group's paint layers' weights summed (0 to 1), wet linear between its factors at 0, 0.5 "
          "and 1, open used only where an open ground class is set, field factors linear between 0, 0.5 and "
          "1 of a named field (cliff_foot, channel) where a group names one. factors from the land-use "
          "rules' ground_cover section, starting values, none measured on a site")
SOURCE = ("land-use rules, ground_cover section. starting values from docs/03 Ground Placement from Site "
          "Data section 4 and Forest Structure Rules S4 and S9, none measured on a site")
MAX_STEP = 255


def bound_of(weights: dict[str, np.ndarray], layers: list[str]) -> np.ndarray:
    """the sum of the named layers' 8-bit weights over 255, as float64 0 to 1."""
    total = sum(weights[n].astype(np.float64) for n in layers)
    return np.clip(total / MAX_STEP, 0.0, 1.0)


def class_factor(codes: np.ndarray, factors: list[float], first_code: int = 0) -> np.ndarray:
    """one factor per class code, code first_code the first entry. a code outside the table is an error."""
    c = np.asarray(codes).astype(np.int64) - first_code
    if c.size and (c.min() < 0 or c.max() >= len(factors)):
        raise ValueError(f"class codes {np.unique(codes).tolist()} are outside the {len(factors)} factors")
    return np.asarray(factors, dtype=np.float64)[c]


def wet_factor(wet: np.ndarray, factors: list[float]) -> np.ndarray:
    """the three wet factors at wet 0, 0.5 and 1, a straight line between. a cell with no value is dry."""
    w = np.clip(np.nan_to_num(np.asarray(wet, dtype=np.float64), nan=0.0), 0.0, 1.0)
    return np.interp(w, T.WET_POINTS, factors)


def field_factor(field: np.ndarray, factors: list[float]) -> np.ndarray:
    """the three factors of a named field at 0, 0.5 and 1, a straight line between. no value is 0."""
    f = np.clip(np.nan_to_num(np.asarray(field, dtype=np.float64), nan=0.0), 0.0, 1.0)
    return np.interp(f, T.FIELD_POINTS, factors)


def open_factor(open_codes: np.ndarray, factors: list[float]) -> np.ndarray:
    """1 where the cell has no open ground class (code 0), else the factor of its class (codes 1 to 4)."""
    codes = np.asarray(open_codes).astype(np.int64)
    out = np.ones(codes.shape, dtype=np.float64)
    has = codes > 0
    if has.any():
        out[has] = class_factor(codes[has], factors, first_code=T.OPEN_CODES[0])
    return out


def group_cover(row: dict, weights: dict[str, np.ndarray], light: np.ndarray, wet: np.ndarray,
                steep: np.ndarray, open_codes: np.ndarray | None = None,
                fields: dict[str, np.ndarray] | None = None) -> np.ndarray:
    """the cover of one group, float64 0 to 1, exactly 0 where its bound is 0. a field the group names and
    fields lacks is an error, not a silent 1."""
    bound = bound_of(weights, row["layers"])
    cover = bound * class_factor(light, row["light"]) * wet_factor(wet, row["wet"]) \
        * class_factor(steep, row["steep"])
    if row.get("open") is not None and open_codes is not None:
        cover = cover * open_factor(open_codes, row["open"])
    for name, factors in (row.get("fields") or {}).items():
        if fields is None or name not in fields:
            raise ValueError(f"the group names the field {name} and it was not given")
        cover = cover * field_factor(fields[name], factors)
    return np.where(bound > 0.0, np.clip(cover, 0.0, 1.0), 0.0)


def all_covers(groups: dict[str, dict], weights: dict[str, np.ndarray], light, wet, steep,
               open_codes=None, fields=None) -> dict[str, np.ndarray]:
    return {g: group_cover(row, weights, light, wet, steep, open_codes, fields) for g, row in groups.items()}


def to_8bit(cover: np.ndarray) -> np.ndarray:
    """cover 0 to 1 as uint8 0 to 255, rounded."""
    return np.rint(np.clip(np.asarray(cover, dtype=np.float64), 0.0, 1.0) * MAX_STEP).astype(np.uint8)


def from_8bit(img: np.ndarray) -> np.ndarray:
    return img.astype(np.float64) / MAX_STEP


def patch_mask(shape: tuple[int, int], origin_cm: tuple[float, float], pitch_cm: float,
               patch: dict | None) -> np.ndarray:
    """the vertices inside a patch's bounds (engine cm, x east and y south, half open), all of them for None.
    origin_cm is the engine position of the vertex at row 0, column 0."""
    if patch is None:
        return np.ones(shape, dtype=bool)
    x = origin_cm[0] + np.arange(shape[1]) * pitch_cm
    y = origin_cm[1] + np.arange(shape[0]) * pitch_cm
    cols = (x >= patch["x_min_cm"]) & (x < patch["x_max_cm"])
    rows = (y >= patch["y_min_cm"]) & (y < patch["y_max_cm"])
    return rows[:, None] & cols[None, :]


def group_stats(cover8: np.ndarray) -> dict:
    """mean cover and the share of vertices over HIGH_COVER, from the 8-bit map the engine reads."""
    c = from_8bit(cover8)
    return {"mean_cover": float(c.mean(dtype=np.float64)),
            "share_over_half": float((c > T.HIGH_COVER).mean())}


def expected_counts(cover8: np.ndarray, density_per_m2: float, pitch_m: float,
                    mask: np.ndarray | None = None) -> float:
    """instances a class puts on the cells: its density at cover 1 times the cover summed over the cells'
    area (pitch squared). from the 8-bit map, so a reader of the file gets the same number."""
    c = from_8bit(cover8)
    if mask is not None:
        c = c[mask]
    return float(density_per_m2 * pitch_m * pitch_m * c.sum(dtype=np.float64))
