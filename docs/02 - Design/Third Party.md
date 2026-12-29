---
updated: 2026-11-27
status: verdicts from the research notes. nothing here was installed or bought on the night loop
---
# Third party: what to lean on, and what to leave

One table per verdict. Each row comes from a research note, and what a note did not verify is still unverified here. Nothing in the "try" or "later" tables is installed: an install or a purchase is the owner's call.

The rule behind the "leave out" table: nothing research-only, non-commercial or copyleft enters the default path, so the repo's own license stays an open choice.

## In use

| Tool | For | License |
|---|---|---|
| `uv`, pytest, ruff | The environment, tests, lint | permissive |
| rasterio on GDAL, pyproj on PROJ, numpy, shapely, pillow | Rasters, projections, geometry, images | permissive |
| `overturemaps`, which brings pyarrow, orjson, tqdm and pyfiglet | Vector download by box from a pinned Overture release, and reading GeoParquet | MIT, Apache-2.0, MIT or Apache-2.0, MIT or MPL-2.0, MIT. About 98 MB of wheels. The data rows are mostly ODbL |
| `jsonschema` | Checking the manifest and the reports against their schemas | MIT |
| scipy | Smoothing, local maxima and distances for the ground masks and the tree table | BSD |
| imageio-ffmpeg | Frames from flight video | A permissive wrapper. The license of the ffmpeg program it bundles was not checked. It runs as a separate program, for previews only |
| Epic's agent tools, agent mode and the MCP server | The Unreal kit: headless runs with exit codes, the result file, the MCP client | part of the engine. MCP and the toolsets are experimental |
| GitHub Actions, pinned to commits | The gate on every push | hosted service |

## Take when its lane starts

| Tool | For | License | Watch |
|---|---|---|---|
| scikit-image | Crowns by watershed, if the tree table needs real crown shapes | BSD | none |
| WhiteboxTools through `whitebox` | Breaching, flow accumulation, wetness | MIT | The repo is marked legacy and the program is fetched on first use, so pin it and keep it inside the repo folder. The breach tool's name was not confirmed |
| laspy with the lazrs backend | Reading lidar points with no PDAL | laspy is BSD-2. lazrs was not checked | About 150 lines of our own to walk the public point-cloud tiles |
| pyulog | PX4 flight logs | permissive | none |
| xdem | Ready-made terrain derivatives | Apache-2.0 | Optional. numpy covers most of it |
| Megascans through the Fab toolset | Ground surfaces, rocks, plants | the owner's library (D-008) | Stays outside git. The terms on machine learning are unread |

## Try as an experiment

| Tool | For | License or price | The question |
|---|---|---|---|
| PVE and the Dynamic Wind plugin | Trees grown in the engine that sway in wind | engine plugins, both experimental | Can a script set height and seed, do saved trees survive a restart, and what do 50,000 cost on 8 GB ([[PVE and Wind]]) |
| `telemetry-parser` | One reader for GoPro, DJI and Betaflight logs | MIT or Apache-2.0 | Same numbers as our own GoPro reader |
| LightGlue with ALIKED or DISK | Matching a render to a real frame | Apache-2.0, BSD-3 | Does it find enough matches between a render and a photo of forest. It brings PyTorch, a large dependency |
| DINOv2 | One trend number for image similarity | Apache-2.0 | Only as information, never a gate |
| torchgeo | The harness for a small ground-cover model | MIT. Each set of weights has its own license | Only if rules lose to a model by the stated margin |
| `whitebox-workflows` | The newer runtime with lidar tools | MIT or Apache-2.0, with a paid tier | Which tools are paid is not listed |
| The Water plugin | Lakes and rivers with real water | engine plugin, experimental | Does it leave the baked terrain alone when told to. A plane comes first |
| Mesh Terrain | Overhangs, caves, the seam of a scan | engine feature, experimental | Is it stable enough on a small patch ([[Mesh Terrain Deep Dive]]) |
| PX4 with its built-in physics | A first flight in the level | open source. Needs Linux or WSL2 | Does the pose stream line up with the georeference ([[PX4 with Unreal]]) |

## Later, when something needs it

| Tool | For | Price | Why not now |
|---|---|---|---|
| Gaea 2 Professional | Eroded detail on coarse terrain, unattended | $199 list | Only for variety scenes or the backdrop. Never on a site used to replay a real flight, because it invents ground that is not there. Its "limited automation" is undefined |
| World Machine | The same, with the oldest command line | $299 a seat | Same reason |
| PDAL through conda | Reclassifying lidar ground | free | Only if the survey's own ground class is poor |
| Cesium for Unreal, 3D Tiles | A streamed backdrop, or an export target | plugin free, hosted data paid | A streamer, and the plugin does not list 5.9 |
| USD export | A second consumer | free | No consumer yet |
| A reconstruction stack for scans | Slice 2 | varies | Slice 2 gets its own decision |
| Landscaping System | A bought terrain importer | $49.99 | Skipped (call 10). Reopen only if our own import recipe fails |

## Left out

| Tool or data | Why |
|---|---|
| RichDEM, pysheds, orangebox, PyCrown | GPL-3.0 |
| SuperPoint weights, MASt3R, the tree-cover and OpenEarthMap weights | Restrictive or non-commercial |
| NOAA's high-resolution coastal land cover | Its terms forbid machine-learning use |
| AirSim forks | None lists 5.9, each pins an old PX4, one is archived |
| TopoFetch | No command line, and it fetches live |
| OpenTopography | A key and daily limits for data that is keyless elsewhere |
| Houdini Apprentice | Non-commercial |
| The full OGC CDB layout, a catalogue server, a tile server | Built for many vendors and many clients. This is one pipeline and one consumer |
| rvt-py | No build for the Python version in use |
| Learned terrain super-resolution | No public weights with a clear license |

## Data licenses still to read

A layer does not ship until its terms are in its record. Read on 2026-11-27 by the builder of each fetch module, with the address in the record:

| Source | What was read | Result |
|---|---|---|
| USGS 3DEP terrain | The tile's own metadata and the USGS copyrights and credits page | public domain, credit asked |
| The open canopy height map | The open data registry page and the license deed | CC BY 4.0, with a stated citation |
| NAIP imagery through the USGS service | The service description and the USGS credits page | public domain, credit asked. No USDA page was read |
| NAIP imagery, the original tiles on Microsoft's Planetary Computer (`naip_mirror`) | The catalogue's NAIP page, which names the USDA as licensor and no terms, and the NAIP page of the AWS open data registry, 2026-12-29 | public domain, credit asked |
| LANDFIRE vegetation type | The product metadata and the citation page. No terms page could be found | access and use constraints: none, with a liability disclaimer |
| Forest type group map | The service's own metadata | a US government work, with rights waived through CC0 |
| USGS hydrography | The service description and the USGS credits page | public domain, credit asked |
| Overture | Its attribution and license page | ODbL for most rows, CC BY 4.0 for the land cover rows. Each file's license is in the record |

Still unread, and not in the path: the annual NLCD land cover. Open on Overture: what share-alike asks of a site package that is passed on. The files stay out of git either way.

## Tools for the owner's eyes

Not needed by the pipeline, useful for looking. Both are installs, and neither was looked up on the night loop: a desktop GIS viewer such as QGIS opens any layer in a site package, and a ground station such as QGroundControl shows a PX4 flight.
