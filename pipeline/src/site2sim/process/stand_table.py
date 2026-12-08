"""the understory's stand table, built once from the forest inventory's public Ohio tables (lane us, step 1).

live trees of 1.0 to 4.9 in dbh on forested plots of the picked counties, by forest type group, in the
inventory's 2 inch classes: stems per hectare, height quantiles and species shares. the stems per hectare
are a pooled ratio estimate, the trees' TPA_UNADJ summed over the plots' conditions of a group over those
conditions' CONDPROP_UNADJ, so no stratum weights. the research note's estimate service numbers sit beside
them in the file as a cross-check.

    uv run python -m site2sim.process.stand_table <folder with OH_PLOT.csv, OH_COND.csv, OH_TREE.csv>

writes rules/understory_stand.json. the csv files come from the DataMart and stay out of git (cache/).
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[1] / "rules" / "understory_stand.json"
URL = "https://apps.fs.usda.gov/fia/datamart/CSV/"
STATECD = 39
# the research note's 12 southeast Ohio counties: Athens, Gallia, Hocking, Jackson, Lawrence, Meigs, Morgan,
# Perry, Ross, Scioto, Vinton, Washington
COUNTIES = (9, 53, 73, 79, 87, 105, 115, 127, 141, 145, 163, 167)
# one panel cycle, the years of the 2025 evaluation's current inventory, each plot's latest visit in it
INVYR = (2021, 2025)
# the inventory's 2 inch classes that are the understory, dbh in inches
CLASSES = {"thin": (1.0, 2.95), "thick": (2.95, 4.95)}
CLASS_CM = {"thin": [2.5, 7.4], "thick": [7.6, 12.4]}
# forest type groups by FORTYPCD hundreds: 500 oak-hickory, 800 maple-beech-birch, the rest pooled
GROUPS = {"500": (500, 600), "800": (800, 900)}
# the height quantiles kept, probability and height in metres. the ends are p1 and p99
PROBS = (0.0, 0.05, 0.25, 0.5, 0.75, 0.95, 1.0)
QUANT = (0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99)
FT_M, ACRE_HA = 0.3048, 0.40468564224
# inventory species codes to the pipeline's species groups (tree_tuning.SPECIES), the rest "other"
SPECIES = {
    "oak": [(800, 848)], "hickory": [(400, 414)], "maple": [(310, 321)], "beech": [(531, 532)],
    "tulip_poplar": [(621, 622)], "hemlock": [(260, 262)], "pine": [(100, 143)],
    "ash_elm": [(540, 549), (970, 978)], "sycamore": [(731, 732)],
}
# the research note, section 3: the estimate service, 2025 evaluation, the same counties, stems per hectare
SERVICE_PER_HA = {"500": {"thin": 813, "thick": 252}, "800": {"thin": 554, "thick": 185}}


def species_of(spcd: np.ndarray) -> np.ndarray:
    out = np.full(len(spcd), "other", dtype=object)
    for name, spans in SPECIES.items():
        for lo, hi in spans:
            out[(spcd >= lo) & (spcd < hi)] = name
    return out


def group_of(fortypcd: np.ndarray) -> np.ndarray:
    out = np.full(len(fortypcd), "other", dtype=object)
    for name, (lo, hi) in GROUPS.items():
        out[(fortypcd >= lo) & (fortypcd < hi)] = name
    return out


def latest_plots(plot: dict) -> np.ndarray:
    """the plot CNs kept: forested plots of the counties, each location's latest visit inside INVYR."""
    ok = ((plot["STATECD"] == STATECD) & np.isin(plot["COUNTYCD"], COUNTIES) & (plot["INVYR"] >= INVYR[0])
          & (plot["INVYR"] <= INVYR[1]))
    loc = plot["UNITCD"] * 10**8 + plot["COUNTYCD"] * 10**5 + plot["PLOT"]
    idx = np.flatnonzero(ok)
    order = idx[np.lexsort((-plot["INVYR"][idx], loc[idx]))]
    _, first = np.unique(loc[order], return_index=True)
    return plot["CN"][order[first]]


def build(plot: dict, cond: dict, tree: dict) -> dict:
    """the stand table from the three tables as dicts of numpy columns. pure."""
    cns = latest_plots(plot)
    c_ok = np.isin(cond["PLT_CN"], cns) & (cond["COND_STATUS_CD"] == 1) & (cond["FORTYPCD"] > 0)
    c_group = group_of(cond["FORTYPCD"][c_ok])
    key = lambda p, c: p.astype(np.int64) * 100 + c.astype(np.int64)  # noqa: E731
    cond_key = key(cond["PLT_CN"][c_ok], cond["CONDID"][c_ok])
    t_key = key(tree["PLT_CN"], tree["CONDID"])
    pos = np.searchsorted(np.sort(cond_key), t_key)
    order = np.argsort(cond_key)
    pos = np.clip(pos, 0, max(len(cond_key) - 1, 0))
    hit = (cond_key[order][pos] == t_key) if len(cond_key) else np.zeros(len(t_key), bool)
    t_group = np.where(hit, c_group[order][pos] if len(cond_key) else "", "")
    live = hit & (tree["STATUSCD"] == 1) & np.isfinite(tree["DIA"])
    sp = species_of(tree["SPCD"])
    groups = {}
    for g in (*GROUPS, "other"):
        in_g = c_group == g
        acres = float(cond["CONDPROP_UNADJ"][c_ok][in_g].sum())
        out = {"plots": int(len(np.unique(cond["PLT_CN"][c_ok][in_g]))),
               "condition_acres": round(acres, 3), "classes": {}}
        for k, (lo, hi) in CLASSES.items():
            sel = live & (t_group == g) & (tree["DIA"] >= lo) & (tree["DIA"] < hi)
            tpa = tree["TPA_UNADJ"][sel]
            h = tree["HT"][sel]
            good = np.isfinite(h) & (h > 0)
            q = np.quantile(h[good] * FT_M, QUANT) if good.any() else np.zeros(len(QUANT))
            shares = {s: round(float(tpa[sp[sel] == s].sum() / max(tpa.sum(), 1e-12)), 4)
                      for s in (*SPECIES, "other")}
            out["classes"][k] = {
                "trees": int(sel.sum()), "with_height": int(good.sum()),
                "per_ha": round(float(tpa.sum()) / max(acres, 1e-12) / ACRE_HA, 1),
                "height_m": [round(float(v), 3) for v in q],
                "species": {s: v for s, v in shares.items() if v > 0},
            }
        groups[g] = out
    return {"plots": int(len(cns)), "groups": groups}


def read_csv(path: Path, cols: list[str]) -> dict:
    from pyarrow import csv as pacsv

    t = pacsv.read_csv(path, convert_options=pacsv.ConvertOptions(include_columns=cols))
    return {c: t.column(c).to_numpy(zero_copy_only=False).astype(np.float64)
            if c in ("DIA", "HT", "TPA_UNADJ", "CONDPROP_UNADJ") else
            np.nan_to_num(t.column(c).to_numpy(zero_copy_only=False).astype(np.float64)).astype(np.int64)
            for c in cols}


def main(folder: str) -> None:
    f = Path(folder)
    plot = read_csv(f / "OH_PLOT.csv", ["CN", "INVYR", "STATECD", "UNITCD", "COUNTYCD", "PLOT"])
    cond = read_csv(f / "OH_COND.csv", ["PLT_CN", "CONDID", "COND_STATUS_CD", "FORTYPCD", "CONDPROP_UNADJ"])
    tree = read_csv(f / "OH_TREE.csv", ["PLT_CN", "CONDID", "STATUSCD", "SPCD", "DIA", "HT", "TPA_UNADJ"])
    doc = {
        "_about": "the understory stand table (lane us): live trees of 2.5 to 12.4 cm dbh by forest type "
                  "group, per hectare of forested condition, with height quantiles (probs to height_m) and "
                  "species shares by stems. built by process/stand_table.py from the csv files named in "
                  "source. 'other' groups every forest type outside oak-hickory and maple-beech-birch.",
        "source": {
            "title": "USDA Forest Service, Forest Inventory and Analysis, FIA DataMart, Ohio CSV tables",
            "url": URL, "files": ["OH_PLOT.csv", "OH_COND.csv", "OH_TREE.csv"],
            "license": "a US federal government work, public domain in the US. the DataMart says the data "
                       "can be downloaded and used by anyone. no other licence is stated",
            "read": date.today().isoformat(),
            "inventory_years": list(INVYR), "counties": list(COUNTIES), "statecd": STATECD,
            "estimate": "pooled ratio: sum of TPA_UNADJ over sum of CONDPROP_UNADJ, no stratum weights",
        },
        "classes_cm": CLASS_CM,
        "probs": list(PROBS),
        **build(plot, cond, tree),
        "check_service_per_ha": {"source": "docs/03 Understory from Inventory, section 3, estimate service, "
                                           "2025 evaluation", **SERVICE_PER_HA},
    }
    OUT.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    for g, v in doc["groups"].items():
        print(g, v["plots"], "plots", {k: (c["per_ha"], c["height_m"][3]) for k, c in v["classes"].items()})


if __name__ == "__main__":
    main(sys.argv[1])
