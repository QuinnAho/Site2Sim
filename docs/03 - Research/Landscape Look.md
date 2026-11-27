---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Natural landscape look, 2 to 120 m, UE 5.9 (research note)

> [!note] Orchestrator review, 2026-11-27
> - Checked by the orchestrator in the source: the Fab toolset is real. `Engine/Plugins/Fab/Source/FabToolset/Private/FabToolset.h` declares `SearchFabMyLibrary` (line 282) and `InstallFabListing` (line 399) as MCP tools, next to `SearchFabListings`, `GetFabListingDetails` and `FabSignIn`.
> - An early report: the grass comparison (step 4) and most of the species data (step 3) are not done. The budgets are estimates.
> - The summary of Epic's survey-data guide came through a text proxy and a summarising fetch, so confirm a number against the page before building on it.


Status: early report. Steps 1 (partly), 2, 2d, 5, 6 answered from sources opened. Step 3 only partly. Step 4 and the ground-material internals of step 1 were NOT read in the engine source (time box). See "Not verified".

## First-version recipe (10 lines)

1. Landscape: 2017 x 2017 heightmap, 1 m per quad, from the settled import path.
2. Ground material: one master landscape material, 8 layers (Meadow, ForestFloor, Rock, Scree, Snow or Soil, Wetland, RiverGravel, Bare), non-weight-blended off, Advanced Weight Blending on (see step 6).
3. Ground textures: 1 tiling set per layer, 2K albedo + normal + packed roughness/AO, ambientCG or Megascans surfaces. Use 2 UV scales per layer plus a macro-variation noise to hide tiling.
4. Paint masks: computed from slope, height, wetness plus land-cover data, noise-warped edges, each pixel sums to exactly 255.
5. Trees: from the table of points, 6 species meshes, 3 to 4 variants each, Nanite, placed from the biome class (step 3).
6. Understory and ground cover: PCG graph, probability = layer weight, runtime tier for grass/ferns/pebbles, baked tier for rocks/bushes.
7. Grass: PCG runtime generation within about 128 m, cull about 70 m, no collision.
8. Water: Water plugin lake/river body, or flat plane fallback.
9. Far view: Nanite trees carry the 120 m look; fade the carpet over about 30 m with stacked cull bands.
10. Budget: stay under about 1.5 M visible foliage instances on an 8 GB card until measured.

## Ranked: what decides the look at 2 m and 120 m

1. Ground color variation and tiling. At 2 m the eye reads the ground first. Macro noise, 2 UV scales, per-layer tint. (Both views.)
2. Layer transitions and edges. Paint edges must not follow straight data pixels: warp with noise 6 to 48 m wavelength (step 6 guide). Both views.
3. Density, clumping and grid-free scatter. Jitter, noise-driven clumps, layered densities with several seeds. Mostly 2 m.
4. Species mix and canopy edge. Right species per biome, mixed ages and heights, no wall of identical trees. Mostly 120 m.
5. Edge fade of the ground cover and Nanite tree silhouettes. A visible ring where grass ends is the classic fail. Mostly 120 m.

Not in the top 5 but close: lighting and sky, water edges, slope-driven rock.

## First-version numbers (my proposal, not measured)

- Layers per landscape component: 8 target layers in the material. Layer samplers cost texture fetches per layer; keep the shader under the 16 texture sampler limit by sharing samplers (not verified in source).
- Ground texture: 2048 x 2048 per layer, 3 maps (albedo, normal, ORM) = 24 textures, about 24 x 16 MB (BC7 with mips, estimate) = about 400 MB at most. Use 1K for low-weight layers to save VRAM.
- Weight masks: 2017 x 2017, 8 bit, 8 files.
- Tree meshes: 6 species x 3 variants = 18 Nanite meshes. Plants/shrubs: 6 meshes. Grass/flowers/ferns: 6 meshes. Rocks: 6 meshes. Total about 36 meshes.
- Instances: trees 20k to 60k per 2 km box (about 5 to 15 per hectare scale is typical for sparse; denser forest 50k), shrubs 50k, rocks 5k, runtime grass only inside 128 m radius (a few hundred thousand). Treat as starting points; measure with the PCG performance skill first.
- The owner's 8 GB card: Nanite foliage and runtime grass are the cost, not textures.

---

## Step 1. Ground material

Opened:
- `Engine/Source/Runtime/Landscape/Classes/Materials/` holds `MaterialExpressionLandscapeLayerBlend.h`, `...LayerSample.h`, `...LayerSwitch.h`, `...LayerWeight.h`, `...LayerCoords.h`, `...GrassOutput.h` (listing only; headers not read).
- Epic's survey-data guide says set "Advanced Weight Blending" when creating layer infos, otherwise paint renders black and glossy after reload; rebuild material instances before saving each proxy or the ground loads gray (step 6).
- `Engine/Plugins/Experimental/PCGBiomeSample/Content/Materials/`: `PCG_LandscapeLarge`, `BiomeSample_Height_RVT`, `PCG_Rocks`, `PCG_Foliage_01*`, `PCG_Trunk_01*`. Layer infos in `Maps/BiomeSampleLevel_sharedassets/` (`Land_LayerInfo`, `Mountain_LayerInfo`, `Shore_LayerInfo`). So a usable starter landscape material exists: `PCG_LandscapeLarge` (3 layers: land, mountain, shore). Material graph itself not opened (uasset binary).
- Other starter landscape materials: `Engine/Content/OpenWorldTemplate/LandscapeMaterial/` (folder exists, contents not listed), `Engine/Content/Tutorial/Landscape/TutorialAssets/Landscape_Material.uasset`.

Python material authoring, all in `Engine/Source/Editor/MaterialEditor/Public/MaterialEditingLibrary.h` (UE_API static functions; Python-exposed through the library class, `UMaterialEditingLibrary`):
- create expression: `CreateMaterialExpression(Material, ExpressionClass, X, Y)` line 243; `CreateMaterialExpressionEx` line 166; in a function: `CreateMaterialExpressionInFunction` line 494.
- connect to a material output: `ConnectMaterialProperty(FromExpr, FromOutputName, EMaterialProperty)` line 307.
- connect two expressions: `ConnectMaterialExpressions(From, FromOutput, To, ToInput)` line 318. Disconnect: 327, 336.
- delete: 224, 228, 232. Layout: `LayoutMaterialExpressions` line 381. Recompile: `RecompileMaterial` line 347.
- usage flag: `SetMaterialUsage` line 263 (landscape needs `MATUSAGE_...` for RVT or grass as applicable; enum not checked).
- instances: `SetMaterialInstance{Scalar,Texture,Vector,StaticSwitch,RuntimeVirtualTexture}ParameterValue` lines 545 to 611.
- Creating the `UMaterial` asset itself: via `AssetTools.create_asset` with `MaterialFactoryNew` (standard editor Python; not checked in this pass).
- The layer nodes are plain `UMaterialExpression` subclasses, so `CreateMaterialExpression` with `unreal.MaterialExpressionLandscapeLayerBlend` should work; layer entries (`Layers` array of name, blend type, textures) are set as properties. Struct field names not opened.

Landscape side: `Engine/Source/Editor/LandscapeEditor/Public/LandscapeEditorSubsystem.h` has `PythonCallable` functions incl. `ImportHeightmapFromFile` (line 177) and a weightmap import at about line 190 (line numbers from grep of the header).

Not opened and from memory only (mark as unverified): slope/height driven rock via material nodes (WorldNormal.z, absolute world Z) feeding layer weights or a "Landscape Layer Weight" fallback; RVT blending of meshes into ground; landscape tessellation was removed in 5.x and Nanite landscape is the 5.9 route (each Nanite proxy costs about 1 GB to save in the 8 km guide).

Recommendation: do not rely on material-only slope. The guide computes slope, northness, topographic position, wetness in data and bakes them into the masks. That keeps the material simple and scriptable.

## Step 2. Assets

### 2a. Ships with the engine (opened as folder listings)
- `Engine/Plugins/Experimental/ProceduralVegetationEditor/Content/SampleAssets/`: StarterContent (ConiferTree_01, DeciduousTree_01, Deciduous_Shrub_01, Plant_01, Presets, Trunk_Profiles), Tree_Common_Hazel_01, Tree_European_Beech_01, Tree_European_QuakingAspen_01, Tree_Norway_Maple_01 (each with Instances), WindSettings (tree, sapling, ground scatter), Materials/MasterMaterials (`MA_Foliage_Trees`, `MA_Foliage_Trees_TwoBarkBlend`), Maps/Asset_Zoo.umap, PCG/Wind_Example_PCG.
- Presets in `.../StarterContent/Presets/`: Leaf_Tree_01 to 04, Pine_01, Sapling_01, Shrub_01, Spruce_01, Spruce_02, Tropical_01. So the species set is: broadleaf x4, hazel, beech, aspen, maple, pine, spruce x2, shrub, sapling, tropical. No grass or rock there.
- Python tests exist: `.../Content/Python/pve_tests/test_pve_execution.py`, `test_pve_export.py` (not read; they show a scripted route to run a preset and export).
- `Engine/Plugins/Experimental/PCGBiomeSample/Content/`: biome assets BroadleafForest, ConiferousForest, Desert, MountainForest, Landslide, boulders, seedlings, runtime ground scatter graphs incl. `..._RuntimeGrass`, GPU scatter graphs. Biome Core needs no scripting surface (already ruled out), but these graphs and materials can be copied as reference.
- Not opened: mesh counts, licensing of these sample meshes, their LOD/Nanite flags. Assume engine content license, but not read.

### 2b. Fab and Megascans license
- `https://www.fab.com/eula` opened: the page holds only a summary of the Fab Standard License and CC-BY; the fetch showed NO clause on generative AI, machine learning training or synthetic data. Full EULA text not reachable by my fetch. The summary says content may be used "with any compatible tools" (quoted by the fetch tool, not verified word for word).
- `https://www.fab.com/o/ai-info` opened. Quoted: "Within the product detail pages, users have the ability to see if a product was created with the help of generative AI." and "Fab is the official home of Quixel Megascans". It has no text on ML training or synthetic data.
- Megascans AI terms: seen in press only, not on a primary Epic page. The Quixel announcement of 2026-11-05 is quoted by tutkit.com: "Megascans and Megaplants may now be used for training AI models." The same article says the Fab license text was not yet updated at publication, and that nothing is said about commercial use of trained models. So: using Megascans as ordinary game/sim assets is fine under Fab Standard License; training or synthetic-data uses are claimed allowed by Quixel but not confirmed in the Fab EULA text. Treat as "needs reading the live EULA before relying on it".
- Free again: cgchannel (search snippet only, page itself returned 403), 80.lv and digitalproduction (snippets only): entire Megascans library free on Fab from 2026-11-05, listings updating until 2026-11-12, "over 23,000" assets, some old low-quality assets not moved, login must match the old Quixel login. Owner says about 20k; press says 23k. "Permanent" wording is press, no primary page found.
- Project note: the repo is public. Do not commit Megascans files (Fab Standard License is not a redistribution license for raw assets; summary text only).

### 2c. CC0 sources
- Poly Haven: `https://polyhaven.com/license` opened. Line: "Our assets are all licensed as CC0, which is effectively Public Domain". Terms of Service forbid "Web scraping or data mining without express permission" (site, not assets). Categories for trees/plants/rocks/ground not listed in this pass (not opened).
- ambientCG: `https://docs.ambientcg.com/license/` opened. License: Creative Commons CC0 1.0 Universal; commercial use and raw files in a project allowed; credit not required. Category list page opened: types Material, HDRI, Substance, Decal, Atlas, 3D Model, Plain Image, Brush, Terrain; categories include Ground, Rock, Rocks, Grass, Foliage, Leaf, Moss, Pine Needles, Bark, Logs, Gravel, Snow, Terrain, Flower Set, Scattered Leaves. Counts not shown. Few real 3D trees; best for ground surfaces.
- Pick: ambientCG for ground tiling surfaces in a public repo (CC0 lets you commit them); Megascans for trees, plants, rocks (outside git).

### 2d. Fab library by script (from engine source, opened)
Entry points: `Engine/Plugins/Fab/Source/FabToolset/Private/FabToolset.h`, class `UFabToolset` (line 38), all `UFUNCTION(meta = (AICallable ...))`, module `FabToolset` with `LoadingPhase: None`, Editor target only (`Fab.uplugin`). They are editor MCP toolset tools (via ToolsetRegistry), not Python-callable (no `PythonCallable` meta seen, grep showed only AICallable).
- `SearchFabListings` line 104 (Read): keywords, sort, free only, asset formats, count 1 to 24, cursor, listing types, categories, sellers, licenses, tags. Works with no sign-in.
- `SearchFabSellers` line 168 (Read).
- `GetFabListingDetails` line 229 (Read, needs sign-in).
- `SearchFabMyLibrary` line 282 (Read, needs sign-in): same filters plus `AddedSince` date. This is the search of the owner's library.
- `InstallFabListing` line 399 (Write): needs listingId, assetFormat, engineVersion, distributionMethod, title, optional fileId. Fire and forget: returns "handed-to-editor", never "installed". Free listings install without being in the library. A "choose-file" status asks for a fileId.
- `FabSignIn` line 431 (Write): opens a browser.
- Limits (from the header text): EULA must have been accepted once in the Fab tab; a download finishes later in the background, so a script must poll the content folder.
- Other route: the Fab window in the editor (`FabBrowser.cpp`), plus drag and drop.
So a scripted search and install exists in 5.9, through the editor toolset (MCP), as long as the editor runs, the toolset plugin is enabled and the owner is signed in. Python can not call it directly (not verified; may be reachable via Toolset registry). Whether the toolset is on by default: not checked.

Where files land (from `Fab/Source/Fab/Private/Workflows/`):
- `GenericImportWorkflow.cpp:224` and `GenericDragDropWorkflow.cpp:31`: `ImportLocation = "/Game/Fab" / AssetImportFolder` (glb, gltf, fbx, converted files, imported by Interchange into a folder named from the title).
- `MetaHumanImportWorkflow.cpp:60`: `/Game/Fab/MetaHuman`.
- unreal-engine asset packs (`PackImportWorkflow.cpp`): content packs add to the project content; the exact folder was not read. Megascans packs normally land under `/Game/Fab/Megascans/...` (from memory, not verified). Code plugins go to the project `Plugins/` folder.
- On disk the git-ignore lines would be: `Content/Fab/` and, for code plugins, the named folder under `Plugins/`. Check the folder after the first install; the pack folder is the unverified part.
- A script finds new assets with `unreal.EditorAssetLibrary.list_assets("/Game/Fab", recursive=True)` and asset registry tags (standard API; not tested here).

What a Megascans tree, plant, rock and surface look like in 5.9: NOT verified (no Megascans asset was opened and none is on this PC). The 8 km guide says Megascans foliage is used with a foliage material that has a distance-based opacity switch that breaks the leaf mask (keep it off), and Nanite shape preservation None for grass and Voxelize for bushes and trees (step 6). Sizes on disk, LOD count and wind setup: not verified. First step after the first download: list the folder and read mesh settings with Python.

## Step 3. Species where (US sites)
Opened (partly):
- TreeMap 2016: USFS Research Data Archive RDS-2021-0074, DOI 10.2737/RDS-2021-0074, 30 m, tree-level model of CONUS forest (per search results; the page itself not read). Attribute downloads via the TreeMap Raster Data Gateway (`data.fs.usda.gov/geodata/rastergateway/treemap`). License not found.
- LANDFIRE EVT: v1.4.0, 30 m, 2016 base (Earth Engine page, snippet). Public domain per a secondary page. LFPS (`lfps.usgs.gov/arcgis/rest/services/LandfireProductService/GPServer`) opened: an async geoprocessing service, area of interest in, multi-band GeoTIFF out; page lists Login and Get Token links; whether it needs an account is NOT stated. Contact is the LANDFIRE help desk.
- NLCD: `https://www.mrlc.gov/data-services-page` opened: Annual NLCD 1985 to 2025 (released 2026-06-10) and tree canopy cover (30 m) as WMS; WCS path example `/geoserver/mrlc_Land-Cover-Native_conus_year_data/wcs?`. Bounding-box parameters, accounts and license not on that page.
Reduction to 6 biomes (my proposal, not from a source): NLCD classes 41 deciduous, 42 evergreen, 43 mixed -> broadleaf / conifer (43 split by EVT); 52 shrub -> shrub; 71 grass, 81 pasture, 82 crops -> grass; 31 barren -> bare rock; 90 woody wetlands and 95 herbaceous wetlands -> wetland. EVT adds the species group inside forest (for example spruce-fir vs oak-hickory), which picks the mesh set. NLCD class codes from memory, not opened.
Missing: exact small-box fetch commands for all three. Next pass needs the LFPS user guide and the MRLC WCS capabilities.

## Step 4. Grass and small scatter
Not compared in this pass (Skills folder only listed). Facts:
- `Engine/Plugins/PCG/Skills/` has SKILL.md plus runtime-generation-setup (landscape, meshterrain), runtime-generation-validation, performance, debug-inspection, manual-edit, runtime-generation/low-end-devices. The index says offline authoring recipes are not covered; do not convert an offline setup to runtime. Verifying runtime in editor is possible without PIE.
- Epic guide (step 6): runtime tier 64 m cells within 128 m, cull about 70 m, no collision, no distance fields, no HLOD; baked tier per World Partition cell via `PCGWorldPartitionBuilder` with `-IterativeCellSize=51200`. Landscape cache must be "Serialize Only At Cook" or runtime grass is empty in PIE; enable "Treat Editor Viewport As Generation Source".
- PCGBiomeSample has a `_RuntimeGrass` graph to copy.
- Landscape Grass Types: not read. Likely simpler (one asset per grass type and a Landscape Grass Output node) but the guide chose PCG for control. Which a script can set up and rough cost: not verified.

## Step 5. Water
Opened:
- `Engine/Plugins/Experimental/Water/Source/Runtime/Public/`: `WaterBodyLakeActor.h` (class `AWaterBodyLake`, line 33), `WaterBodyRiverActor.h`, `WaterBodyOceanActor.h`, `WaterBodyCustomActor.h`, `WaterBodyIslandActor.h`, `WaterSplineComponent.h`, `WaterBodyComponent.h`.
- `WaterBodyComponent.h:201` `GetWaterSpline()`; `WaterBodyComponent.h:127` `UpdateAll`; `WaterSplineComponent.h:59` has one BlueprintCallable "Synchronize And Broadcast Data Change". Lake and river are actors with a spline: a script can spawn the actor, then fill the spline points. Whether spline editing is reachable from Python (spline component point functions are generally callable) is likely but not tested.
- Lakes and rivers also need landscape carving through a water brush; this part not read. Plugin is Experimental.
Cheap fallback: a flat translucent plane (engine water material or simple blue-green material) at lake level from the polygon, with the landscape heightmap already carved from the elevation data. Not tested.

## Step 6. Epic guide "An 8 km Open World from Survey Data"
Routes tried: (1) page itself via WebFetch: only the title returned. (2) Wayback `web.archive.org`: fetch tool refused the host. (3) text proxy `r.jina.ai/<url>`: worked, full body. The proxy only gets the public URL; no personal data sent. Body summary (as returned by the fetch tool's summarizer, so numbers are the tool's reading; confirm key ones against the page):

Paint layers: 8 layers Meadow, ForestFloor, Rock, Scree, Snow, Wetland, RiverGravel, Soil, from survey data and terrain rules. Terrain fields from the heightmap: slope, northness, topographic position at several radii, wetness from flow accumulation. Per-layer alpha = max(data evidence, terrain rule). Stack top-down so weights sum to 1, Meadow takes the rest. Drop weights under about 1 percent, renormalize, quantize with largest remainder so every pixel sums to exactly 255. Warp vector outlines with shared noise (a few meters, 6 to 48 m wavelength), blur, smoothstep. Check against aerial imagery.

Import: 8129 = 32 components x 254 quads + 1 at 1 m per quad. Import the whole heightmap in one pass then split into proxies. Z scale formula `z_cm = LandscapeZ + (h - 32768) * ZScale / 128`; ZScale 331.06 for a 1695 m range. Advanced Weight Blending on layer infos. Rebuild material instances before saving. Layer import crops rather than scales, so resample masks to the landscape size first. Working set about 2 km regions; headless runs for paint and build.

PCG ecosystem: paint as probability: attribute noise per point, keep the point if layer weight >= noise. Slope filter, spatial-noise clumps, self-pruning. Jitter about 0.5 m. Groups: low carpet, meadow grasses, clover, flower drifts, dry clumps, forest-floor ferns and twigs, wetland sedge, scree pebbles. Runtime tier and baked tier as in step 4. Edge fade: list each mesh several times with cull bands 45, 55, 65, 75 m splitting the weight. Nanite shape preservation None for grass and flowers, Voxelize for bushes and trees. Megascans foliage: keep the distance-based opacity switch off. Grass glow fix: translucency tint about (0.20, 0.32, 0.07).

## Verified by opening
- `MaterialEditingLibrary.h` (function names and lines above, from a grep of the header).
- `FabToolset.h` (head and lines 300 to end, plus AICallable grep), `Fab.uplugin` (head).
- Folder listings: PCG/Skills, ProceduralVegetationEditor Content, PCGBiomeSample Content, Engine Content for landscape materials, Water Public headers, Fab Workflows grep.
- `PCG/Skills/SKILL.md` (head).
- Web: Epic guide through the text proxy; fab.com/eula; fab.com/o/ai-info; polyhaven.com/license; docs.ambientcg.com/license; ambientcg list page; tutkit.com article; LFPS GPServer page; mrlc.gov data-services page.

## Not verified
- Any Megascans asset format, Nanite flag, LOD, wind setup, size on disk, the install folder of unreal-engine packs.
- The Fab EULA clauses on generative AI, ML training, synthetic data (the page I could read has none; the full text was not reachable).
- cgchannel, 80.lv, digitalproduction pages (search snippets only); "permanent" is press wording.
- Poly Haven asset categories. LANDFIRE account need and small-box fetch; TreeMap license; NLCD bounding box call and license; NLCD class codes.
- Landscape layer blend internals, slope-driven rock, RVT, landscape tessellation status in 5.9.
- Step 4 comparison (Landscape Grass Types vs PCG runtime grass) and costs.
- Whether Python can call the Fab toolset, and whether the toolset plugin is on by default.
- Water brush and landscape carving; spline edit from Python.
- All budgets and counts in "First-version numbers" are estimates, not measured.
