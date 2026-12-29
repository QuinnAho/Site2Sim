"""the understory's stand table builder (lane us, step 1) on plots made by hand: which plots count, the stems
per hectare by the pooled ratio, the height quantiles and the species shares. and the shipped table holds
what the module reads."""

import numpy as np
import pytest

from site2sim.process import stand_table as st
from site2sim.process import tree_understory as tu


def cols(**kw):
    return {k: np.asarray(v, np.float64 if k in ("DIA", "HT", "TPA_UNADJ", "CONDPROP_UNADJ") else np.int64)
            for k, v in kw.items()}


def fixture():
    # plots 1 to 3 in Hocking (73) in 2023. plot 4 is plot 10's older visit (2018) and plot 5 is in a county
    # off the list, so both are left out
    plot = cols(CN=[1, 2, 3, 4, 5], INVYR=[2023, 2023, 2023, 2018, 2023], STATECD=[39] * 5,
                UNITCD=[1] * 5, COUNTYCD=[73, 73, 73, 73, 49], PLOT=[10, 11, 12, 10, 13])
    # plot 1 oak-hickory whole, plot 2 maple-beech-birch whole, plot 3 half oak-hickory, half not forest
    cond = cols(PLT_CN=[1, 2, 3, 3, 4, 5], CONDID=[1, 1, 1, 2, 1, 1], COND_STATUS_CD=[1, 1, 1, 2, 1, 1],
                FORTYPCD=[503, 805, 503, 0, 503, 503], CONDPROP_UNADJ=[1.0, 1.0, 0.5, 0.5, 1.0, 1.0])
    # plot 1: a thin red maple and a thin white oak (20 and 30 ft), a dead thin one, a thick beech (40 ft) and
    # a 6 inch tree past the classes. plot 3: a thin dogwood (25 ft). plots 4 and 5 each a thin tree
    m = 74.965
    tree = cols(PLT_CN=[1, 1, 1, 1, 1, 3, 4, 5], CONDID=[1] * 8, STATUSCD=[1, 1, 2, 1, 1, 1, 1, 1],
                SPCD=[316, 802, 316, 531, 316, 491, 316, 316], DIA=[2.0, 2.0, 2.0, 4.0, 6.0, 1.5, 2.0, 2.0],
                HT=[20, 30, 20, 40, 50, 25, 20, 20], TPA_UNADJ=[m, m, m, m, 6.018, m, m, m])
    return plot, cond, tree


def test_the_plots_counted_are_the_latest_visits_in_the_counties():
    plot, cond, tree = fixture()
    got = st.build(plot, cond, tree)
    print(got["plots"], {g: v["plots"] for g, v in got["groups"].items()})
    assert got["plots"] == 3
    assert got["groups"]["500"]["plots"] == 2 and got["groups"]["800"]["plots"] == 1


def test_stems_per_hectare_heights_and_species_by_hand():
    # oak-hickory has 1.5 acres of condition. thin: 3 live stems x 74.965 / 1.5 = 149.93 per acre, over
    # 0.404686 = 370.5 per ha, a third each maple, oak, other, median of 20, 25, 30 ft = 25 ft = 7.62 m.
    # thick: one beech, 74.965 / 1.5 / 0.404686 = 123.5 per ha. maple-beech-birch has no stems: 0
    plot, cond, tree = fixture()
    g = st.build(plot, cond, tree)["groups"]
    thin, thick = g["500"]["classes"]["thin"], g["500"]["classes"]["thick"]
    print(thin, thick)
    assert thin["trees"] == 3 and thin["per_ha"] == pytest.approx(370.5, abs=0.05)
    assert thin["species"] == {"oak": 0.3333, "maple": 0.3333, "other": 0.3333}
    assert thin["height_m"][3] == pytest.approx(25 * 0.3048, abs=1e-3)
    assert thick["per_ha"] == pytest.approx(123.5, abs=0.05) and thick["species"] == {"beech": 1.0}
    assert g["800"]["classes"]["thin"]["per_ha"] == 0.0


def test_the_shipped_table_holds_what_the_module_reads():
    s = tu.stand_table()
    print(s["source"]["title"], s["source"]["read"], s["plots"])
    assert s["source"]["license"] and s["source"]["read"] and s["source"]["url"].startswith("https://")
    assert {"500", "800", "other"} <= set(s["groups"]) and len(s["probs"]) == 7
    for v in s["groups"].values():
        for c in ("thin", "thick"):
            q = v["classes"][c]["height_m"]
            assert len(q) == 7 and q == sorted(q) and abs(sum(v["classes"][c]["species"].values()) - 1) < 0.01
