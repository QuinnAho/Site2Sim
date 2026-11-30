"""the tree asset table: one row per tree asset, its variants, the rows each species draws from, the scale
band, the mix by height and the form term. read from the land-use rule file's trees section (lane tm, tl).

a row names its source (title, seller, listing, license, dates) and, per variant, the engine path and the
bounds height and width the engine reports for it with foliage. the placement rules (tree_place.py) pick a
variant from these, so a new asset is a new row in the rule file and nothing else in the pipeline.

a species maps to preference groups of rows, tried in order (lane tl): maple to [[norway_maple], [english_oak,
grown_oak]] draws its own stand-in first and the oaks when no maple fits. a plain list of rows is one group.
form_sigma, when set, weights each candidate by how its width over height fits the tree's crown (tree_place).

european_beech, norway_maple, baltic_pine: the Megaplants packs, measured in lane tl, step 1, the same way.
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
# species -> the asset rows it draws from, every group together, in table order
SPECIES_ROWS: dict[str, list[str]] = {}
# species -> its preference groups of rows, in the file's order, each group in table order
SPECIES_GROUPS: dict[str, list[list[str]]] = {}
# a tree draws among the variants whose scale is inside this band
SCALE_BAND: tuple[float, float] = (0.0, 0.0)
# (below_m or None, {row: weight}), rising, the last row None
MIX: list[tuple[float | None, dict[str, float]]] = []
# the width of the form term (tree_place.form_fit), None for no form term
FORM_SIGMA: float | None = None


def groups_of(entry: list) -> list[list[str]]:
    """a species entry as preference groups: a plain list of rows is one group."""
    return [list(g) for g in entry] if entry and isinstance(entry[0], list) else [list(entry)]


def apply(rules: dict) -> None:
    """fill the table from a checked rules dict, in place. no trees section takes the default file's."""
    global SCALE_BAND, FORM_SIGMA
    t = rules.get("trees") or default_rules()["trees"]
    ASSETS.clear()
    ASSETS.update({k: {**v, "variants": {n: dict(x) for n, x in v["variants"].items()}}
                   for k, v in t["assets"].items()})
    SPECIES_GROUPS.clear()
    SPECIES_GROUPS.update({s: [[r for r in ASSETS if r in g] for g in groups_of(e)]
                           for s, e in t["species"].items()})
    SPECIES_ROWS.clear()
    SPECIES_ROWS.update({s: [r for r in ASSETS if any(r in g for g in gs)]
                         for s, gs in SPECIES_GROUPS.items()})
    SCALE_BAND = (float(t["scale_band"][0]), float(t["scale_band"][1]))
    MIX.clear()
    MIX.extend((m["below_m"], dict(m["weights"])) for m in t["mix"])
    FORM_SIGMA = float(t["form_sigma"]) if t.get("form_sigma") is not None else None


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


def row_ranks(species: list[str]) -> np.ndarray:
    """(trees, rows in table order): the preference group each row is in for each tree's species, 0 first.
    a row the species does not draw from gets the group count, past every group. pure on the table."""
    rows = list(ASSETS)
    names = list(SPECIES_GROUPS)
    table = np.array([[next((i for i, g in enumerate(SPECIES_GROUPS[s]) if r in g), len(SPECIES_GROUPS[s]))
                       for r in rows] for s in names], np.int64).reshape(len(names), len(rows))
    index = {s: i for i, s in enumerate(names)}
    return table[[index[s] for s in species]] if len(species) else np.zeros((0, len(rows)), np.int64)


def variant_widths() -> np.ndarray:
    """every variant's bounds width in metres in table order, nan where the row gives none."""
    return np.array([x.get("width_m", np.nan) for r in ASSETS.values() for x in r["variants"].values()],
                    np.float64)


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
