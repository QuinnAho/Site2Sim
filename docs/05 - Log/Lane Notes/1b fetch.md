---
updated: 2026-11-27
lane: 1b
branch: fetch for step 1, then one branch per module
worktree: .wt/fetch
status: step 1 in progress
---
# Lane 1b: fetch

**The ask:** the owner picked Hocking Hills as the first site on 2026-11-27 and said to continue (D-016). The orchestrator reads that as the go for the data lanes, which waited on the site only.

**What it is for:** stage 1 of the [[Roadmap]], data in hand. A fetch module brings one source's window for a site into `raw/`, untouched, with its hash and its license. Nothing is reprojected or derived here. That is lane 1c.

## The first site

A public example site, so its coordinates may be in git.

| | |
|---|---|
| Site id | `hocking_hills` |
| Centre | 39.4300 N, 82.5400 W, in Hocking Hills State Park, Ohio |
| Size | radius 1000 m at 1 m pitch: 2017 vertices, a 2016 m square |
| Request file | `examples/hocking_hills.json` |

Read and not run ([[Landscape Flights and Sites]]): one 1 m elevation tile covers it (`USGS 1 Meter 17 x36y437 OH_Statewide_Phase2_2020_B20`, 362 MB), and 25 sampled heights gave 89 m of relief. Not checked: what is built there. A state park has car parks, buildings and a road, so expect mostly natural, not empty. The vectors module will show it.

## What exists

- The frame maths, pure and tested, in `pipeline/src/site2sim/frames/`: `SiteFrame`, `geo_to_site` and `site_to_geo` (`site_frame.py`), `layout_for_extent` (`landscape_layout.py`), `grid_transform` (`grid_transform.py`).
- The slot pattern to copy: `pipeline/src/site2sim/flightlog/__init__.py`, a dict of name to module, imported on demand.
- Locked dependencies: numpy, pyproj, rasterio, shapely, pillow.
- Recipes, read and not run: [[Geodata Rasters]], [[Geodata Vectors]], [[Land Cover Mapping]].
- `sites/` and `cache/` are ignored by git. The dev PC's data drive has room. Its system drive does not, so nothing goes in the user profile.

## The contract

Fixed in step 1. The other modules follow it.

- **A request file:** site id, centre, radius, pitch, seed, a fetch margin, and the module picked for each slot.
- **A fetch module** is one file with one `fetch` function, plus one registry line.
- **It writes** `sites/<site id>/raw/<slot>/`: the window in the source's own grid and values, and a `fetch.json` record.
- **The record holds:** the slot, the module and its version, the request's hash, each file with its sha256 and size, the source (name, address, release or date, license, the address of the license text, credit line, stated accuracy), the native projection, bounds and pixel size, and the vertical datum where there is one.
- **The window** covers the site square plus the margin, in full.
- **A rerun gives the same hashes,** or the record says why it cannot.
- **A module fails loudly and writes nothing** when the source has no cover there, when the window has a hole, or when its terms were not read.
- **Requests to outside services** carry a generic client name. No project name and no contact details.
- **The command:** `uv run python -m site2sim fetch <request.json> [--slot <name>]`. The verb is an interface ([[Architecture]], contract 4).
- **Where it writes:** `sites/` and `cache/` at the repo root, or the folders named by `S2S_SITES_DIR` and `S2S_CACHE_DIR`.

## Steps

1. **The contract and elevation** (`usgs_3dep`). One builder. It ends with the Hocking Hills terrain window on disk.
2. **Four modules in parallel,** one builder each, once step 1 is merged: imagery (`naip_usgs`), canopy (`meta_chm_v2`), biome (the LANDFIRE vegetation type and the forest type group map), and vectors (USGS hydrography for water, Overture for tracks and buildings).

## Acceptance checks for step 1

- `python tools/gate.py` passes on the committed branch. Its tests need no network.
- The offline tests cover: reading a request, the fetch window's bounds with a value worked by hand, reading the tile list from a saved reply of the national map service, a window read through the real code path from a small GeoTIFF the test makes, the record's fields, and each loud failure.
- Run for real: `fetch examples/hocking_hills.json --slot elevation` leaves one GeoTIFF window and its record. Reported: the projection, pixel size, window size, min, max, relief inside the site square, the count of empty cells (must be 0), the bytes downloaded and the seconds.
- Run twice: the second run gives the same hashes.
- A request with no 1 m cover (Mount Rainier's Paradise area had none in the research) fails with a clear reason, a non-zero exit code and no file left behind.

## Reuse check

rasterio reads a window of a remote GeoTIFF through GDAL, with range requests. The standard library does the service calls. No new dependency in step 1. In step 2, `overturemaps` (MIT) is on the take list of [[Third Party]].

## Not in this lane

Reprojecting to the site grid, derived layers, the manifest and the validator (1c). The page (1d). Lidar points. A second site. Anything Unreal.

## Stop clause

Stop and report if the 1 m tile cannot be read as a window and the fallback would be a download over 600 MB, if a source's terms page cannot be found, or if a hand-worked value and the code disagree and the reason is not found in 10 minutes.
