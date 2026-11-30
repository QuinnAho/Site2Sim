"""the tree asset table: one row per tree asset, its variants, the rows each species draws from, the scale
band and the mix by height. read from the land-use rule file's trees section (lane tm).

a row names its source (title, seller, listing, license, dates) and, per variant, the engine path and the
bounds height the engine reports for it with foliage. the placement rules (tree_place.py) pick a variant from
these heights, so a new asset is a new row in the rule file and nothing else in the pipeline.

english_oak: variants A to D of the pack, measured in lane x4, step 2, in the owner's project. the license
is the listing's own offer, published is the date the listing shows, date is the day it was installed.
grown_oak: eight oaks grown with PVE from the pack's graph in lane v1, heights measured there. they carry
the pack's listing and license.

build.json lists only the rows with a weight above 0 somewhere in the mix, so a pack-only file gives the
build it gave before the grown row existed.
"""

from __future__ import annotations

import numpy as np

from site2sim.process.land_use_rules import default_rules

PACK_FIELDS = ("asset", "title", "seller", "source", "listing", "license", "date", "published")

ASSETS: dict[str, dict] = {}
# species -> the asset rows it draws from, in table order
SPECIES_ROWS: dict[str, list[str]] = {}
# a tree draws among the variants whose scale is inside this band
SCALE_BAND: tuple[float, float] = (0.0, 0.0)
# (below_m or None, {row: weight}), rising, the last row None
MIX: list[tuple[float | None, dict[str, float]]] = []


def apply(rules: dict) -> None:
    """fill the table from a checked rules dict, in place. no trees section takes the default file's."""
    global SCALE_BAND
    t = rules.get("trees") or default_rules()["trees"]
    ASSETS.clear()
    ASSETS.update({k: {**v, "variants": {n: dict(x) for n, x in v["variants"].items()}}
                   for k, v in t["assets"].items()})
    SPECIES_ROWS.clear()
    SPECIES_ROWS.update({s: [r for r in ASSETS if r in rows] for s, rows in t["species"].items()})
    SCALE_BAND = (float(t["scale_band"][0]), float(t["scale_band"][1]))
    MIX.clear()
    MIX.extend((m["below_m"], dict(m["weights"])) for m in t["mix"])


def rows_in_use() -> list[str]:
    """the rows with a weight above 0 in some mix row, in table order."""
    return [r for r in ASSETS if any(w.get(r, 0) > 0 for _, w in MIX)]


def variants_of(asset: str) -> list[tuple[str, float]]:
    """the asset's variants in table order as (variant, bounds height in metres)."""
    return [(v, x["height_m"]) for v, x in ASSETS[asset]["variants"].items()]


def row_weights(height_m: np.ndarray, species: list[str]) -> np.ndarray:
    """(trees, rows in table order): each tree's weight for each row, from the mix row its height falls under,
    0 for a row its species does not draw from. pure on the table."""
    h = np.asarray(height_m, np.float64)
    rows = list(ASSETS)
    out = np.zeros((len(h), len(rows)))
    if not len(h):
        return out
    belows = [b for b, _ in MIX[:-1]]
    band = np.searchsorted(np.asarray(belows, np.float64), h, side="right")
    table = np.array([[w.get(r, 0.0) for r in rows] for _, w in MIX], np.float64)
    out[:] = table[band]
    member = np.array([[r in SPECIES_ROWS[s] for r in rows] for s in SPECIES_ROWS], dtype=bool)
    index = {s: i for i, s in enumerate(SPECIES_ROWS)}
    return out * member[[index[s] for s in species]]


def assets_block() -> list[dict]:
    """the build.json trees.assets list: one entry per variant of the rows in use, with the engine path and
    the bounds height."""
    out = []
    for name in rows_in_use():
        for v, x in ASSETS[name]["variants"].items():
            out.append({"variant": v, "asset": name, "path": x["path"], "bounds_height_m": x["height_m"]})
    return out


def packs_block(assets: list[dict]) -> list[dict]:
    """the site.json tree_assets list, read off build.json's own trees.assets: one entry per asset row in use,
    with its source, date and license and the variants it gives."""
    out = []
    for name in dict.fromkeys(a["asset"] for a in assets):
        row = ASSETS[name]
        out.append({"asset": name, **{k: row[k] for k in PACK_FIELDS if k != "asset"},
                    "variants": [a["variant"] for a in assets if a["asset"] == name]})
    return out


apply(default_rules())
