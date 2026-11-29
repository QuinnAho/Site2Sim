"""the ground scatter table: one row per class, the eight graph parameters and the 256 m patch.

picked from frames in lane x2d, built in lane 2d (D-035). a row names an installed Megascans scan, the paint
layers it may sit on, the branch that places it and its numbers. a change here is a data change, never a
code change. a class is added, dropped or retuned by editing its row.

row fields:
  scan_id         the id the asset's folder under Content/Fab/Megascans ends in
  listing         the Fab page, for the error that says what to install
  published       the date Fab shows for the listing
  layers          the paint layers it may sit on, by name
  branch          which graph branch places it: clusters_on_trees, rocks, edges, water_edge, or grass
  density_param   which of the eight parameters scales its density
  density_per_m2  stored instances per square metre of its layers' weight, at the parameter's default
  scale           the random scale range, a multiple of the scanned size
  slope_max_deg   no instance on ground steeper than this
  cull_m          the cull distance range in metres, before CullScale. from the Electric Dreams sample
  weight          the paint weight range, 0 to 1, an instance may sit in on any of its layers
  sink_cm         how far it is sunk on purpose, which widens the ground tolerance of the judge

the 0.5 stored instances per m2 on the forest floor is the five forest floor rows added together.
grass rows are not stored instances: the engine's grass system draws them in their own step.

left out on purpose: the 9 m sandstone slab (placed by hand), the stump, the mushrooms, the clover and the
giant reed (see the lane note x2d).
"""

from __future__ import annotations

from site2sim.process.land_use_rules import default_rules

# the three below and CLASSES are the land-use rule file's, filled by apply() at the foot of this module
SOURCE = ""
LICENSE = ""
DATE = ""

BRANCHES = ("clusters_on_trees", "rocks", "edges", "water_edge")
GRASS_BRANCH = "grass"
ALL_BRANCHES = (*BRANCHES, GRASS_BRANCH)

# the eight graph parameters and what they start at. Seed is the graph's random seed, the others are
# multipliers on the density of the classes that name them in density_param
PARAMETERS: dict[str, float] = {
    "Seed": 1,
    "ClutterDensity": 1.0,
    "DebrisDensity": 1.0,
    "RockDensity": 1.0,
    "RubbleDensity": 1.0,
    "WaterEdgeDensity": 1.0,
    "GrassDensity": 1.0,
    "CullScale": 1.0,
}
DENSITY_PARAMS = tuple(k for k in PARAMETERS if k.endswith("Density"))

# class name -> row, in the order the graph's branches add them
CLASSES: dict[str, dict] = {}

# the 256 m patch: the nearest square to the target that holds enough layers and trees. the search is
# process/scatter_patch.py, its answer is PATCHES below
PATCH_SIZE_M = 256.0
PATCH_STEP_M = 8.0
PATCH_MIN_LAYERS = 5
PATCH_MIN_SHARE = 0.01
PATCH_MIN_TREES = 300
PATCH_MAX_RADIUS_M = 1500.0

# site id -> the patch's bounds in engine cm (X east, Y south, the frame unreal/trees.csv uses). a site
# not listed has no scatter block. a block with bounds None would cover the whole site
PATCHES: dict[str, dict | None] = {
    # the example site's pick, 4.1 m from the car parks pose: forest floor 41.9%, grass 27.5%, bare soil 6.4%,
    # rock 2.9%, gravel 2.3%, asphalt 19.0%, water bed 0.0%, and 381 trees
    # the 126 m golden fixture takes the whole site, no bounds
    "hocking_hills_gorge": None,
    "hocking_hills": {"x_min_cm": -15200.0, "x_max_cm": 10400.0, "y_min_cm": -79200.0, "y_max_cm": -53600.0},
}


def classes_block() -> list[dict]:
    """the build.json scatter classes: each row with its name, source, license and date."""
    return [{"class": name, **row, "source": SOURCE, "license": LICENSE, "date": DATE}
            for name, row in CLASSES.items()]


def scatter_for(site_id: str) -> dict | None:
    """the build.json scatter block for a site, or None when the site has no scatter."""
    if site_id not in PATCHES:
        return None
    return {"classes": classes_block(), "branches": list(BRANCHES), "parameters": dict(PARAMETERS),
            "patch": PATCHES[site_id]}


def apply(rules: dict) -> None:
    """fill the class rows from a checked rules dict, in place."""
    global SOURCE, LICENSE, DATE
    c = rules["scatter"]
    SOURCE, LICENSE, DATE = c["source"], c["license"], c["date"]
    CLASSES.clear()
    CLASSES.update({k: {**v, **{f: list(v[f]) for f in ("layers", "scale", "cull_m", "weight")}}
                    for k, v in c["classes"].items()})


apply(default_rules())
