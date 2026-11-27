"""the report's rung sections: per rung, what was compared against what, its numbers, and what it can
and cannot claim. pure: it reads the registry's results and words them, so a page can show the rung
without knowing the checks.
"""

from __future__ import annotations

from site2sim.checks.registry import Result

# the numbers a section keeps from each check's measure, so the block stays short
KEEP = ("cells", "min_cells", "bias_m", "residual_bias_m", "datum_gap_m", "rmse_m", "std_m", "east_m",
        "north_m", "shift_cells", "sharpness_psr", "peak_r", "zero_r", "why", "quarters_trusted",
        "quarter_spread_m")

RUNGS = [
    {
        "id": "V1",
        "name": "terrain",
        "checks": ["terrain.v1_bias", "terrain.v1_rmse", "terrain.v1_shift"],
        "compares": "the package's heights on open ground (canopy 2 m or less, slope 10 degrees or less, no "
                    "water), averaged to the reference's 30 m cells",
        "against": "a reference surface model the build never reads (the ref_elevation slot, listed under "
                   "references in site.json), less the gap between the two vertical datums",
        "can_claim": "no gross error a 30 m surface model can see: a wrong vertical datum by about 2 m or "
                     "more, feet read as metres, a shift of half a reference cell",
        "cannot_claim": "it catches gross errors only. it cannot measure the accuracy of 1 m lidar terrain, "
                        "since the reference is coarser and less accurate than the input, and where there is "
                        "too little open ground it has no result",
    },
    {
        "id": "V2",
        "name": "registration",
        "checks": ["registration.canopy_ndvi", "registration.water_terrain", "registration.roads_imagery",
                   "registration.streams_terrain"],
        "compares": "pairs of layers from different sources that see the same thing: canopy, flat terrain, "
                    "mapped roads and mapped streams",
        "against": "their partners: the imagery's vegetation index, the imagery's water, the imagery's bare "
                   "ribbons and the terrain's low lines, as a shift in metres on the site and its quarters",
        "can_claim": "a pair that passes lines up within 1.5 cells of the site grid, and its trusted "
                     "quarters agree, so no shift, turn or scale error of that size sits between those "
                     "two sources",
        "cannot_claim": "a weak pair says nothing, it is no result. no pair gates yet, the pairs only check "
                        "the layers against each other, and the top-down render against the aerial image is "
                        "not run",
    },
]


def numbers(r: Result) -> dict:
    m = r.measured
    if isinstance(m, dict) and isinstance(m.get("site"), dict):
        # a v2 pair: the whole site's match, plus how its quarters agree
        m = {**m["site"], **{k: m[k] for k in ("quarters_trusted", "quarter_spread_m") if k in m}}
    kept = {k: m[k] for k in KEEP if k in m} if isinstance(m, dict) else {}
    return {"id": r.check.id, "stage": r.check.stage, "result": r.result, **kept}


def rung_sections(results: list[Result]) -> list[dict]:
    """one block per rung whose checks ran here, in the ladder's order."""
    by_id = {r.check.id: r for r in results}
    out = []
    for rung in RUNGS:
        rows = [numbers(by_id[c]) for c in rung["checks"] if c in by_id]
        if rows:
            out.append({**{k: v for k, v in rung.items() if k != "checks"}, "checks": rows})
    return out
