---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Procedural Vegetation Editor (PVE) and wind in UE 5.9: scripting, variants, placement

> [!note] Orchestrator review, 2026-11-27
> - Asked for after the owner's note of 2026-11-27 (D-013): the control that the PCG framework gives is liked, and so are new engine features that act on what it places, such as wind. A PVE graph is itself a PCG graph, so this note covers both.
> - Not checked by the orchestrator. The finding that shapes the design: wind in 5.9 only moves skinned instances, so wind decides the tree route. Trees that sway are PVE skeletal meshes placed by PCG's Skinned Mesh Spawner. Static tree meshes get no wind from this system.
> - Superseded on 2026-11-29: a script sets the Grower's seed, height and girth through `unreal.ToolsetLibrary.set_object_properties` ([[v1 pve variety]]), so section 3's Python problem and recipe line 3 no longer hold. How to grow natural trees: [[PVE Craft]].
> - The biggest unknown is whether a script can set a tree's height or seed at all. The experiment in section 6 answers it and is queued on the [[Board]].


Paths are engine-relative (Engine\Plugins\Experimental\...). PVE = ProceduralVegetationEditor. DW = DynamicWind. Read from source only; nothing was run.

## First-version recipe (8 lines)
1. Do NOT generate one tree per row. Grow a small library: 2 groups x 3 height bands x 3 seeds = 18 skeletal meshes (about 40 total with a shrub group), once, offline.
2. Python route (verified to exist): create_graph(name, folder, source_sample) -> execute_graph -> export_with_settings(... SKELETAL_MESH, WindSettings, save=True). Poll the async results from a ticker.
3. Seed, height and age are NOT reachable from Python as far as the source shows (FPVGrowerParams is not a Python type). Make the height-band variants by hand in the PVE editor once (PlantTargetLength 8, 14, 22 m), or add a Scale node (settings class is Python-visible), or ask for a small C++ shim. Decide this first.
4. Export each as Skeletal Mesh + Nanite foliage + a DynamicWind WindSettings asset (DefaultTreeWindSettings for trees, Sapling for under 5 m).
5. PCG: table -> points with attributes (mesh path, scale = height / variant_height, yaw random) -> Skinned Mesh Spawner (the node Wind_Example_PCG uses).
6. Wind: one world subsystem call, UDynamicWindSubsystem.UpdateWindParameters(direction, speed in m/s, amplitude). Same vector can feed the drone sim. Default is 5 m/s along +X.
7. Cost is bounded by design: 8 shared yaw slices for all trees, per-tree simulation only for 256 (max 16384) force-touched instances. Needs SM6.
8. Smallest experiment: see section 6. Biggest unknown: step 3 (can a script change grower height at all).

## 1. What PVE is in 5.9
- Plugin: ProceduralVegetationEditor.uplugin:1-60. Experimental (line "IsExperimentalVersion": true), off by default, Win64/Linux/Mac only. Modules ProceduralVegetation (Runtime) and ProceduralVegetationEditor (Editor). Hard dependencies: Dataflow, GeometryScripting, PCG, DynamicWind.
- Asset class: UProceduralVegetation, "Asset type for procedural plant generation", holds one UProceduralVegetationGraph (Source/ProceduralVegetation/Public/ProceduralVegetation.h:56-70). Python type (meta PythonType, line 60). The graph is a PCG graph subclass ("A PVE graph is a PCG graph", ProceduralVegetationEditorSubsystem.h:96-98).
- Nodes are PCG settings classes under Source/ProceduralVegetation/Private/Nodes: Grower (PVGrowerSettings.h), Foliage Palette/Distributor, Graft Palette/Distributor, Gravity, Scale, Carve, Simplify, Bone Reduction, Mesh Builder, Trunk Texture Setup, Subgraph, Export, Import from Mesh/Image, Save Grower Preset, Seed Generator, Point Scatter and more (directory listing). Node type names come from ListNodeTypes() (header 150-151); example "ProceduralVegetationGrower".
- Preset loader node is DEPRECATED and "produces no output" (Nodes/PVPresetLoaderSettings.h:9). Presets now are UProceduralVegetationGrowerPreset assigned to the Grower node's Preset slot, which "copies its grower parameters into Settings" (PVGrowerSettings.h:50-51). The shipped samples are whole PVE assets that can be copied (header 122-123).
- Output: Export node, params FPVExportParams (Public/Params/PVExportParams.h:44-73). Output class is USkeletalMesh (default, line 58) or UStaticMesh (PVExportParams.cpp:10-13).
  - Skeletal: "includes bones for wind sway" (h:57 tooltip), writes a USkeleton too (`<name>_Skeleton`, h:96-99; test_pve_export.py:404-407), optional physics asset `<name>_Physics` (h:106-109).
  - Static: "no wind animation support" (h:57).
  - Nanite: bCreateNaniteFoliage default true (h:60-61) = foliage kept as Nanite Assembly parts; Voxelize shape preservation default (h:63). Nanite is used when the default RHI supports it (Subsystem.h:283-288).
  - Collision: static = bool bCollision (h:66-67); skeletal = None / TrunkOnly / AllGenerations (enum at h:30-41, property h:69-70). Default None.
  - Wind: UPVWindSettings data asset (Public/PVWindSettings.h:9-20) holding DW simulation groups; "Required for wind sway" (h:72).

## 2. Scripting (all verified by reading the headers and both tests)
Entry: `unreal.get_editor_subsystem(unreal.ProceduralVegetationEditorSubsystem)` (Subsystem.h:95; test_pve_execution.py:19-20). Every call below is `meta=(AICallable, PythonCallable)` in Public/ProceduralVegetationEditorSubsystem.h:
- create_graph(name, path="/Game/PVE", source=None) -> graph: line 130-131. With source = a PVE asset it copies it. A copy keeps the sample's Export settings, which point into engine content, so reset them.
- get_graph(asset): 141-142. list_assets(folder, name_contains): 182-185, samples live under "/ProceduralVegetationEditor". list_data_assets (presets, growth data, plant profiles): 167-171. list_node_types 150-151, describe_node 154-155, get_node_schema 217-218, suggest_pin_connections 225-226.
- add_node(graph, type_name, node_name, title, comment, x, y) -> result with .node: 200-208.
- execute_graph(graph_or_asset) -> async result (.is_complete, .error, .value.succeeded, .value.messages): 248-249. cancel_execution 258-259. get_execution_state (is_running, has_result, is_out_of_date) 268-269.
- get_export_settings(graph, node_name="") -> list of {node_name, settings}: 279-280. Settings are FPVExportParams, a Python type: set mesh_name, content_browser_folder (unreal.DirectoryPath), replace_policy, export_mesh_type, create_nanite_foliage, nanite_shape_preservation, collision_generation, wind_settings via set_editor_property (test_pve_export.py:175-192, 51-61, 102-112).
- get_export_support(): 289-290 (nanite_supported, nanite_foliage_supported, nanite_voxels_supported).
- export(graph, node="", save=False, overwrite=False): 321-322. export_with_settings(graph, node, settings, save, overwrite): 335-336. get_export_state 345-346. cancel_export 357-358.
- Connect pins: no subsystem call; use the PCG graph's own add_edge (test_pve_export.py:64-79).
- Create asset without a dialog: AssetTools.create_asset with class path /Script/ProceduralVegetation.ProceduralVegetation and factory /Script/ProceduralVegetationEditor.ProceduralVegetationFactory (pve_test_utils.py:19-20, 32-49).

Minimal script shape (from test_pve_export.py:90-99, 354-498; not run):
```
s = unreal.get_editor_subsystem(unreal.ProceduralVegetationEditorSubsystem)
src = unreal.load_asset(s.list_assets("/ProceduralVegetationEditor", "Spruce")[0])   # pick by name
g = s.create_graph("PVE_Spruce_14m", "/Game/Trees", src)
node = s.get_export_settings(g)[0].node_name
cfg = s.get_export_settings(g, node)[0].settings.copy()
cfg.set_editor_property("content_browser_folder", unreal.DirectoryPath(path="/Game/Trees"))
cfg.set_editor_property("mesh_name", "SM_Spruce_14m_s1")
cfg.set_editor_property("export_mesh_type", unreal.PVExportMeshType.SKELETAL_MESH)
r1 = s.execute_graph(g)            # async; wait until r1.is_complete
r2 = s.export_with_settings(g, node, cfg, save=True, overwrite_existing=True)   # async
```
Gotchas from the tests:
- Both calls return immediately. The tests wait on a ticker: unreal.register_slate_post_tick_callback / register_ticker_callback, checking result.is_complete (test_pve_execution.py:117-161, test_pve_export.py:468-498). Do not busy-loop on the game thread. Cannot be confirmed whether a plain loop deadlocks; do not try.
- Only one execution and one export per graph at a time ("is already executing/exporting").
- Export fails unless the graph was executed and not edited since ("Call ExecuteGraph first", "changed after its latest execution", test_pve_export.py:329-335, 439).
- Destination in engine content or an engine plugin is refused (test_pve_export.py:296-301). Use /Game/....
- Without save=True the assets stay dirty in memory. With save, "part meshes" for Nanite foliage placed inside PVE's own content are NOT saved and the saved mesh "breaks once the editor restarts" (Subsystem.h:305-308; test_pve_export.py:413-419). Copies of samples are the trap: their foliage meshes live in the plugin content.
- Known bug noted in the test: the first sample "currently hits an ensure in the PVE bone builder", so the test uses samples[1] (test_pve_export.py:90-99). Pick samples by name and check.
- Timing: execution timeout in the test is 60 s (test_pve_execution.py:14) for the end-to-end case on an EMPTY graph. Export timeout 300 s per step; comment: "A skeletal export with saving took 100 seconds in one frame on a fast machine" (test_pve_export.py:18-19). "The editor is busy while a node is exported, which can take minutes for large plants with Nanite" (Subsystem.h:296-297). Budget about 2 min per skeletal variant.
- Renderer: the Nanite checks depend on the editor's RHI. The test says run with -dx12 for the Nanite case and -dx11 for the non-Nanite case because support is "fixed when the editor starts" (test_pve_export.py:115-121). So the editor must run with a real RHI; headless/null-RHI is not covered by the tests. Not verified.
- Nanite and Python-visible fields: `get_editor_property("nanite_settings").get_editor_property("nanite_assembly_data")` is used by the tests but "the assembly's nodes aren't readable from Python in this branch" (test_pve_export.py:128).

## 3. Height and shape parameters, and a variant plan
- Height: FPVTrunkGrowthParams.PlantTargetLength, meters, default 5.0, UIMax 15, ClampMin 0.001, no ClampMax (Private/DataTypes/PVGrowerParams.h:322-323). Tooltip: "Target height for the main trunk in meters". It is a target, so actual height varies with gravity, light and senescence. BranchTargetLength (326), SegmentLength 0.25 (329), MaxGeneration 25 (316-317).
- Age: GrowerParams.GrowthCycles (PVGrowerParams.h:584-585, default 1), loop at Implementations/PVGrower.cpp:595. Cycles drive girth (IncrementalRadius 0.0033 m/cycle, line 320) and branching depth.
- Seed: GrowerParams.RandomSeed default 7023 (h:587-588): same seed + same settings = identical plant.
- Shape: Phyllotaxy (lines 590-603, whorled for spruce/pine, spiral for broadleaf), Bifurcation 629-633, Phototropism 608-618, Gravity 620-621, Auxin ApicalDominance (high = single leader, conifers; line 19-20), Foliage params 76-103, Foliage Palette/Distributor nodes. Presets (Spruce_01/02, Pine_01, Leaf_Tree_01..04, Sapling_01, Shrub_01, Tropical_01) are binary: their values were NOT read.
- Whole-plant scale: UPVScaleSettings.Scale, uniform, clamp 0.01-100, PCG_Overridable, "affects both geometry and the underlying skeleton scale attribute" (Nodes/PVScaleSettings.h:31-32). Class is UCLASS(BlueprintType).
- PYTHON PROBLEM: FPVGrowerParams is a plain `USTRUCT()` (PVGrowerParams.h:572) with EditAnywhere-only fields and mostly `PCG_NotOverridable`. The Python generator exports a struct only if BlueprintType/PythonType or it has BlueprintVisible fields (Plugins\Experimental\PythonScriptPlugin\Source\PythonScriptPlugin\Private\PyGenUtil.cpp:2016-2050, 2385-2400). The PVE types that were made Python-visible all carry meta=PythonType (grep: PVExportParams.h:43, EditorTypes.h). So `set_editor_property("grower_params", ...)` very likely fails. Not run, so "likely".
- Options, my pick first: (a) hand-build height bands once in the PVE editor, script only the export (zero API risk); (b) a Scale node after the Grower, edited from Python (Python-visible class; float) and switched per variant; (c) a tiny editor C++ plugin that sets PlantTargetLength/RandomSeed (needs a build, so the owner's call); (d) PCG graph tools mentioned in the subsystem header (96-98) might edit node settings: not verified.
- Map data height to a variant: choose band by nearest, then scale the instance by h / h_band in PCG (Transform Points / scale attribute). Keep |scale - 1| under about 0.25 so proportions and wind frequencies stay plausible (my number, not from the source).
- Variant plan (my proposal): conifer bands 6, 12, 20 m; broadleaf bands 6, 12, 20 m; 3 seeds each = 18. Add a shrub/sapling group (2 m, 1 seed x 3) if the tables carry them. For drone flights at 2-120 m, trees under 5 m barely read, so 3 bands is enough. Total about 20-25 meshes, 2 min each = under 1 hour once.

## 4. Wind
- Mechanism: the DynamicWind plugin (Plugins\Experimental\DynamicWind\DynamicWind.uplugin:5-9: "Extremely experimental dynamic wind support for Nanite foliage", experimental, off by default). It animates UInstancedSkinnedMeshComponent instances on the GPU through a transform provider (Public/DynamicWindData.h:24-39, `IsGpuOnly` true, line 31). So wind needs skeletal PVE meshes spawned as skinned instances, not static meshes.
- World subsystem UDynamicWindSubsystem (Public/DynamicWindSubsystem.h:23-99), created only if DynamicWind.Enable (read-only cvar, default true, Private/DynamicWindSubsystem.cpp:20-24) and the world feature level is SM6 or higher (cpp:49-60). Hence the 8 GB GPU must run SM6/DX12.
- Direction and strength: `UpdateWindParameters(FDynamicWindParameters)` (h:46-47, BlueprintCallable). Fields (Public/DynamicWindParameters.h:24-77): WindDirection (default +X), WindSpeed (default 5, metres per second per the flutter ramp comments 48-52), WindAmplitude (1), flutter frequency band 0.5-12 Hz, flutter ramps from 3 to 20 m/s, optional WindTexture (gust field). No caller of UpdateWindParameters was found in Engine\Source or Engine\Plugins outside DW, so nothing sets it for you.
- Cvar overrides (Private/DynamicWindProvider.cpp:290-302, 336-349): DynamicWind.OverrideSpeed and DynamicWind.OverrideAmplitude (-1 = use parameters), slew limits SpeedRateOfChange 10 m/s per s, AmplitudeRateOfChange 0.5 per s. Scriptable from Python with unreal.SystemLibrary.execute_console_command. Slew limits mean a step change ramps over time.
- Localised wind: DynamicWindForceComponent (sphere, BlueprintSpawnableComponent; Public/DynamicWindForceComponent.h:20-24), bases Radial/Directional/Swirl/Cone (Params.h:141-149), strength in pascals ("~30 Pa walking person, ~100 Pa vehicle pass", Component.h:141 tooltip), radius in cm. Also RegisterForce/UpdateForce (Subsystem.h:50-55), push capsules (72-82), external velocity volumes (render-target volume textures, 90-99). A drone rotor wash could be a Cone/Radial force on the drone actor. Not tested.
- Per-species behaviour: UPVWindSettings.SimulationGroupData (stiffness, damping, influence, trunk group flag; PVWindSettings.h:18-19, DynamicWindSkeletalData.h:380-455). Shipped: DefaultTreeWindSettings, DefaultSaplingWindSettings, DefaultGroundScatterWindSettings (Content\SampleAssets\WindSettings). Their values are binary: only property names were read.
- Cost (source comments, not measured): wind is evaluated per skeleton in a shared pool. Instances share baked animation per 8 yaw slices of 45 degrees (Shaders\Shared\DynamicWindCommon.h:7); only instances touched by a force get a per-instance track, default budget 256 per skeletal mesh, hard cap 16384 (DynamicWindProvider.cpp:795; DynamicWindCommon.h:61). DynamicWind.Mode 0 = parametric, stateless, stylised; 1 = force-based (default) (Provider.cpp:359-364). Tracks demote after 3 s (line 683-689). Mode 0 is the cheapest, safest for 50,000 trees.
- Side effect to remember: instances share animation by yaw bin, so many trees with the same facing sway in step. Randomise yaw per instance.
- Drone physics: yes, one vector can drive both, but not automatically. Engine wind for physics is a separate system (AWindDirectionalSource exists, Engine\Source\Runtime\Engine\Classes\Engine\WindDirectionalSource.h; not read in depth). Recommended: keep ONE owner (a small Blueprint/C++ actor or a Python-set variable) and push its vector to UpdateWindParameters and to the drone sim. DW has no read-back getter except GetBlendedWindAmplitude (h:44-45).
- Python: UDynamicWindSubsystem is BlueprintType and the call is BlueprintCallable, so unreal Python should see it as a world-subsystem class; the struct is BlueprintType. How to fetch a world subsystem from Python in 5.9 was not checked. Runtime in a packaged sim needs Blueprint or C++ anyway, since Python is editor-only.

## 5. Placement at scale
- Route proven by the shipped example: Wind_Example_PCG. Binary, so only its name table was read. It contains: SurfaceSampler, WorldRayHitQuery, SelfPruning, DensityFilter, MatchAndSetAttributes, AddAttribute, TransformPoints, GetGenericGraphParameter and SkinnedMeshSpawner (Content\SampleAssets\PCG\Wind_Example_PCG.uasset). So it samples points, prunes overlaps, sets a mesh attribute per point, spawns with the Skinned Mesh Spawner.
- PCG node: UPCGSkinnedMeshSpawnerSettings (Plugins\PCG\Source\PCG\Public\Elements\PCGSkinnedMeshSpawner.h:22-54), selector reads a mesh attribute per point (MeshSelectors\PCGSkinnedMeshSelector.h:81-82) and takes a USkeletalMesh in its descriptor (PCGSkinnedMeshDescriptor.h:17). GPU spawn is disabled pending testing (h:35).
- Nanite assemblies interop (Plugins\Experimental\PCGInterops\PCGNaniteAssembliesInterop): the node "Nanite Assembly Static Mesh Builder" bakes input points into ONE static mesh asset ("[Experimental] Create a Static Mesh using Nanite assemblies", Private\Elements\PCGNaniteAssemblyStaticMeshBuilder.h:14-16). Useful to bake a forest tile, but static meshes have no wind. Not the route for wind.
- Limits: no measured numbers for 50,000 instances anywhere in the source. Wind-side cap is the force track budget above. Rendering-side Nanite skinned cost for 8 GB: Not verified.

## 6. Risks and the smallest experiment
Top 3 risks:
1. Python cannot change grower height/seed (FPVGrowerParams not a Python type). Mitigation: hand-made bands, Scale node, or a small C++ shim.
2. Experimental x2 stack (PVE + DynamicWind "extremely experimental"): the test file already mentions an ensure in the bone builder and unsaved part meshes that break after restart. Pin the engine build, keep generated meshes in git-lfs or a rebuild script.
3. Export is slow and blocks the editor (about 100 s per skeletal mesh in Epic's own note), and needs a real-RHI editor session with DX12/SM6.

Smallest experiment (about 1 hour, needs the one Unreal slot):
1. Enable plugins ProceduralVegetationEditor, DynamicWind, PCG, PythonScriptPlugin. Start with -dx12. Pass: get_export_support().nanite_foliage_supported is True.
2. Run the script above for ONE sample (e.g. a name containing "Spruce") to /Game/Trees, save=True, SKELETAL_MESH, wind_settings = DefaultTreeWindSettings. Pass: result.value.succeeded, a USkeletalMesh and a USkeleton at the created_assets paths, files on disk, no "part meshes that weren't saved" warning. Fail: any error string, or a dirty package.
3. Restart the editor, load the mesh. Pass: it still loads with Nanite assembly parts (len(nanite_assembly_data.parts) > 0). This is the risk named in Subsystem.h:305-308.
4. Spawn 1,000 instances with the Skinned Mesh Spawner into a flat map, random yaw and scale 0.8-1.2. Call UpdateWindParameters(direction (1,0,0), speed 8, amplitude 1). Pass: visible sway, stable frame time in -dx12 on the 8 GB GPU; then 50,000 and read GPU ms with stat gpu. Fail: no sway (check DynamicWind.Enable, SM6, WindSettings assigned) or frame time over budget (try DynamicWind.Mode 0).
5. In the same pass, try the Python parameter edit: add a Scale node via add_node and set Scale from Python, and try set_editor_property on the Grower node's grower_params. Record which works.

## Verified by opening
- ProceduralVegetationEditor.uplugin; Public/ProceduralVegetationEditorSubsystem.h (lines 1-400); Public/Params/PVExportParams.h; Public/PVWindSettings.h; Public/ProceduralVegetation.h; Private/DataTypes/PVGrowerParams.h (selected ranges); Private/Nodes/PVGrowerSettings.h, PVPresetLoaderSettings.h, PVScaleSettings.h; Private/Params/PVExportParams.cpp:10-13.
- Content\Python\pve_tests\pve_test_utils.py, test_pve_execution.py, test_pve_asset_access.py, test_pve_export.py in full.
- DynamicWind: uplugin, Config ini, Public/DynamicWindSubsystem.h, DynamicWindParameters.h, DynamicWindForceComponent.h, DynamicWindData.h, parts of Private/DynamicWindSubsystem.cpp, DynamicWindProvider.cpp (cvars), DynamicWindData.cpp (pool), DynamicWindCommon.h.
- PythonScriptPlugin PyGenUtil.cpp:2016-2090, 2166-2187, 2385-2420 (export rules).
- PCG PCGSkinnedMeshSpawner.h and PCGNaniteAssemblyStaticMeshBuilder.h headers.
- Name tables (readable strings only) of Wind_Example_PCG.uasset, Wind_TransformProvider.uasset and DefaultTreeWindSettings.uasset.

## Not verified
- Anything about binary asset contents: preset values, tree heights in the samples, wind group numbers, node graph of the sample PVE assets, how Wind_Example_PCG wires its nodes and which mesh it spawns. The sample assets say saved on 5.7 in their header, so they were resaved by an older engine.
- That Python really cannot set FPVGrowerParams (derived from PyGenUtil rules, not run).
- Whether a headless / -nullrhi editor can execute and export; timing on this PC; GPU cost of 50,000 skinned Nanite instances on 8 GB.
- How to fetch UDynamicWindSubsystem from Python; whether DW wind also reaches AWindDirectionalSource-driven physics; whether anything feeds UpdateWindParameters by default (none found in source, search covered Engine\Source and Engine\Plugins .cpp/.h).
- Skinned Mesh Spawner behaviour at 50,000 points; Nanite assembly interop with skinned instances.
