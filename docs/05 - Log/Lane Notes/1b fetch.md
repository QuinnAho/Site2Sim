---
updated: 2026-11-27
lane: 1b
branch: fetch-canopy, fetch-imagery, fetch-vectors (step 1 was on fetch)
worktree: .wt/fetch-canopy, .wt/fetch-imagery, .wt/fetch-vectors
status: step 1 merged on 2026-11-27, step 2 in progress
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
- **The record holds:** the slot, the module and its version, the site's hash (the geometry only: site id, centre, radius, pitch and fetch margin, no seed and no module map) and the record's own format number, the site id, each file with its sha256 and size (and a hash of its pixel values for rasters), the source (name, address, release or date, license, the address of the license text, credit line, stated accuracy), the native projection, bounds and pixel size, the vertical datum where there is one, and an `extra` block for what only that module knows.
- **The window** covers the site square plus the margin, in full.
- **A rerun gives the same hashes,** or the record says why it cannot.
- **A module fails loudly and writes nothing** when the source has no cover there, when the window has a hole, or when its terms were not read.
- **Requests to outside services** carry a generic client name. No project name and no contact details.
- **The command:** `uv run python -m site2sim fetch <request.json> [--slot <name>]`. The verb is an interface ([[Architecture]], contract 4).
- **Where it writes:** `sites/` and `cache/` at the repo root, or the folders named by `S2S_SITES_DIR` and `S2S_CACHE_DIR`.

## Steps

1. **The contract and elevation** (`usgs_3dep`). One builder. It ends with the Hocking Hills terrain window on disk.
2. **Six modules from three builders in parallel,** once step 1 is merged. One module is one source and one record, so two sources are two slots.

| Builder | Slot | Module | Source |
|---|---|---|---|
| canopy | `canopy` | `meta_chm_v2` | the open 1 m canopy height map, read as a window like the terrain |
| imagery | `imagery` | `naip_usgs` | 4-band aerial imagery from the USGS image service |
| imagery | `biome` | `landfire_evt` | the 30 m LANDFIRE vegetation type |
| imagery | `forest_type` | `usfs_bigmap` | the 30 m forest type group map |
| vectors | `hydrography` | `usgs_3dhp` | streams and water bodies from the USGS hydrography service |
| vectors | `vectors` | `overture` | tracks, roads and buildings from a pinned Overture release |

The canopy builder also widens the shared window reader to keep a source's own number type. The imagery builder adds one helper for the image services its three modules share. The vectors builder adds the one new dependency. Each builder writes its result in a note of its own: [[1b fetch canopy]], [[1b fetch imagery]], [[1b fetch vectors]].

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

## Result, step 1

Built on branch `fetch`, 2026-11-27. The contract above was corrected in one bullet: the record also carries the site id, a pixel-value hash per raster and an `extra` block (tiles, stats, where the datum was read). The pixel hash lets a record tell "same data" from "same bytes".

**Code:** `pipeline/src/site2sim/request.py` (read, check, derive the squares, hash), `fetch/__init__.py` (registry, record, hashes, all-or-nothing folder), `fetch/download.py` (standard library GET, 3 tries, backoff, timeout), `fetch/raster.py` (pixel window, grid rules, window read, GeoTIFF write), `fetch/usgs_3dep.py` (version 1), `fetch/tuning.py`, `cli.py` and `__main__.py`. Saved service replies in `fixtures/fetch/`.

**Commands** (from `pipeline/`, with `S2S_SITES_DIR` and `S2S_CACHE_DIR` pointing at the repo root's `sites/` and `cache/`):

```
uv run python -m site2sim fetch ../examples/hocking_hills.json --slot elevation   # run 1, then run 2
uv run python -m site2sim fetch <no_cover.json> --slot elevation                  # centre 46.786, -121.735
```

Run 2 went through a small wrapper that turns on GDAL debug logging and sums the byte ranges GDAL reports downloading.

| Measured | Value |
|---|---|
| Tile | `USGS 1 Meter 17 x36y437 OH_Statewide_Phase2_2020_B20`, published 2023-11-02, 362,512,380 bytes, COG, 512 blocks, LZW |
| Projection | EPSG:26917, NAD83 / UTM zone 17N |
| Vertical datum | NAVD88, metres |
| Pixel size | 1.0 x 1.0 m, the tile's own grid, no resampling |
| Window | 2559 x 2559 pixels, origin (366177.00003, 4366906.99997) |
| Fetch window, lon/lat | -82.5546133 .. -82.5253867, 39.4186682 .. 39.4413309 |
| Min, max in the window | 218.35 m, 330.29 m |
| Inside the 2016 m site square | 218.69 m to 325.98 m, relief 107.28 m |
| Empty cells | 0 |
| Bytes downloaded | 29,181,209 in 16 range requests (run 2), plus the 4.5 KB tile list. The blocks under the window are 24,260,303 compressed bytes |
| Seconds | 6.8 (run 1), 5.7 (run 2) |
| Output | `elevation.tif`, 13,116,343 bytes, float32, DEFLATE with the float predictor, tiled 512, nodata -999999 |
| Hashes | file `89dd35cf7f8f`, data `1117bb628dd6`, request `cff3ae1153ae` |

The window is 2559 pixels, not 2516, because UTM 17's grid is turned about 1 degree from north this far west of its central meridian. The rotated square needs a wider box.

The site square holds 4,062,749 cells, not 2016^2 = 4,064,256. The difference is the UTM scale factor here, about 0.99982, squared.

**Where the datum and terms were verified.** The GeoTIFF carries only a horizontal CRS, with no vertical part. NAVD88 is stated in the tile's own FGDC metadata (`.../OH_Statewide_Phase2_2020_B20/metadata/USGS_1M_17_x36y437_OH_Statewide_Phase2_2020_B20.xml`, abstract) and in the National Map item text. The module checks that item text for every tile and fails if it is missing. "All 3DEP products are public domain" is in the same abstract. The USGS copyrights and credits page says the same. The use constraints ask for credit to the originating agencies. Stated accuracy: the tile metadata only points to the original project metadata, which was not read.

| Acceptance check | Verdict |
|---|---|
| `python tools/gate.py` on the committed branch, no network in tests | PASS, 96 tests, 8 skipped (the flight clip tests, no data in this checkout) |
| Offline tests: request, bounds worked by hand, saved tile list, window read from a GeoTIFF the test makes, record fields, each loud failure | PASS, 37 tests in `pipeline/tests/fetch/`. Breaking the window rounding and the retry rule turned 4 red, so the tests can fail |
| Hocking Hills elevation fetch | PASS: one GeoTIFF and `fetch.json` |
| Run twice, same hashes | PASS: file and data hashes identical |
| No 1 m cover (Paradise, Mount Rainier, still none on 2026-11-27) | PASS: exit 1, `FAIL elevation: no 3dep 1 m tile covers this site`, no folder left |

**Not verified**

- The geoid model behind the NAVD88 heights. Neither page read names one.
- Stated vertical accuracy, which sits in the project reports.
- A real mosaic of two tiles. Only tested on small GeoTIFFs the tests make.
- Bytes on the wire for run 1. GDAL's network stats option printed nothing, so only run 2 was counted.
- The site frame is WGS84 and the tile is NAD83. The window used PROJ's default transform between them. The difference is about a metre here, well inside the 250 m margin, and it is a lane 1c question.
- `S2S_CACHE_DIR` is resolved but the elevation module caches nothing.
