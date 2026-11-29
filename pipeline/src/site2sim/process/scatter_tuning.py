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

SOURCE = "Fab, Quixel Megascans"
LICENSE = "Fab Professional license, free listing"
# the date the listings were read and installed
DATE = "2026-11-27"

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

DEFAULT_WEIGHT = (0.5, 1.0)
EDGE_WEIGHT = (0.2, 0.8)


def _fab(listing: str) -> str:
    return f"https://www.fab.com/listings/{listing}"


def _row(scan_id, title, listing, published, layers, branch, param, density, scale, slope, cull,
         weight=DEFAULT_WEIGHT, sink_cm=0.0):
    return {"scan_id": scan_id, "title": title, "listing": _fab(listing), "published": published,
            "layers": list(layers), "branch": branch, "density_param": param, "density_per_m2": density,
            "scale": list(scale), "slope_max_deg": slope, "cull_m": list(cull), "weight": list(weight),
            "sink_cm": sink_cm}


# class name -> row, in the order the graph's branches add them
CLASSES: dict[str, dict] = {
    # forest floor, branch clusters_on_trees. these five sum to 0.5 stored instances per m2
    "lady_fern": _row("wdvlditia", "Lady Fern", "3eead001-af7f-4b65-afcc-89c368f089bc", "2026-11-06",
                      ["forest_floor"], "clusters_on_trees", "ClutterDensity", 0.10,
                      (0.5, 0.9), 35.0, (100.0, 200.0)),
    "bracken_fern": _row("seEoW", "Bracken Fern", "b4bf4ef7-f341-48ee-b851-c3297909485d", "2026-11-06",
                         ["forest_floor"], "clusters_on_trees", "ClutterDensity", 0.10,
                         (0.6, 1.0), 35.0, (100.0, 200.0)),
    "oak_branch": _row("wd0pcgibw", "Oak Tree Branch", "953581bd-9d41-4769-9f73-ecc010ca135e",
                       "2026-11-06", ["forest_floor"], "clusters_on_trees", "DebrisDensity", 0.05,
                       (0.5, 1.0), 40.0, (100.0, 200.0)),
    "leaf_pile": _row("rbtpO", "Dead Leaves", "1b8a6ba2-0883-468c-8bdf-b46b93babe59", "2026-11-05",
                      ["forest_floor"], "clusters_on_trees", "DebrisDensity", 0.15,
                      (0.5, 1.0), 35.0, (64.0, 128.0)),
    "mossy_stones": _row("tliiadmva", "Mossy Stones Pack", "f6c02c9f-fed3-4e77-b71c-9124a8981e93",
                         "2026-11-07", ["forest_floor"], "clusters_on_trees", "DebrisDensity", 0.10,
                         (0.7, 1.3), 45.0, (200.0, 400.0), sink_cm=3.0),
    # rocks, a surface sampler on rock and bare soil
    "sandstone_boulder": _row("vd3ffgp", "Sandstone Boulder", "87b23d7e-5250-441f-aea7-d94dda164d19",
                              "2026-11-06", ["rock", "bare_soil"], "rocks", "RockDensity", 0.0005,
                              (0.8, 1.4), 60.0, (200.0, 400.0), sink_cm=20.0),
    "small_sandstone": _row("vmiibgl", "Small Sandstone", "5928d71d-32d6-4b4d-bd97-daffbcbd404a",
                            "2026-11-06", ["rock", "bare_soil"], "rocks", "RockDensity", 0.003,
                            (0.7, 1.5), 55.0, (200.0, 400.0), sink_cm=5.0),
    "pebbles": _row("vdkjab2iw", "Small Stones Pack", "40e4d6ab-ea19-4f41-a981-cd1e7d8c67ec",
                    "2026-11-06", ["rock", "bare_soil"], "rocks", "RockDensity", 0.05,
                    (0.8, 1.5), 45.0, (64.0, 128.0)),
    # edges, a surface sampler on gravel and asphalt, kept where the weight is mid way
    "concrete_chips": _row("rhlxZ", "Concrete Rubble", "b056e89c-d9dc-4ff6-bf04-45049a8bef52",
                           "2026-11-06", ["gravel", "asphalt"], "edges", "RubbleDensity", 0.2,
                           (0.7, 1.4), 15.0, (64.0, 128.0), weight=EDGE_WEIGHT),
    "asphalt_chunk": _row("tlemci1hw", "Asphalt Rubble", "42ef1f39-7c7b-4edc-bbfb-cb27895e912c",
                          "2026-11-06", ["gravel", "asphalt"], "edges", "RubbleDensity", 0.1,
                          (0.7, 1.4), 15.0, (64.0, 128.0), weight=EDGE_WEIGHT),
    # water edge, a surface sampler on the water bed, kept near its edge
    "reed_grass": _row("slBjG", "Reed Grass", "7be376a0-f032-4e45-8c6b-9d3ee80b5fb6", "2026-11-06",
                       ["water_bed"], "water_edge", "WaterEdgeDensity", 0.3,
                       (0.7, 1.2), 10.0, (100.0, 200.0), weight=EDGE_WEIGHT),
    # grass, its own step through the engine's grass types. not stored instances
    "grass_clumps": _row("rbdoo", "Grass Clumps", "d22b2fc3-9389-4d39-894c-5369a7e49ddf", "2026-11-07",
                         ["grass"], GRASS_BRANCH, "GrassDensity", 3.0,
                         (0.8, 1.2), 30.0, (50.0, 100.0)),
    "tall_grass": _row("rbEkI", "Tall Grass", "d0e4e978-f881-4cc0-865e-faeb15ec70b9", "2026-11-07",
                       ["grass"], GRASS_BRANCH, "GrassDensity", 1.0,
                       (0.8, 1.2), 30.0, (50.0, 100.0)),
}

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
