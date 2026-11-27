---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Terrain input tools: what to use for a landscape-first pipeline

> [!note] Orchestrator review, 2026-11-27
> - Not checked by the orchestrator. Two licenses to keep out of the default path: RichDEM and pysheds are GPL-3.0.
> - Its two experiments (wetness against mapped streams, and lidar without PDAL) are queued in [[Roadmap]].


Date of research: 2026-11-27. Tags: [opened] = I read the page or ran the request. [mentioned] = seen only in a search result or described second-hand.

## Recommended stack (8 lines)

1. Elevation: 3DEP 1 m bare earth (US), GLO-30 elsewhere. Already settled.
2. Terrain derivatives: plain numpy/scipy for slope, aspect, curvature (xdem is the ready-made option, Apache-2.0, pure-Python wheel).
3. Hydrology: WhiteboxTools (MIT) through the `whitebox` package for breach depressions, flow accumulation, wetness index. Fallback: pysheds (pure wheel, GPL-3.0) if a Python-only path is wanted.
4. Skip RichDEM: GPL-3.0 and PyPI has only an sdist for 0.3.4 (no Windows wheel).
5. Lidar (optional, US): laspy + lazrs (cp313 win_amd64 wheel exists) reading EPT nodes or LAZ tiles; grid ground class 2 into a DTM, first returns into a DSM, DSM minus DTM into a canopy height model.
6. Water (US): 3DHP flowlines and waterbodies from the public USGS REST service, no account, US public domain.
7. Trails (US): OSM/Overture for paths and tracks; Forest Service data only for motor-vehicle roads and trails (MVUM). Treat all of them as hints, not truth.
8. Coarse-data detail: do NOT add synthetic detail to real-flight replays. For variety-only sites, Gaea 2 Professional (CLI) or a numpy noise/erosion step. Learned DEM super-resolution has no mature public weights.

## Step 1. Terrain analysis libraries (Python 3.13, Windows)

| Tool | Computes | Win py3.13 wheel | License | Speed note |
|---|---|---|---|---|
| `whitebox` 2.3.6 | Wrapper that drives the WhiteboxTools exe: WetnessIndex, RelativeTopographicPosition, Plan/Profile/Tangential curvature, Slope (Horn), DEV/DiffFromMean, multiscale TPI image, multiscale roughness [opened, tool list on WBT book]. Breach, flow accumulation, geomorphons: expected in WBT but NOT seen on the pages I opened | Pure `py2.py3-none-any` wheel [opened, PyPI JSON]. It needs the separate WBT exe, which the package fetches on first use (not tested here, so it counts as a download at runtime) | MIT [opened] | No numbers on the repo page. The repo is marked "legacy", development moved to Whitebox Workflows / "next gen" [opened] |
| `whitebox-workflows` 2.0.6 | Python bindings to the newer Rust runtime, 700+ tools claimed, hydrology (`fill_depressions`, `d8_flow_accum`), lidar I/O incl. LAS, LAZ, COPC [opened] | `cp39-abi3-win_amd64` wheel [opened, PyPI JSON]. Works on 3.13 | MIT OR Apache-2.0 code, open-core: a paid Pro tier exists, "majority" of tools open, which ones are Pro is not listed on the pages I read [opened] | "Performance headroom", no benchmarks [opened] |
| RichDEM 0.3.4 | D8/D-inf flow, depression flood/breach, flow accumulation, slope, curvature [opened, README] | None. PyPI shows only `richdem-0.3.4.tar.gz` (needs a C++ build) [opened, PyPI JSON]. README says conda-forge has it [opened] | GPL-3.0 [opened] | "Parallel, fast", no benchmarks. Last release looks old (0.3.4) |
| pysheds 0.5 | D8, D-inf, MFD flow direction, accumulation, catchments, HAND, stream order, depression/pit/flat fill [opened, README] | Pure `py3-none-any` wheel [opened] | GPL-3.0 [opened] | README benchmark (2015 laptop): D8 flowdir 36M cells 1.1 s, accumulation 3.4 s, fill_depressions 27 s [opened]. A 4000 x 4000 grid is 16M cells, so seconds to under a minute (estimate) |
| xdem 0.2.3 | slope, aspect, hillshade, 6 curvatures, TPI, TRI, roughness, rugosity, fractal roughness, texture shading. No hydrology [opened, docs] | Pure wheel, `requires_python <3.15` [opened] | Apache-2.0 [opened, PyPI JSON] | SciPy engine default, optional Numba (5 to 10 s compile), chunked mode for big DEMs [opened] |
| numpy/scipy/scikit-image | Slope, aspect, curvature, TPI (difference from uniform_filter mean), roughness: a few lines each | scikit-image 0.26 has cp313 win_amd64 [opened] | BSD | Fast: a 2017 x 2017 grid is only 4M cells. No hydrology |
| rvt-py (visualisation) | Sky-view, openness, local relief | `requires_python <3.12` so NOT usable on 3.13 [opened] | n/a | skip |

Geomorphons: no Python-wheel library confirmed. WBT/WbW may have it; check the tool docs before relying on it. A slope + TPI + curvature rule set gives most of what masks need.

Wetness index note: TWI needs flow accumulation on a depression-handled DEM. At 1 m, bare-earth lidar DEMs have road embankments and culverts that block flow. WBT lists `EmbankmentMapping` [opened] and a breach tool (name from memory: BreachDepressionsLeastCost, not opened). Smooth the DEM first (feature-preserving smoothing is in the WBT list [opened]) or compute hydrology at 3 to 5 m and resample.

## Step 2. Lidar without PDAL

Answer: yes for reading, with work for the gridding. [opened unless marked]
- `lazrs` 0.9.0 has a `cp313-cp313-win_amd64` wheel (PyPI JSON). `laspy` 2.7.0 is pure BSD-2. `laspy[lazrs]` reads LAZ and LAZ 1.4 with no PDAL. PDAL itself: PyPI 3.5.5 has no Windows wheel (PyPI JSON).
- Where the data is, no account:
  - Public EPT bucket `usgs-lidar-public` (us-west-2), anonymous S3 over HTTPS works. I listed it and read a project's `ept.json`: 33.7 billion points for one project, `dataType: laszip`, dimensions include Classification, ReturnNumber, GpsTime. The root node `ept-data/0-0-0-0.laz` is 837 KB. `ept-hierarchy/0-0-0-0.json` maps node keys to point counts. Each node is a plain LAZ file, so laspy can read it. You walk the octree yourself (key D-X-Y-Z, bounds from `ept.json`) and stop at the depth that gives the density you want. About 150 lines of Python. [opened/run]
  - Raw LAZ is in `usgs-lidar`, Requester Pays, so not free of an AWS account. Avoid. [opened]
  - TNM Access API (`tnmaccess.nationalmap.gov/api/v1/products`) with `datasets=Lidar Point Cloud (LPC)` and a bbox returns tile download links with no key. I ran one query and got 17 items for a small box. [run] Tiles are typically hundreds of MB each (not measured).
  - COPC: the USGS bucket page does not mention COPC [opened]. Microsoft Planetary Computer hosts `3dep-lidar-copc` (COPC, 2 m nominal GSD, 2012-2022, license listed as "proprietary") [opened]. Reading needs a SAS token from the public token endpoint (I got one without any key) [run]. Can be read range-wise by `copclib` (PyPI wheels exist only up to cp312 on Windows from what I saw, so not 3.13) [opened, partial] or by laspy's COPC reader with the lazrs backend [not tested]. Coverage up to 2022 only.
- Classes: 2 ground, 9 water, 17 bridge deck, 18 high noise, 20 ignored ground (2025 spec) [opened, via search results of a mailing list and a state report; the USGS spec itself was not read]. Quality varies by project; some QL2 projects have class 2 sparse under dense canopy.
- Recipe, 4 km2 (2 km x 2 km, 1 m cells = 2000 x 2000 = 4M cells):
  1. Find the project and its EPT (or TNM tiles) for the box. 2. Read points inside the box, class != 7, 18 (drop noise). 3. DTM: class 2 points, per-cell minimum or mean with `np.add.at`/`np.bincount`; fill holes with scipy `griddata` linear or nearest, or WBT/WbW TIN gridding. 4. DSM: per-cell max Z over all non-noise points (or first returns). 5. CHM = DSM - DTM, clip below 0. 6. Mask water (class 9) cells flat.
  - Cost estimate (not measured): QL2 needs at least 2 pts/m2, QL1 at least 8 (from memory of the spec; not re-checked), so 8M to 32M+ points for the box, up to ~100M in dense projects. Binning is under 10 s of numpy once loaded; LAZ decompression with lazrs is the cost, order of 1 to a few minutes. Memory: 32M points x (x,y,z float64 + class) is about 1 GB. Chunked reads keep it under that.
- Download size: the EPT cut at low depth is much smaller than full tiles, but you lose density. For 1 m ground, read deep enough to get about 1 pt/m2 of class 2.
- What PDAL would add: ready EPT/COPC readers with bbox queries, `filters.smrf`/`csf` to re-classify ground when the vendor class is poor, `writers.gdal` gridding with IDW, one JSON pipeline, and tested speed. Substitute: whitebox-workflows has LAZ/COPC I/O and lidar tools [opened, but tool list not read]; `conda-forge` pdal is the Windows route if it is ever needed (not tested).

## Step 3. Detail for coarse terrain (30 m)

### 3a. Commercial erosion tools

| Tool | Unattended? | Price | Terms on automation |
|---|---|---|---|
| Gaea 2 | Yes: `Gaea.Build.exe file.tor --silent var:value`, `--nodemap` lists exposed variables [opened, QuadSpinner automation doc]. Needs Professional or Enterprise [opened] | Community free (1024 x 1024 only, no commercial use). Indie $99, Pro $199, Enterprise $299 (list prices; a sale banner showed 30% off) [opened, order page]. Pro limit 16384 px/build | Commercial use allowed per edition by company revenue (Indie under $100K, Pro under $1M, Enterprise over $1M) [opened]. Pro feature list says "Limited Automation" while the table says Yes: ask the vendor what "limited" means before buying. Server/cloud use: not stated on pages I could open (FAQ page 404) |
| World Creator 4 | A batch feature is new in v4 (early access), plus an MCP server [mentioned, news snippet; the article returned 403] | Reported $899 perpetual or $539/seat/yr for studios; individual tier threshold conflicts ($100K official vs $200K article) [mentioned] | Not verified. Official license FAQ would not load |
| World Machine | Yes: scripting and command-line builds, in both editions [opened] | Per-seat $299 one-time, site license $1,999 [opened] | Commercial export allowed; resolution not capped, tiled builds [opened]. Oldest, most mature CLI of the group |
| Houdini heightfields | Headless via hbatch/hython (not looked up this session) | Apprentice is free but non-commercial and must be kept apart from commercial pipelines [mentioned] | Not suitable. Commercial licenses (Indie, FX) not checked |

### 3b. Open source and learned

- Open-source erosion: WBT/WbW has no erosion simulator that I opened. Write a numpy/numba thermal + hydraulic erosion pass, or use a small open erosion script. None evaluated here.
- Learned DEM super-resolution: papers exist (D-SRGAN, DEM-SDE, Diff-DEM for void filling, Real-GDSR) [mentioned]. Hugging Face has two small thesis-style models upsampling 30 m SRTM/NASADEM to 10 m with Sentinel-2 as a guide (Ichigo369/dem-sr-models, zcash/DEM-SuperRes-Model) [mentioned, pages not opened, licenses unknown]. Nothing with a clear license, 1 m target and 2025-2026 provenance found. Verdict: not production grade.
- Verdict on replaying a real flight: synthetic detail is NOT acceptable. It invents ridges and gullies that are not there, so terrain-following, altitude cues and landmarks will not match the real flight. Use it only for variety scenes or the backdrop beyond the real flight corridor. Where 30 m data is all there is, say so in the build metadata. (Judgment, no source.)

## Step 4. Water for US sites

- The NHD was retired on 2023-10-01; the 3D Hydrography Program (3DHP) is the successor [opened, USGS page].
- Service: `https://hydro.nationalmap.gov/arcgis/rest/services/3DHP_all/MapServer`. 9 layers: Flowline (id 50), Waterbody (60), Catchment (80), HydroLocation points, plus DEM-limitation and workunit areas. Query formats JSON, GeoJSON, PBF. Max 2,500 records per request. Where elevation-derived hydrography is missing it falls back to NHD [opened].
- I ran: `.../MapServer/50/query?geometry=<minx,miny,maxx,maxy>&geometryType=esriGeometryEnvelope&inSR=4326&outFields=*&f=geojson&resultRecordCount=3` with a 0.05 deg box and got HTTP 200 and GeoJSON LineStrings (5.7 KB for 3 features), no account or key [run].
- Waterbodies: layer 60, same query form. Page through with `resultOffset` if over 2,500.
- License: USGS-authored data is generally US public domain; asks for credit "U.S. Geological Survey" [opened]. The 3DHP service page itself does not state terms.
- Use: burn streams as a wetness/wet-soil mask and mark lake polygons for water level. Do not burn streams into the DEM unless you also carve the terrain. Lidar-derived flowlines are more accurate than TWI at 1 m.

## Step 5. Trails and dirt roads, natural areas

| Source | What it has | Access | Verdict |
|---|---|---|---|
| USFS Motor Vehicle Use Map (EDW_MVUM_01) | Roads and trails designated for motor vehicles, layers "MVUM Roads" and "MVUM Trails", with SurfaceType and maintenance level fields [opened, service JSON; max 2000 records, query supported]. My test box returned zero features, so field coverage is unverified | `apps.fs.usda.gov/arcx/rest/services/EDW/EDW_MVUM_01/MapServer`, no key | Good for forest dirt roads and surface type. Not hiking trails. Public domain US government work (not stated on the page) |
| USFS National Forest System Trails (hiking, all uses) | Exists as a feature layer on the USFS data hub [mentioned]. I tried 3 guessed service names and all 404 | Find the exact service from the data hub | Not verified. Needed for hiking trails in national forests |
| USGS National Transportation Dataset trails (TransTrailSegment) | Data dictionary exists [mentioned] | Not checked | Not verified; TNM transportation status unknown |
| Overture transportation segments | Classes include footway, path, track, cycleway, bridleway, steps; `road_surface` field; OSM-derived records carry ODbL-1.0 per source [opened, schema page for fields and ODbL example; class list from search result]. Releases continue through 2026 (Aug notes exist) [mentioned] | `overturemaps` CLI/PyPI 2.1.1 MIT [opened]. A guessed S3 path for 2026-11-19 gave 404, so look up the current release first | Same core data as OSM with a bbox download and schema. License is ODbL for OSM-derived rows: share-alike on the database, attribution required |
| OpenStreetMap | `highway=path/track`, `surface`, `tracktype`, `sac_scale` | Overpass API | Best coverage of hiking paths. ODbL |

Recommendation: OSM or Overture for the trail centerlines, MVUM for forest dirt roads and surface, and always check against the lidar DEM (trails show as small benches). Treat as a mask hint with a confidence flag.

## Step 6. Experiments (each with the deciding number)

1. TWI vs lidar-aware wetness on one 4 km2 US site. Compute TWI at 1 m (WBT, breach then D-inf accumulation) and at a 3 m smoothed DEM. Overlay 3DHP flowlines and waterbodies. Decide: the version where more than 70% of 3DHP stream length falls inside the top 10% of wetness cells, and where roads do not make false ponds, becomes the default. Also record run time (target under 2 minutes).
2. Lidar to DTM/DSM/CHM without PDAL. Read EPT nodes with laspy+lazrs for a 2 km box, grid DTM and CHM in numpy, compare the DTM with the 3DEP 1 m bare-earth COG on the same box. Decide: if median absolute difference is under 0.2 m and total time under 5 minutes, ship the numpy path (and the CHM adds tree masks, which the COG cannot). If it fails, add PDAL via conda-forge or skip the CHM.

Optional later: Gaea 2 Professional unattended build on a GLO-30 tile, only after the owner decides synthetic detail is wanted for variety scenes.

## Links

- PyPI JSON used: https://pypi.org/pypi/{whitebox,richdem,pysheds,xdem,laspy,lazrs,whitebox-workflows,rvt-py,scikit-image,pdal,copclib,overturemaps}/json
- WhiteboxTools repo (legacy notice): https://github.com/jblindsay/whitebox-tools
- WBT geomorphometry tool list: https://jblindsay.github.io/wbt_book/available_tools/geomorphometric_analysis.html
- Whitebox Workflows next gen: https://github.com/jblindsay/whitebox_next_gen , https://pypi.org/project/whitebox-workflows/
- RichDEM: https://github.com/r-barnes/richdem
- pysheds: https://github.com/mdbartos/pysheds
- xdem terrain: https://xdem.readthedocs.io/en/stable/terrain.html
- 3DEP lidar on AWS: https://registry.opendata.aws/usgs-lidar/
- 3DEP COPC on Planetary Computer: https://planetarycomputer.microsoft.com/api/stac/v1/collections/3dep-lidar-copc
- TNM Access API: https://tnmaccess.nationalmap.gov/api/v1/products
- Gaea automation doc: https://docs.quadspinner.com/Guide/Advanced-Topics/Automation.html
- Gaea editions: https://www.quadspinner.com/Order
- World Machine Pro: https://www.world-machine.com/purchase.php?page=pro
- World Creator 4 news: https://cgchannel.com/2026/11/bitethebytes-unveils-world-creator-4 (403 when fetched)
- Houdini Apprentice FAQ: https://www.sidefx.com/faq/question/435/
- NHD retirement: https://www.usgs.gov/national-hydrography/national-hydrography-dataset
- 3DHP service: https://hydro.nationalmap.gov/arcgis/rest/services/3DHP_all/MapServer
- USGS data credit/public domain: https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits
- USFS MVUM service: https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_MVUM_01/MapServer
- Overture segment schema: https://docs.overturemaps.org/schema/reference/transportation/segment/
- DEM super-resolution papers/models: https://arxiv.org/abs/2004.04788 , https://arxiv.org/html/2407.01908v1 , https://github.com/kylelo/Diff-DEM , https://huggingface.co/Ichigo369/dem-sr-models , https://huggingface.co/zcash/DEM-SuperRes-Model

## Verified by opening

- PyPI wheel names, versions and licenses for the 12 packages above (JSON fetched).
- Repo pages: WhiteboxTools, whitebox_next_gen, whitebox-workflows PyPI, RichDEM, pysheds.
- WBT book geomorphometry list (first and later parts), xdem terrain docs.
- AWS registry page for 3DEP lidar; Planetary Computer COPC collection page.
- EPT bucket listing, one `ept.json`, one hierarchy file, one node HEAD (837 KB); one TNM Access query; one SAS token request.
- 3DHP service page and one live query; NHD retirement page; USGS credit page.
- Gaea automation doc and order page; World Machine Pro page.
- USFS MVUM service JSON and one empty query; Overture segment reference page; overturemaps PyPI.

## Not verified

- Geomorphons and breach-depressions tools in WBT/WbW (not seen on pages opened). Which WbW tools are Pro.
- Real speed of any library on 2000 to 8000 px grids (only pysheds' 2015 README numbers). Speed of lazrs and the 4 km2 cost are estimates.
- Whether the `whitebox` package downloads the exe on Windows and works offline.
- laspy reading COPC with lazrs; copclib on cp313.
- World Creator terms, Gaea server/cloud terms and what "Limited Automation" means, Houdini headless licensing.
- Any erosion tool quality, and any learned DEM model's license or quality.
- USFS NFS Trails service URL and fields; USGS transportation trails status; Overture current release path and class counts in a natural area; ODbL obligations in detail.
- USGS lidar base spec point density and class tables read from the spec itself.
- 3DHP and lidar DEM agreement on any real site.
