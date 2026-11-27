---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# UE 5.9 PCG: per-site data to scatter, scripted

> [!note] Orchestrator review, 2026-11-27
> - No corrections. Two things to prove before building on it: whether Load Data Table reads Position as world or local space, and the real cost of about 1 million instances on the 8 GB card.


Paths: P = D:\UnrealVersions\UE_5.9\Engine\Plugins. "PCG src" = P\PCG\Source\PCG\{Public,Private}. Read-only research, nothing was run.

## Recommended route (5 lines)
1. Hand-author ONE generic PCG graph asset once (committed, not rebuilt per site). Python only spawns the actor, sets graph params, triggers generation and waits.
2. Ground scatter: masks become Landscape layers. Graph = Get Landscape Data (layer weights) -> Surface Sampler -> per-class Filter Data By Attribute / Density Filter -> Static Mesh Spawner (Weighted). Fallback: Get Texture Data on the mask PNGs.
3. Trees: tree table (x, y, height_m) -> CSV -> DataTable asset -> Load Data Table (point mode) -> Attribute Maths Op writes $Scale -> mesh by height bin -> Static Mesh Spawner. Fallback: Python adds ISM instances directly (no PCG).
4. Trigger: Python via UPCGEditorSubsystem.ExecuteGraphInstance (returns an awaitable). UPCGComponent.Generate is NOT visible to Python (ScriptNoExport). Headless bake: WorldPartitionBuilderCommandlet with Builder=PCGWorldPartitionBuilder.
5. Bake offline into the level (partitioned, 256 m cells, ~64 cells for 2 km x 2 km), not runtime generation. Same Seed + same inputs should give the same points (not tested).

## Recipe (numbers are defaults read from source)
1. Plugins: PCG, PythonScriptPlugin (both already in the engine). PCGBiomeCore, PCGPythonInterop, PCGExternalDataInterop not needed.
2. Python step A: import each 8-bit mask as a Landscape paint layer (8 layers, one layer info each). Each weight reads back as a float 0..1 attribute named after the layer (PCG src Private\Data\PCGLandscapeData.cpp:724-735).
3. Python step B: tree CSV to DataTable with DataTableFunctionLibrary.FillDataTableFromCSVString (Engine\Source\Runtime\Engine\Classes\Kismet\DataTableFunctionLibrary.h:182-183). Row struct columns: Position (FVector), Height (float). Save the asset.
4. Graph, hand-authored once: Get Landscape Data (bGetLayerWeights true, bGetHeightOnly false, bUnbounded true) -> Surface Sampler (PointsPerSquaredMeter default 0.1, PointExtents 50 cm, Looseness 1.0). Per class: Filter Data By Attribute (layer >= 0.5) -> Self Pruning -> Transform Points (rotation 0..360, scale 0.8..1.2) -> Static Mesh Spawner (Weighted selector, 2-4 entries).
5. Trees branch: Load Data Table (OutputType Point, AttributeMapping Position -> $Position) -> Attribute Maths Op (OutputTarget $Scale, value Height / authored_mesh_height_m) -> Filter Data By Attribute x3 (height < 8, 8..16, > 16) -> one Static Mesh Spawner each, or one spawner with Mesh Selector By Attribute.
6. Component: bIsComponentPartitioned true, GenerationTrigger GenerateOnDemand, Seed fixed (default 42), PCGWorldActor PartitionGridSize 25600 (256 m). 2000 m / 256 m = 8 cells per side, 64 total (81 if the grid is offset).
7. Python trigger: sub = unreal.get_editor_subsystem(unreal.PCGEditorSubsystem); r = sub.execute_graph_instance(component); then `await r` on the editor asyncio loop, or poll r.is_complete. Check r.error and r.value (node messages).
8. Save level and partition actors. For a no-UI bake use the commandlet (step 5 below).
9. Verify: pcg.LogProfilingData 1 (Skills\performance\SKILL.md), count instances per cell, run twice with the same Seed and compare counts.

## Step 1. Input routes into a graph
(a) Landscape layer weights. Node "Get Landscape Data" = UPCGGetLandscapeSettings, PCG src Public\Elements\PCGTypedGetter.h:14, title :28. Props FPCGLandscapeDataProps at Public\Data\PCGLandscapeData.h:24-52: bGetHeightOnly, bGetLayerWeights (default true), bGetActorReference, bGetPhysicalMaterial, bGetComponentCoordinates, bSampleVirtualTextures (GPU only). bUnbounded default true (PCGTypedGetter.h, editor-only prop). Each layer becomes a float attribute with the layer name (PCGLandscapeData.cpp:724-735). Limits: reads the PCG Landscape cache, which needs a PCG World Actor (error text in the same function). Points exist only on landscape components overlapping the PCG bounds. Cleanest route: no UV mapping, georeferencing comes from the Landscape.
(b) Texture assets, two nodes.
  - "Get Texture Data" = UPCGTextureSamplerSettings, Public\Elements\PCGTextureSampler.h:15-30. Output is spatial texture data (UPCGTextureData) that Surface Sampler or Sample Texture then read.
  - "Sample Texture" = UPCGSampleTextureSettings, Public\Elements\PCGSampleTexture.h:25. Planar mapping (default) or explicit UV attribute (EPCGTextureMappingMethod, :14-18).
  World mapping, verified in Private\Elements\PCGTextureSampler.cpp:230-245 and Private\Data\PCGTextureData.cpp:596-601: the texture is a square from (-1,-1) to (1,1) in local space. Default (bUseAbsoluteTransform false): transform = Settings.Transform * component transform, scale multiplied by the component's local bounds extent. So the texture is STRETCHED over the PCG component bounds in XY. For fixed georeferenced placement set bUseAbsoluteTransform true and give Transform: translation = tile centre (cm), scale X/Y = half-size (cm).
  CPU readback limits (PCGTextureData.cpp:34-76, 1153-1190): the GPU copy is readable only if non-sRGB, one mip, PF_B8G8R8A8. Otherwise the editor makes a duplicate with TC_VectorDisplacementmap, no mips, sRGB off (editor only). So import masks with sRGB off, No Mipmaps, uncompressed. The builder requires rendering so GPU readback can act as fallback (PCGWorldPartitionBuilder.h:~165 comment).
  Texture arrays: "Get Texture Array Data" UPCGGetTexture2DArrayDataSettings, PCGGetTexture2DArrayData.h:17, slice via TextureArrayIndex (PCGTextureSampler.h:~62, editor only).
  Channel: ColorChannel default Alpha, bUseDensitySourceChannel default true (PCGTextureSampler.h:~76-80). Set channel R for an 8-bit gray mask.
(c) External point files. PCGExternalDataInterop reads ONLY Alembic (.abc): UPCGLoadAlembicSettings, P\PCGInterops\PCGExternalDataInterop\Source\PCGExternalDataInterop\Public\Elements\PCGLoadAlembicElement.h:21, FilePathFilter "*.abc" (:44). Editor-only (cpp:174 error "not support in non-editor builds"). No CSV, JSON, LAS or GeoTIFF reader found in PCG or PCGInterops. Base class UPCGExternalDataSettings has AttributeMapping (PCG src Public\Elements\IO\PCGExternalData.h:17-31). Plugin is beta, v0.2.
(d) Data tables and data assets. "Load Data Table" = UPCGLoadDataTableSettings (PCG src Public\Elements\IO\PCGDataTableElement.h:14). Output Point or Param (:42). One output point per row (Private\Elements\IO\PCGDataTableElement.cpp:95-100). Each row-struct field becomes an attribute of the same name; AttributeMapping maps a field to a point property such as $Position (cpp ~170-195). Unsupported field types are logged and skipped (cpp:155). Source must be a UDataTable asset (soft ref, async load, bSynchronousLoad option). Also "Data Table Row To Param Data" (Public\Elements\PCGDataTableRowToParamData.h:14). Whether Position is read as world or local space: not found, test it.
(e) PCGPythonInterop (v0.1, beta, editor-only): P\PCGInterops\PCGPythonInterop. Adds nodes "Execute Python Script" (UPCGExecutePythonScriptSettings, Source\PCGPythonInteropEditor\Public\Elements\PCGExecutePythonScript.h) and "Python Data Processor" (UPCGPythonDataProcessorSettings, PCGPythonDataProcessor.h:18), plus UPCGPythonDataBridge (Public\Helpers\PCGPythonDataBridge.h:21: GetInputCollection, SetOutputCollection, AddToCollection). It runs Python inside a graph (inline, attribute, or .py file). It does not trigger generation. Editor-only module, so unusable in cooked builds. Not needed if Python writes a DataTable first.
(f) PCG data assets. UPCGDataAsset (PCG src Public\PCGDataAsset.h:44) holds a saved data collection. Node "Load PCG Data Asset" = UPCGLoadDataAssetSettings (Public\Elements\IO\PCGLoadAssetElement.h:17). Created by exporter classes (PCGAssetExporterUtils.h:37) or UPCGEditorSubsystem.SaveDataAsAsset (PCGEditorSubsystem.h:384). No way found to build one from raw arrays in Python. Skip for v1.

## Step 2. Biome Core (Experimental, v0.2, IsExperimentalVersion true)
Source: P\Experimental\PCGBiomeCore\PCGBiomeCore.uplugin. The C++ module is empty (Source\PCGBiomeCore); everything is Blueprint, PCG graph and data assets in Content (129 files). I read names from a strings dump of the binary .uasset files, not from source, so details are inferred.
- Biome = actor: BP_PCGBiomeBaseActor with children BP_PCGBiomeVolume, BP_PCGBiomeSpline, BP_PCGBiomeTexture, plus exclusion volume/spline (Content\Blueprints). Component trigger is GenerateOnDemand.
- Definition = struct BiomeDefinition: BiomeName, BiomeColor (LinearColor), BiomePriority (Content\BiomeDefinitions\Setup\BiomeDefinition.uasset).
- Asset = struct BiomeAsset: Actor class, AssemblyOptions, AssetOptions (weight, ChildAssets), FilterOptions, MeshOptions, RunTimeOptions, Generator (Content\BiomeAssets\Setup\BiomeAsset.uasset). Runtime asset struct has Mesh + Weight (Content\Runtime\BiomeRuntimeAsset.uasset).
- Generator = struct with GeneratorGraph (PCG graph), GeneratorPriority, GeneratorGroups, spatial noise (BiomeGenerators\Setup\BiomeGenerator.uasset).
- What drives where a biome applies: (1) volume box, (2) spline, (3) texture: BP_PCGBiomeTexture has "Biome Texture" and "Biome Color Tolerance", it delimits the biome by matching the definition COLOR, with Blending Range/Density/Noise; (4) Landscape layers: PDA_LandscapeWeightmap_Layer has Layer_01..Layer_06 plus WeightmapFilter and WeightmapTolerance; S_LandscapeWeightmap_Layer has an attribute filter, default threshold 0.5, operator GreaterOrEqual.
- 8 classes each from a mask? Not directly. The texture route is color-keyed (one RGB-coded image, one biome per color), not 8 separate 8-bit masks. The landscape-weightmap generator holds 6 layer slots per data asset, so 8 classes need 2 assets. Each biome still needs BiomeAsset, Definition and actor authored as Blueprint assets; no C++ or Python authoring API found. Runtime ground scatter exists (Content\Runtime\GroundScatter, GPU HLSL, picks biome by BiomeID with distance weight; code comment "This can drop biomes").
- Verdict: do not use for v1. Experimental, binary-only configuration, no scripting surface found.

## Step 3. Trees from per-point attributes
- Scale from height: "Attribute Maths Op" (UPCGMetadataMathsSettings, PCG src Private\Elements\Metadata\PCGMetadataMathsOpElement.cpp:344). OutputTarget is FPCGAttributePropertyOutputSelector (Public\Elements\Metadata\PCGMetadataOpElementBase.h:191), which can target point properties; EPCGPointProperties includes Scale (Public\PCGPoint.h:24). So $Scale = Height / authored_mesh_height_m is graph-only. Whether a float can write straight into the vector $Scale without a Make Vector step: not checked.
- Transform Points (Public\Elements\PCGTransformPoints.h:41-84) only randomises between ScaleMin and ScaleMax. It cannot read an attribute. Do not use it for height.
- Static Mesh Spawner = UPCGStaticMeshSpawnerSettings (Public\Elements\PCGStaticMeshSpawner.h), selector field MeshSelectorType (:74). Selector classes in Public\MeshSelectors:
  - UPCGMeshSelectorWeighted: MeshEntries, each Mesh + Weight (int) + descriptor. Random by seed.
  - UPCGMeshSelectorByAttribute: AttributeName holds a mesh soft path (PCGMeshSelectorByAttribute.h:28).
  - UPCGMeshSelectorWeightedByCategory: category attribute + weights.
  - UPCGMeshSelectorPrimitiveData: GPU path, PrimitiveIndexAttribute (int row), MeshAttribute (PCGMeshSelectorPrimitiveData.h:33-45). Used in Epic's runtime grass recipe.
- Mesh by height bin: (1) Filter Data By Attribute (UPCGAttributeFilteringSettings, thresholds in PCGAttributeFilter.h:12-26) three times, one spawner each; or (2) Point Match And Set (UPCGPointMatchAndSetSettings, PCGPointMatchAndSet.h:18, classes in Public\MatchAndSet) to write a mesh-path attribute, then Mesh Selector By Attribute. Option 1 is easier to debug.

## Step 4. Scripted generation
Python entry points (headers read, not run):
- Good: UPCGEditorSubsystem (P\PCG\Source\PCGEditor\Internal\PCGEditorSubsystem.h:30). Functions tagged PythonCallable: CreateGraph :57, AddNode :257, UpdateNode :299 (JSON params), ConnectNodePins :356, SpawnGraphInstance :166 (spawns PCG Volume + graph, JSON param overrides), SetGraphInstanceParams :204, ExecuteGraphInstance :178, WaitForGraphInstance :186, GetExecutionSources :374, SaveDataAsAsset :384, SetGraphAutomaticRegenerationPaused :85. Doc at :171-177: "Schedules generation and returns immediately... Allow editor ticks... Completion includes generation post-processing. Error reports invalid input, scheduling failure, cancellation or abandonment. Value contains captured node messages."
- Result type UPCGExecuteGraphInstanceAsyncResult : UAsyncFunctionResult (PCG src ..\PCGEditor\Public\PCGEditorScriptingTypes.h:183). Base: Engine\Source\Runtime\AsyncFunctionResult\Public\AsyncFunctionResult\AsyncFunctionResult.h bIsComplete :57, OnCompleted :61, Error :70. Python gets __await__ on the editor asyncio loop (P\Experimental\PythonScriptPlugin\Content\Python\_async_function_result.py).
- Bad: UPCGComponent::Generate(bool) (PCGComponent.h:253) and GenerateLocal(bool) (:221) are BlueprintCallable but marked ScriptNoExport. PythonScriptPlugin drops those (PythonScriptPlugin\Source\PythonScriptPlugin\Private\PyGenUtil.cpp:2156). So component.generate() should not exist in Python. Cleanup/CleanupLocal (:232,:257), SetGraph (:194), GetGeneratedGraphOutput (:268) are exposed.
- Native-only, no UFUNCTION: UPCGSubsystem::ScheduleComponent (Public\Subsystems\PCGSubsystem.h:160) returns FPCGTaskId; no blocking wait API found. IsGenerating (PCGComponent.h:416) not exposed.
- Delegates: OnPCGGraphGeneratedExternal is BlueprintAssignable (PCGComponent.h:392-393), also Started/Cancelled/Cleaned. PostGenerateFunctionNames (:410) calls owner functions after generation.
- Blueprint only: UPCGGenerateGraphAsync (Public\Helpers\PCGBlueprintHelpers.h:30-47) for standalone graphs, BlueprintInternalUseOnly.

Modes (EPCGComponentGenerationTrigger, PCGComponent.h:77-82): GenerateOnLoad, GenerateOnDemand, GenerateAtRuntime.
- Partitioned (bIsComponentPartitioned, :323): splits into local components per PCGWorldActor grid cell (default 25600 cm, PCGWorldActor.h:59). Output lives in APCGPartitionActor actors (one file per actor under World Partition).
- Hierarchical generation (UPCGGraph::bUseHierarchicalGeneration, PCGGraph.h:754; HiGenGridSize default Grid256, :757). Node grid sizes 400 cm to 204800 cm plus Unbounded (PCGCommon.h:533-542). Use for large-area plus fine-detail layers. Not needed here: one density, 64 cells.
- Runtime generation (GenerateAtRuntime, generation sources and radii, PCGComponent.h:~333-340): generates around a viewer, transient, not saved. Epic's skills say set GenerateAtRuntime before assigning the graph (Skills\runtime-generation-setup\SKILL.md); pcg.FrameTime default 5 ms, editor 15 ms (Skills\performance\SKILL.md).
Which fits 2 km x 2 km, ~1M instances, 8 GB GPU: offline partitioned bake (GenerateOnDemand, Normal editing mode, saved ISM per 256 m cell per mesh, with end-cull distance). Output is saved and identical each run, no per-frame PCG cost, no viewer needed. Runtime generation is the fallback if draw cost is too high. NOT measured: 1M instances on 8 GB. My rough estimate: 1M x ~64 B = ~64 MB instance data; draw cost, not memory, is the real limit, so use LODs/Nanite and cull distances.
What is saved: partition actors and the level; Normal mode dirties them (PCGCommon.h:596-601 EPCGEditorDirtyMode). Preview and LoadAsPreview do not save output. Runtime-generated output is not saved.
Same seed, same result: UPCGComponent::Seed default 42 (PCGComponent.h:314). Surface Sampler seeds each cell from the context seed plus grid cell indices (PCG src Private\Elements\PCGSurfaceSampler.cpp:56,281), so points are stable across partition layout. Graph and inputs must also be unchanged. Async/GPU ordering not tested; not run twice.

## Step 5. Headless
Yes, a commandlet builder exists: UPCGWorldPartitionBuilder, P\PCG\Source\PCGEditor\Private\WorldPartitionBuilder\PCGWorldPartitionBuilder.h:126-137 (usage in the doc comment):
`UnrealEditor-Cmd.exe <Project> <Map> -Unattended -AllowCommandletRendering -run=WorldPartitionBuilderCommandlet -Builder=PCGWorldPartitionBuilder -AllowSoftwareRendering -AssetGatherAll=true`
Switches: -PCGBuilderSettings=/Game/..., -IncludeGraphNames=A;B, -IncludeActorIDs=..., -GenerateComponentEditingModeLoadAsPreview (default true), -GenerateComponentEditingModeNormal (default FALSE), -GenerateComponentEditingModePreview, -OneComponentAtATime, -IterativeCellLoading, -IterativeCellSize=25600, -IgnoreGenerationErrors, -SCCProvider.
- Trap: a new component has SerializedEditingMode Normal (PCGComponent.h:636) but the builder collects only LoadAsPreview by default (builder.h:56-63; filter at PCGWorldPartitionBuilder.cpp:2255-2257). Pass -GenerateComponentEditingModeNormal or it logs "No components found to generate".
- It waits: ticks the world (FakeEngineTick, cpp:1260-1264) and WaitOnGraphExecutor (cpp:746), then saves dirty packages. Creates missing partition actors (cpp:721-727). Needs an existing saved map with PCG actors. Accepts non-partitioned worlds (CanProcessNonPartitionedWorlds true).
- RequiresCommandletRendering() true (builder.h): a GPU must be present.
- The Python route (step 4) works headless only with a ticking editor; which Python host ticks enough for the awaitable: not tested.
- Suggested split: Python builds the level, spawns the PCG volume/component, sets params, saves the map; then the builder commandlet bakes and saves.

## Step 6. Recommendation with fallbacks
(i) Ground scatter by class: Landscape layers + Get Landscape Data + Surface Sampler + per-class filter + Weighted Static Mesh Spawner. Why: georeferencing is free, the 8 masks map 1:1 to layers, no CPU-readback traps. Fallback A: Get Texture Data on mask PNGs (sRGB off, no mips, bUseAbsoluteTransform with tile centre and half-size) + Surface Sampler + Density Filter. Fallback B: Biome Core landscape-weightmap generators (experimental, 6 layers per asset). Cheap side option for dense low grass: Landscape Grass Types (not researched here).
(ii) Trees from canopy height: Python writes CSV -> DataTable, Load Data Table -> Attribute Maths Op ($Scale) -> height-bin filter -> Static Mesh Spawner. Why: the only core point-file route that is not Alembic; stays in PCG. Fallback 1: Python adds ISM/HISM instances directly (outside PCG, deterministic). Fallback 2: Alembic via Load Alembic (editor-only, needs a point-cloud .abc writer).

## Verified by opening
Skills\SKILL.md, runtime-generation-setup (+landscape), performance; PCGSampleTexture.h; PCGTextureSampler.h/.cpp:215-250; PCGTextureData.h/.cpp (mapping, readback); PCGTypedGetter.h; PCGLandscapeData.h/.cpp:715-745; PCGDataTableElement.h/.cpp:60-260; PCGExternalData.h; PCGLoadAssetElement.h; PCGLoadAlembicElement.h; PCGPythonInterop headers; PCGStaticMeshSpawner.h; MeshSelectors headers; PCGComponent.h (API, delegates, Seed, triggers); PCGSubsystem.h (no UFUNCTIONs); PCGEditorSubsystem.h; PCGEditorScriptingTypes.h:183; AsyncFunctionResult.h; PyGenUtil.cpp:2156; _async_function_result.py; PCGWorldPartitionBuilder.h and .cpp (RunEntireWorld, CollectComponentsToGenerate); PCGWorldActor.h; PCGGraph.h hi-gen props; PCGCommon.h enums; PCGSurfaceSampler.cpp seed lines; DataTableFunctionLibrary.h.

## Not verified
- Nothing was run: no Python call, graph, or commandlet. unreal.PCGEditorSubsystem as a Python name is inferred from headers (UCLASS with PythonCallable functions).
- Biome Core internals come from a strings dump of binary .uasset files.
- Whether Load Data Table Position is read as world or local space.
- Whether Attribute Maths Op can write a float into $Scale directly.
- Whether Get Landscape Data works inside the builder commandlet (cache needs a PCG World Actor).
- Creating Landscape paint layers from masks in Python (out of scope here).
- GPU spawner path for offline bake; 1M-instance cost on 8 GB.
- Determinism across two real runs; ExecuteGraphInstance on a partitioned original component.
- Web docs and forums not consulted; all findings are from engine source.
