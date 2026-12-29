---
updated: 2026-11-27
status: living. the target design for the long term
---
# Architecture

What Site2Sim is built to become, which parts must stay stable, and which parts are meant to be swapped. How it gets there is in [[Roadmap]]. How it is proven is in [[Validation]]. Which outside software it leans on is in [[Third Party]]. The calls behind it are in [[Architecture - Approaches]] and the [[Decision Log]].

## In one paragraph

Site2Sim is a **baker**: it builds a site once, offline, from open data, into a versioned package, and a thin engine step turns that package into a level. Commercial tools in this field are either bakers or streamers ([[Enterprise Prior Art and Standards]]), and the bakers have spent years trying to standardise what sits between the data work and the engine. Here that seam is the design. The niche no opened product covers: natural landscape first, one command, open data, every license tracked, for low-altitude drone flight, and later the join with scanned patches.

## Two rules that hold everywhere

From the owner (D-022).

1. **Physically accurate, and metric.** Real heights, real sizes, real positions. The engine's height is the real height. A convenience, such as a view that opens above the ground, is added beside the data and never by moving it.
2. **Map data sets bounds.** The aerial image and the map layers decide where each surface, tree and object goes. They are never projected onto the geometry as its material. The look comes from real assets placed inside those bounds. A view that colours the ground by mask is a debug view.

## Context

```mermaid
flowchart TB
  owner(["The owner"]) -->|"a place and a radius"| S2S
  agents(["Build agents"]) -->|"lanes and checks"| S2S
  data[("Open data: elevation, imagery, canopy, vectors")] --> P
  fab[("Asset library")] --> B
  flights[("Real flight logs and video")] --> V
  subgraph S2S["Site2Sim"]
    P["pipeline"] --> PKG[("site package")] --> B["Unreal build"] --> L[("level")]
    V["validation"] -.-> PKG
    V -.-> L
  end
  L --> sim["Drone simulation, flight stack in the loop"]
  L --> exports["Exports: USD, 3D Tiles"]
```

## The parts

| Part | Its job | Built with | State |
|---|---|---|---|
| `pipeline` | Request, fetch, process, package | Python, `uv` | Fetch works for seven sources and one reference on the first site. Process writes every layer, seven ground masks, a tree table and the engine's files ([[1b fetch]], [[1c package]]) |
| Site package | The contract between data and engine | Files plus a JSON Schema | Built at schema 0.4.0, grown from 0.1.0 by optional fields only, with schemas in `schemas/` (D-017) |
| `Site2SimBuild` | Package to level | An Unreal content plugin, editor Python | Not built. Its landscape recipe is proven on a fixture ([[x3 landscape probe]]) |
| `Site2SimRuntime` | Fly it: the drone, its sensors, the flight stack bridge | An Unreal C++ plugin | Parked with the flight side (D-016, [[PX4 with Unreal]]) |
| `ue-kit` and `VerifyKit` | Run Unreal headless and probe it over MCP. Generic, no project names | Python on Epic's agent tools | `info`, `run`, `editor`, `mcp` and `smoke` built and proven. VerifyKit has three tools: a level summary, traces at points, a frame from a pose ([[0c mcp tools]]) |
| `validation` | Does the result match the real place | Python checks and one report | The check registry, the report with four outcomes, 35 checks with their faults, and rungs V1 and V2 of [[Validation]] are built. Rung V3 waits for labelled points, and V4 to V6 for later stages |
| Gate and CI | Is the code right | `tools/gate.py`, GitHub Actions | Built and proven |

## Four contracts that stay stable

Everything else may be rewritten. These change only through a Decision Log entry.

1. **The site package.** Its schema carries a version. Adding a field is a minor bump. Renaming or removing one is a major bump with a migration note. The engine step refuses a package whose major version it does not know.
2. **Slot interfaces.** Each slot fixes what a module takes and what it must produce. A module is one file plus one registry line, and records its own name and version in the manifest.
3. **The records.** The gate's run record, the kit's run record and the validation report each have a schema number. Reports for people are generated from them, never written beside them.
4. **The names.** Command-line verbs and MCP tool names are an interface. A renamed tool breaks scripts the same way a renamed function does.

## The site package, as it should be

```
site_<id>/
  site.json            manifest: request, frame, layers, provenance, checks
  raw/                 fetched windows, untouched, each with its hash
  layers/              analysis layers on the site grid, cloud-optimised GeoTIFF
    height.tif  canopy.tif  slope.tif  wetness.tif  surface_<name>.tif
    trees.parquet      tree points: position, height, species group
    vectors/           water, tracks, buildings, hazards
  unreal/              exactly what the engine step reads, and nothing it must think about
    build.json         layout, scales, centre height, layer names, module picks
    height.png  layer_<name>.png  trees.csv
  validation/          the report, its page, frames
  ATTRIBUTION.md       generated: every source, its license and its credit line
```

What the manifest holds:

| Block | Content | Borrowed from |
|---|---|---|
| `schema_version` | The contract version | semantic versioning |
| `request` | Centre, radius, seed, options, the module picked for every slot | |
| `frame` | The projection string, origin, vertical datum, geoid offset at the centre, pitch, landscape layout | [[Georeferencing and Frames]] |
| `layers` | Per layer: file, hash, the module and its version, and its source with name, address, release or date, license and credit line | STAC's fields for source and license |
| `provenance` | What went in (with hashes), which parameters, which tool versions and lock file, and what came out (with hashes) | the SLSA provenance shape |
| `determinism` | Which outputs are bit-identical on a rerun, and why the others are not | reproducible builds |
| `classes` | The class table: id, name and colour for every ground surface and scatter class, so a label image can be decoded | |
| `checks` | The validation results | |

Two rules follow from it. A rerun with the same request, seed and data versions must give the same hashes, and the gate tests that on the golden site. And the lowest-quality input caps how far the output can be trusted, so each layer records how accurate its source claims to be.

A sketch of the manifest, with one layer shown. The values are made up. This was the draft that lane 1c started from: the field names as built are in [[1c package]], and they win where the two differ.

```json
{
  "schema_version": "0.1.0",
  "site_id": "example_2km",
  "request": {
    "centre": [39.43, -82.54], "radius_m": 1000, "seed": 7,
    "modules": {"elevation": "usgs_3dep@1", "canopy": "meta_chm_v2@1", "ground_masks": "rules@1"}
  },
  "frame": {
    "crs": "+proj=tmerc +lat_0=39.43 +lon_0=-82.54 +k=1 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs +type=crs",
    "vertical_datum": "EGM2008", "pitch_m": 1.0,
    "landscape": {"components": 16, "sections": 2, "quads_per_section": 63, "vertices": 2017}
  },
  "layers": [{
    "id": "height", "file": "layers/height.tif", "sha256": "...", "module": "usgs_3dep@1",
    "source": {"name": "USGS 3DEP 1 m", "href": "...", "date": "...", "license": "...", "credit": "...", "stated_accuracy": "..."}
  }],
  "provenance": {
    "inputs": [{"href": "...", "sha256": "..."}],
    "tools": {"site2sim": "0.1.0", "lock_sha256": "..."},
    "outputs": [{"file": "unreal/height.png", "sha256": "..."}]
  },
  "determinism": {"bit_identical": ["layers/*", "unreal/*"], "not_identical": []},
  "checks": "validation/report.json"
}
```

## Slots: what is meant to change

An idea is a new module in one slot, tried against the same checks as the current one (D-004).

| Slot | Must produce | First module | In the queue |
|---|---|---|---|
| elevation | `height.tif` in metres | `usgs_3dep`, 1 m bare earth | `copernicus_glo30`, lidar ground gridded without PDAL |
| imagery | a 4-band reference image | NAIP through the USGS image service, or the same tiles from a public mirror | Sentinel-2 |
| canopy | `canopy.tif` in metres | `meta_chm_v2` | canopy from lidar |
| terrain derivatives | slope, wetness, position on the slope | numpy plus WhiteboxTools | xdem |
| biome | a biome and species-group class | LANDFIRE vegetation type plus the forest type group map | NLCD |
| ground masks | one weight mask per surface, every cell summing to 255 | rules: vegetation index, canopy height, slope, wetness, with the biome as prior | a small trained model, only if it beats the rules by a set margin |
| vectors | water, tracks, buildings, hazards | USGS hydrography for water, Overture for the rest | OpenStreetMap, forest road layers |
| trees | tree points with heights | local maxima and watershed on the canopy raster | filling to match stand density |
| flight log | a track table | `gopro_gpmf`, built | `px4_ulog`, `zurich_mav`, `telemetry-parser` |
| terrain builder | a level with terrain | `landscape` | `mesh_terrain`, for overhangs and scan seams only |
| ground material | a landscape material and its layer infos, from library surfaces chosen per mask. Never the aerial image | 8 weight-blended layers on shared samplers | height blend, virtual texturing, displacement |
| tree assets | a small library of meshes per species group and height band | trees grown with PVE, which can sway in wind. The owner's first choice (D-016), still to be proven by experiment x4 ([[PVE and Wind]]) | static library meshes, as the fallback |
| scatter | instances | PCG on landscape layers, baked per cell. Trees that sway go through PCG's Skinned Mesh Spawner | a runtime grass tier |
| wind | one wind vector for the whole level | one owner that feeds the foliage wind (D-013, D-016) | gusts. Feeding a vehicle's physics, if the flight side returns |
| grass | grass | Landscape Grass Type | PCG runtime grass |
| water | water surfaces | a plane at the water level | the Water plugin's bodies |
| sky | sun direction, fixed exposure and a weather bucket for a date, a time and the place | the sun position worked out in the pipeline, five sky actors spawned by script ([[Sun Sky and Weather]]) | clouds from airport weather reports, seasons |
| labels | a class id on everything placed, and the class table in the manifest | a stencil value per scatter class, a surface type per ground layer ([[Sensors and Labels]]) | a label material for ground classes |
| sensors, at runtime | camera, depth, labels and ranges | scene captures with depth as 32-bit float, line traces | a fisheye lens by cube capture and remap |
| buildings and roads | stand-ins | extrusion, weight masks | a later slice |
| export | another format | none | USD, 3D Tiles |

## Engineering practice

Taken from what enterprise pipelines and the wider geospatial field do in public, cut to what one person with agents can keep up.

| Practice | State | Why |
|---|---|---|
| A versioned data contract | designed | The seam every module relies on |
| Provenance and a hash on every input and output | designed | A build can be explained and repeated |
| Source and license per layer, and a generated attribution file | designed | Open data comes with duties, and they should not depend on memory |
| Standard formats: COG for rasters, GeoParquet or GeoJSON for vectors | adopted | Any GIS tool can open a package |
| A quality report with hard gates | designed in [[Validation]] | No opened vendor publishes one. It is hygiene and a difference |
| A gate script, proven with deliberate failures | built | Nothing is done without it |
| Continuous integration from the lock file | built | "Passes here" also means "passes on a clean machine" |
| Pinned dependencies and pinned CI actions | built | Repeatable, and a smaller supply-chain surface |
| A pre-push scan for private terms and secrets | built | The repo is public |
| Decisions as numbered entries, lanes as notes | built | The reasons outlive the session |
| Run records for every check | built for the gate and the kit | Trends and honest reports come from records |
| Acceptance checks the builder cannot see | planned | Agents find hidden answers when they can reach them ([[Validation Research]]) |
| Releases with version numbers and a change log | later, at slice 1 | Not before there is something to release |
| A self-hosted runner with a GPU for the Unreal checks | later | Cloud CI has no engine |
| Dependency and license scanning | later | Two candidate libraries are already ruled out for being GPL |
| Export adapters behind the package | later | Only when a second consumer exists |

Avoided on purpose: the full OGC CDB structure, any hosted service (a catalogue server, a tile server), a vendor's runtime or tool chain as a requirement, automatic module discovery, and an AirSim fork.

## Where each language lives

Python builds the world and the tools. C++ is only for what must run in a packaged build or cannot be reached from Python. Blueprint holds no logic. The table and its reasons are in [[Architecture - Approaches]] (call 1 and "Where C++ comes back").

## Repo layout, long term

```
pipeline/                 the Python package: frames, slots, cli, tests
schemas/                  the package schema and the record schemas
examples/                 request files for public example sites
fixtures/                 small public data that tests need, with their licenses
tools/
  gate.py                 the Python gate
  ue-kit/                 the generic Unreal kit and the VerifyKit plugin
ue/                       the Unreal project, Blueprint-only
  Plugins/Site2SimBuild/  build steps, the Site2Sim toolset, material and graph assets
  Plugins/Site2SimRuntime/ C++ for the sim, when its slice starts
  Content/Fab/            installed asset packs, not in git
  Content/Sites/          generated levels, not in git
data/                     downloaded example data, not in git
sites/                    site packages and caches, not in git
docs/                     this vault
```

## Risks that shape the design

- **Experimental engine parts.** The landscape scripting API is marked for change in 6.0. MCP, the toolsets, PVE, Mesh Terrain, the Water plugin and the native splat plugin are all experimental. The engine stays pinned, each engine call sits behind one thin module per step, and each experimental part is a module that can be dropped.
- **One Unreal slot on the dev PC.** Everything that can be proven without Unreal is. The pipeline carries most of the iteration.
- **No clean bare-earth terrain outside the US,** and no open flight over natural US terrain with video. The first makes US sites the proving ground. The second means the owner's own flights will be the real validation data, kept out of this public repo.
- **Asset terms.** The asset library's license text that could be read says nothing on machine learning. It matters only if rendered frames become training data (D-008).
