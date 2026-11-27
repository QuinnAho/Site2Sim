---
updated: 2026-11-27
status: most calls decided on 2026-11-27. the exact first site is open
---
# Architecture: approaches and picks

The shape, what research settled, and the calls with their state. Evidence is in `03 - Research` ([[Research Index]]). Nothing Unreal has been run yet, so the first lanes prove each recipe on a small fixture before anything is built on it.

## The shape

```mermaid
flowchart LR
  subgraph PY["Python pipeline, outside the engine"]
    R[request] --> F[fetch] --> P[process] --> V1[validate]
  end
  P --> PKG[("site package: the only contract")]
  PKG --> B
  subgraph UE["Unreal 5.9, editor Python"]
    B[build steps] --> BK[bake scatter] --> V2[verify level]
  end
  V2 --> OUT[("level, frames, report")]
  KIT["verification kit: gate, MCP tools, run records"] -.judges.-> PY
  KIT -.judges.-> UE
```

1. **Python decides, Unreal builds.** The pipeline fetches open data, puts every layer on one site grid and writes a site package. Unreal reads only that package.
2. **The Unreal step is editor Python, not C++.** UE 5.9 has a Python-callable landscape API, so the import needs no compiled code ([[UE 5.9 Landscape Import]]).
3. **Every stage and every build step is a slot with swappable modules.** An idea is one new module, tried against the same checks as the current one.
4. **The verification kit is generic.** It holds no Site2Sim names. The project plugs its own checks and MCP tools into it.

## Five rules the design follows

- **The contract is the seam.** `site.json` and the layer files have a versioned schema. It changes only through a Decision Log entry. Everything else may change freely.
- **One module, one file.** A provider or build step never imports another. Dropping one is deleting a file and one registry line.
- **Text over binary.** Logic lives in Python, JSON and CSV. Binary assets are few, and built from a text recipe where the engine allows it.
- **Every claim has a check.** A feature lands with the check that proves it, and the same check judges every variant.
- **One Unreal slot.** The dev PC runs one Unreal process and the level build needs the GPU. Python work runs in parallel, Unreal work queues.

## Settled by research

| Question | Answer | Evidence |
|---|---|---|
| Landscape or Mesh Terrain | Landscape. Mesh Terrain is experimental and Python can only make a flat rectangle | [[UE 5.9 Mesh Terrain and Splats]] |
| Can a script import terrain | Yes. `LandscapeEditorSubsystem`: create, layer infos, heightmap and weightmap from PNG | [[UE 5.9 Landscape Import]] |
| Headless | Yes, but with a real GPU. Landscape edit layers do not merge under `-nullrhi` | same |
| Landscape size for 2 km at 1 m | 2017 vertices: 16 components x 2 sections x 63 quads. Up to 8161 without regions | same |
| Site coordinate frame | A transverse Mercator centred on the site, k = 1. UTM is up to 1 m off at a 5 km edge | [[Georeferencing and Frames]] |
| Axes | Engine X = east, Y = south, Z = up, in cm. Heights are EGM2008 | same |
| Replaying flight logs | From latitude, longitude and altitude. PX4 and ArduPilot local NED is up to 7 m off at 2.5 km | same |
| Data sources | All keyless: Copernicus GLO-30 or USGS 3DEP, ESA WorldCover, Meta canopy height v2, Overture (pinned release) | [[Geodata Rasters]], [[Geodata Vectors]] |
| OpenTopography | Not needed. 50 calls a day and a paid key for tools | [[Geodata Rasters]] |
| Scatter | One PCG graph, driven by landscape layers. Trees from a data table. Baked offline per 256 m cell | [[UE 5.9 PCG Scatter]] |
| Buildings | Geometry Script extrusion from Python, merged per 250 m tile | [[UE 5.9 Buildings and Roads]] |
| Roads | Two more weight masks from the pipeline. Landscape splines cannot be scripted in 5.9 | same |
| Custom MCP tools | Pure Python: one decorated function per tool, hot reload | [[Agent Iteration and Custom Tools]] |
| MCP server | Already running in this project's editor: port 8000, 83 toolsets, nothing to enable | [[MCP Toolset Catalogue]] |
| Example flight data | Zurich Urban MAV sample for a real replay, the GoPro Karma sample for a first parser test | [[Flight Example Data]] |
| Finding assets | The engine's Fab toolset has library search and install as MCP tools. It was registered in this project's editor | [[Landscape Look]] |
| A starter ground material | The engine ships one: `PCG_LandscapeLarge` in the PCG Biome Sample plugin | same |

## Landscape first

Decided by the owner on 2026-11-27 (D-007): start with mostly natural landscape. The research points the same way.

| Layer | Why landscape is the strong case | The weak spot |
|---|---|---|
| Terrain | USGS 3DEP gives 1 m bare-earth ground over much of the US, public domain and keyless. A 2 km site fits one landscape at 1 m | Outside the US the free global model is 30 m and includes the treetops |
| Trees | A global canopy height map at about 1 m gives where trees stand and how tall | 3 m mean error, no species |
| Ground cover | Paint layers and one PCG graph are scriptable in 5.9 | The 10 m land cover map is too coarse from 2 to 120 m. Finer masks come from aerial imagery and terrain rules |
| The look | Megascans assets through the Fab library, and a starter material in the engine | It is craft: tiling, edges, species mix, the fade of ground cover with distance |

What it moves:

- **The first site** is a natural US landscape with 1 m lidar terrain, mixed forest and open ground, and few buildings.
- **Buildings and roads** become simple stand-ins in a later slice. A dirt track is one more weight mask.
- **Masks get smarter.** Slope, height and wetness are computed from the terrain in Python and baked into the masks, so the material stays simple. Epic's own survey-data guide does the same: 8 layers, every pixel summing to exactly 255, edges warped with noise ([[Landscape Look]]).
- **Assets** are found with Fab library search over MCP and installed under `Content/Fab`, outside git (D-008).

**Collision** is not extra work for the environment. The landscape builds its own when the heightmap is imported. Scatter gets it per asset: trunks and rocks on, grass off. It exists because the level is meant to be flown in: crashes, lidar and rangefinder rays, and height above ground all hit collision, not what is drawn.

Urban is harder for reasons the research measured: buildings are boxes without facades, landscape splines cannot be scripted, and GPS in the Zurich sample sits 3.6 m from the ground truth on average.

## The calls

The first option of each row is the recommendation.

| # | Call | Recommended | Other options | State |
|---|---|---|---|---|
| 1 | Language split | Python builds the world and the tools. C++ only for runtime code. No Blueprint logic | More C++, or Blueprint tools | taken as recommended, D-009 |
| 2 | Where Unreal-side code lives | Two plugins: `Site2SimBuild` (this project) and `VerifyKit` (generic) | Plain project content | taken as recommended |
| 3 | Python environment | `uv`, with its cache inside the repo folder | Plain venv and pip | decided, D-006 |
| 4 | Home of the verification kit | A folder in this repo with no Site2Sim names in it. Its own repo once a second project adopts it | Own repo now | taken as recommended |
| 5 | Base of the kit | Python on Epic's own agent tools and agent mode. Fall back to lifting `ue.ps1` from DEEP, the owner's earlier Unreal project | Lift `ue.ps1` straight away | decided, D-007 |
| 6 | MCP tools | The engine's toolsets, plus two Python toolsets of ours: generic probes and Site2Sim probes | Engine toolsets only | taken as recommended |
| 7 | The C++ module in the project | Park it: remove the module until the sim slice needs runtime code | Keep it, fix it and update Visual Studio first | decided and done, D-007 |
| 8 | First site | A natural US landscape with 1 m lidar terrain | The place an example flight was filmed | landscape decided, D-007. The exact place is open |
| 9 | SITL stack | Decide at milestone 2. PX4 is the likely one | Pick now | decided, D-007 |
| 10 | Buy the import tool | No. Skip the trial | 1-day trial of Landscaping System, $49.99 | taken as recommended |

### Call 1 in detail: who does what

Judged by how fast an agent can change, run and prove something.

| Work | Where | Why |
|---|---|---|
| Fetch, process, validate, report | Python outside the engine | Tests run in seconds with no Unreal, so many agents can work at once |
| Level build steps | Editor Python | Landscape, Geometry Script and PCG calls are Python-callable in 5.9. No compile, reload without a restart |
| MCP tools and probes | Python toolsets | One function per tool, typed arguments become the schema |
| Runtime sim: drone, sensors, SITL bridge | C++ | Python is editor-only and cannot ship in a packaged build |
| Engine gaps Python cannot reach | One small C++ editor function per proven gap | Known gaps: landscape splines, the explicit Nanite build call |
| PCG graph, landscape material | A Python recipe where the API allows, else authored once and driven by parameters | Binary assets cannot be merged. The recipe is text |
| Tuning numbers | JSON and CSV in the repo | A design change is a data change |
| Blueprint | None for logic. An editor button for the owner if wanted | Binary, and the slowest loop: 5 to 30 s per edit through MCP, some steps by hand only |

Loop speeds, all estimates until the kit measures them: a warm editor driven over MCP answers in 1 to 10 s. A cold headless run costs 20 to 120 s of editor boot. A C++ change costs 1 to 5 minutes. Warm runs are for speed, cold runs are the evidence.

### Where C++ comes back (D-009)

| Worth a C++ split | Why |
|---|---|
| Runtime sim code: the drone, its sensors, the flight stack bridge | Python is editor-only and cannot run in a packaged build, and the bridge is timing-critical |
| One engine gap at a time, exposed to Python | Proven gaps so far: landscape splines, the explicit Nanite landscape build, the native splat plugin |
| A build-time hot loop, after measuring | Pushing a million instances or thousands of meshes one call at a time from Python may be slow. One batched call fixes it |

Not worth it: the pipeline, the level build steps, the MCP verification tools, materials and tuning data. C++ there only adds compile time, editor restarts and packaging gates.

When it comes back it is a plugin with a runtime module and a small editor module, so the project stays Blueprint-only and the plugin can drop into another Unreal project.

### Call 7 in detail: why the module was removed

The module was removed on 2026-11-27 (D-007) and the project is Blueprint-only again. What was found first:

- A new class had been given the module's own name, so its files replaced the module's and the `IMPLEMENT_PRIMARY_GAME_MODULE` line was gone. The game module could not have loaded.
- Project file generation failed with `Unexpected ProjectFileFormat 'Default'`. UE 5.9 needs Visual Studio 2022 17.14 (`Engine/Config/Windows/Windows_SDK.json:87`) and the dev PC has 17.11. The preferred compiler is MSVC 14.44, and 14.40 to 14.43 are banned.
- While a module exists, the editor cannot open the project without compiling it. That blocked every Unreal lane, including the Python ones.

Before C++ returns: Visual Studio 2022 at 17.14 with the C++ game workload and the Windows 11 SDK 26100. No UE 5.9 C++ build has been proven on the dev PC, so the first one is a check in itself.

## Modules: slots and providers

The owner's requirement ([[Decision Log]], D-004): an idea is built as a small MVP, verified, and then kept or dropped, without tearing the codebase apart.

| Slot | It must produce | First module | Ideas to try later |
|---|---|---|---|
| elevation | `layers/height.tif` in metres on the site grid | `usgs_3dep` | `copernicus_glo30`, GLO-30 minus canopy, lidar terrain |
| land cover | one weight mask per surface | `esa_worldcover` | masks from aerial imagery |
| canopy | `layers/trees.tif` in metres | `meta_chm_v2` | canopy from lidar |
| vectors | buildings, roads, water, hazards as GeoJSON | `overture` | OpenStreetMap through QuackOSM |
| trees | a table of tree points with heights | local maxima | crown segmentation, density only |
| flight log | a track table: time, latitude, longitude, altitude, orientation | `gopro_gpmf` (built) | `px4_ulog` next, since PX4 is the likely stack. Then `zurich_mav`, and `telemetry-parser` for GoPro, DJI and Betaflight |
| terrain builder | a level with terrain | `landscape` | `mesh_terrain` |
| buildings builder | meshes per tile | Geometry Script extrusion | PCG polygons, shape grammar |
| roads builder | road surfaces | weight masks | draped ribbons, splines through C++ |
| scatter builder | instances | PCG on landscape layers | PCG on textures, direct instancing |

How it stays cheap to experiment:

- A request names one module per slot. The manifest records which module and version made each layer.
- A variant is a second run that changes one slot: `--variant trees=crowns`. Only the changed layers are rebuilt. The rest are reused by content hash.
- The gate runs the same checks on both and prints the numbers side by side, with frames from the same camera poses. The owner picks on evidence.
- Keeping one is changing a default. Dropping one is deleting its file. An experiment lives on its own branch until then.
- Unreal build steps work the same way. Each step tags what it spawns, so it can be cleared and rerun alone without rebuilding the level.

## The verification loop

The owner's requirement ([[Decision Log]], D-002): a solid verification loop, generic enough for other Unreal projects, with an extensive set of MCP tools as part of it.

| Layer | What it proves | Runs in | Needs Unreal |
|---|---|---|---|
| L0 | Pure functions: grid maths, height encoding, tile names, log parsing. Lint | pytest | no |
| L1 | The package: schema, every layer on the same grid, value ranges, a license per layer, a golden site that must not drift | Python | no |
| L2 | The level builds headless from the fixture package | a cold run with exit code and result file | yes |
| L3 | The level matches the package: heights at 100 points, georeference round trip, layer weights, orientation, a collision trace | Python tests inside the editor | yes |
| L4 | Frames from fixed geographic camera poses, compared with the accepted ones, then shown to the owner | scene capture | yes |
| L5 | Frame time in play. Recorded with no limit until the sim slice sets one | perf tools, at milestones | yes |
| L6 | The packaged build runs. Only once runtime C++ exists | package and smoke | yes |

Rules carried over from DEEP: one PASS or FAIL line, exit code 0 only on pass, zero tests is a fail, a missing report is a fail, crash strings are a fail, timeouts kill the whole process tree. One Unreal process at a time through a real named mutex (DEEP's `main` has none).

Every run writes one JSON record: commit, engine version, verb, pass, reason, counts, failed tests, metrics with their limits, artifact paths, and a "not verified" list.

**Generic kit** (any Unreal project): the gate script, process handling, the mutex, the run record, an MCP command-line client, a scenario runner, and the `VerifyKit` Python toolset. It reuses Epic's `Engine/Extras/AgentTools` (headless run, result file reader, MCP smoke client, log digest) and agent mode, which already gives exit codes and watchdogs.

**Project side**: one config file, the pytest suites, the package validator, fixtures and frame baselines, and the `Site2Sim` toolset.

### MCP tools, in three tiers

1. **Engine toolsets, already on.** Core for the loop: EditorToolset (level and actor state, play in editor, `execute_python`), ConsoleToolset (commands, cvars, the log), SceneCaptureToolset (a frame from any camera pose), PerfToolset (frame timings), AutomationTestToolset, ConfigSettingsToolset. Per lane: PCGToolset, LiveCodingToolset. Risky write tools go on the registry's block list.
2. **`VerifyKit` toolset, ours, generic.** The gaps the catalogue found: wait N frames, average frame timings over N frames, a trace that returns the hit point, normal and actor, sweeps, a capture at a named pose saved to disk, a level summary, save level, read an ini key, start and stop a CSV capture.
3. **`Site2Sim` toolset, ours.** Latitude and longitude to engine and back, height at a coordinate, layer weights at a coordinate, instance counts in an area, site info from the manifest, rerun one build step, capture at a geographic pose.

Image comparison stays outside the editor, in the client.

## Repo layout

```
Site2Sim/                      repo root
  CLAUDE.md
  docs/                        the vault
  pipeline/                    Python package and its tests
    src/site2sim/              request, fetch, process, package, validate, report, cli
      <slot>/                  one file per module, plus a one-line-per-module registry
    tests/                     unit and golden-site tests
  schemas/                     the site package schema, read by both sides
  fixtures/                    small public test data that is allowed in git
  data/                        downloaded example data, not in git
  tools/
    gate.py                    the gate: one PASS or FAIL line
    ue-kit/                    the generic Unreal kit, including the VerifyKit plugin
  ue/                          the Unreal project
    Plugins/Site2SimBuild/     build steps, the Site2Sim toolset, material and PCG graph
    Content/Sites/             generated levels, not in git
  sites/                       site packages and caches, not in git
```

The `.uproject` reaches the kit's plugin through `AdditionalPluginDirectories`, so the kit stays one folder that can become its own repo.

## First lanes

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| 1a | Grid and frame maths as pure, tested functions: the site frame, the landscape grid, height encoding | no | nothing |
| 1b | Four fetch modules in parallel, one agent each: elevation, land cover, canopy, vectors | no | the first site |
| 1c | Process, package, validator and the golden fixture | no | 1a, 1b |
| 1d | A report page where the layers line up over imagery. Milestone 1 demo | no | 1c |
| 0b | The kit MVP on Epic's agent tools: one headless run under agent mode with the mutex and the run record, then 5 deliberate failures | yes | nothing |
| 0c | MCP: the client, three VerifyKit tools, a smoke check | yes | 0b |
| 2 | Milestone 2: the level from the package, with L3 and L4 checks | yes | 0b, 1c |

Lane 0a is done: the pipeline skeleton, the `uv` environment and the gate. Lanes 1a to 1d need no Unreal, so they can run on loop.

## Risks

- **Nothing Unreal was run.** Every Unreal fact comes from reading source. Mitigation: fixture-first lanes.
- **Experimental engine APIs.** The landscape API is marked for change in 6.0, and MCP and the toolsets are experimental. Mitigation: the engine stays at 5.9.0, and all engine calls sit behind one thin module per step.
- **The dev PC.** 4 cores, 8 GB of video memory, one Unreal slot and a nearly full system drive. The project has ray tracing on, which made the first shader compile slow (up to 109 s for one shader in the log).
- **Bare earth outside the US.** No clean global terrain model exists. Tree-covered ground will bulge until a module fixes it.
