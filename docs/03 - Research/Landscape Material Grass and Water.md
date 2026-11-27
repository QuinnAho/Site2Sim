---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Landscape material, grass and water from scripts (UE 5.9.0)

> [!note] Orchestrator review, 2026-11-27
> - Not checked by the orchestrator. It closes the gaps left in [[Landscape Look]]: how layers blend, grass, water and scatter collision.
> - Every Python name in it is inferred from the C++ name. The first material lane starts by listing the real names.


Read from engine source. All paths are engine-relative. Nothing was run in the editor.

## First-version recipe (8 lines)
1. Material: one Material with a LandscapeLayerBlend node, 8 layers, all `LB_WeightBlend`. Textures use `Shared: Wrap` samplers so the sampler count stays under 16.
2. Layer infos: create 8 LandscapeLayerInfoObject assets and call `set_blend_method(PREMULTIPLIED_ALPHA_BLENDING)` (the UI calls it "Advanced Weight Blending") on all of them. Keep `BlendGroup` the same (empty default) so they blend against each other.
3. Texture budget: 8 layers x (albedo + normal-or-ORM) packed, tiled by LayerCoords. Roughly 1 to 2 samples per layer on a shared sampler. Skip height blend and skip RVT in v1.
4. Weight masks stay baked in Python. Every pixel sums to 255 over the 8 layers.
5. Grass, v1: Landscape Grass Type. One asset, 1 to 3 varieties, `GrassDensity` 10 to 40 per 10 m2, `EndCullDistance` 3000 to 6000. Hook it to a Grass Output node fed by the grass layer's LayerSample.
6. Grass, v2 (only if the 8 GB GPU budget allows): PCG runtime grass per Epic's recipe: ~128 m cells, 10 candidates/m2, `pcg.FrameTime` 1 ms, `EndCullDistance` 12800 cm.
7. Water: cheapest first. A plane static mesh with a simple translucent or opaque water material at the lake level, with `bAffectsLandscape` irrelevant. Water plugin (AWaterBodyLake/River) only after v1, with `bAffectsLandscape = false` so it does not fight the baked heightmap.
8. Scatter collision: off per descriptor (`BodyInstance` collision NoCollision, `bUseDefaultCollision` false) for grass and small plants. On for trees and rocks only.

3 biggest risks: (a) weights not summing to 255 or layer infos not set to Advanced Weight Blending gives black or banded paint; (b) 8 layers x several textures hit the 16 sampler cap on SM5; (c) Water plugin is experimental and its landscape brush edits terrain through edit layers, which can undo the baked heights.

---

## Step 1. Layer blending

### Weight-blended vs not
- Layer Blend node: `UMaterialExpressionLandscapeLayerBlend`, `Engine/Source/Runtime/Landscape/Classes/Materials/MaterialExpressionLandscapeLayerBlend.h:64`. Layer array `Layers` at `:68-69`.
- Entry struct `FLayerBlendInput` at `:27-61`. Fields: `LayerName` (:32), `BlendType` (:35), `LayerInput` (:38, no Edit flag), `HeightInput` (:41, no Edit flag), `PreviewWeight` (:44), `ConstLayerInput` (FVector, :48), `ConstHeightInput` (float, :52).
- Blend type enum `ELandscapeLayerBlendType` at `:19-24`: `LB_WeightBlend`, `LB_AlphaBlend`, `LB_HeightBlend`.
  - WeightBlend: layers share one budget. Compile normalizes only when the sum is above 1 (so weights can grow from 0 to 1 smoothly). Legacy behaviour is behind `landscape.UseLegacyLayerBlendMaterialExpressionBehavior`, default false (`.../Private/Materials/MaterialExpressionLandscapeLayerBlend.cpp:26-35`).
  - AlphaBlend: the layer is applied on its own, not taken out of the shared budget. Use it for layers that are painted over others (roads, mud).
  - HeightBlend: weight blend that also reads a height input per layer, so the higher texture wins at a transition. It adds a second input pin per layer (`GetInputName`, `.cpp:117-135`).
- Input pin names are `"Layer <LayerName>"` and `"Height <LayerName>"` (`.cpp:124`, `:130`).
- Related nodes: `LayerWeight` (Base, Layer inputs, `ParameterName`, `PreviewWeight`, `...LayerWeight.h:22-35`), `LayerSample` (`ParameterName`, `PreviewWeight`, `...LayerSample.h:20-23`; gives the raw layer weight, used for Grass Output), `LayerSwitch`, `LayerCoords` (`MappingType` :41, `CustomUVType` :45).

### "Advanced weight blending" in 5.9
- It is a per-layer-info setting, not a material setting. Enum `ELandscapeTargetLayerBlendMethod`, `Engine/Source/Runtime/Landscape/Public/LandscapeEditTypes.h:32-38`:
  - `None` = "No Weight Blending"
  - `FinalWeightBlending` = "Weight Blending (Legacy)"
  - `PremultipliedAlphaBlending` = "Advanced Weight Blending"
- Property on the asset: `ULandscapeLayerInfoObject::BlendMethod`, accessors `GetBlendMethod` (`Classes/LandscapeLayerInfoObject.h:127`) and `SetBlendMethod(Method, bInModify=true)` (`:129`), both PythonCallable. `BlendGroup` (member :256) has `GetBlendGroup` (:133) and `SetBlendGroup` (:135), also PythonCallable. Layers in the same group are weight-blended against one another (comment at :131).
- Old `bNoWeightBlend` is deprecated in 5.7 (`:80-82`). False maps to FinalWeightBlending, true to None.
- Advanced mode takes edit layers into account (tooltip in `LandscapeEditTypes.h:36`). Legacy mode "doesn't work well" with edit layers (tooltip :35).
- Python names (UE snake case, not verified in editor): `layer_info.set_blend_method(unreal.LandscapeTargetLayerBlendMethod.PREMULTIPLIED_ALPHA_BLENDING)`.

### Texture sampler limit
- Sampler modes `ESamplerSourceMode`, `Engine/Source/Runtime/Engine/Classes/Engine/EngineTypes.h:283-293`. `SSM_FromTextureAsset` uses one sampler slot per unique texture. `SSM_Wrap_WorldGroupSettings` ("Shared: Wrap") and `SSM_Clamp_WorldGroupSettings` do not consume a slot. Weightmaps use a hidden shared sampler `SSM_TerrainWeightmapGroupSettings` (:292).
- Limit: `FDataDrivenShaderPlatformInfo::GetMaxSamplers` (`Engine/Source/Runtime/RHI/Public/DataDrivenShaderPlatformInfo.h:872`). Default 16 (`.../RHI/Private/DataDrivenShaderPlatformInfo.cpp:191`). SM6 sets 32 (`Engine/Config/Windows/DataDrivenPlatformInfo.ini:134`, section `PCD3D_SM6`). Over the limit the material fails to compile (`Engine/Source/Runtime/Engine/Private/Materials/MaterialExpressions.cpp:9924`).
- Fix: set the texture sample `SamplerSource` to Shared Wrap on every layer texture. Pack channels (roughness, AO, height in one ORM-H texture) to cut samples.

### Layers per landscape component
- No hard cap found in `Engine/Source/Runtime/Landscape`. Each layer takes one weightmap texture channel (`FWeightmapLayerAllocationInfo`, `Classes/LandscapeComponent.h:139-160`: `WeightmapTextureIndex`, `WeightmapTextureChannel`). Inference: 4 channels per RGBA texture, so 8 layers means 2 weightmap textures per component. Not verified in source.
- Cost rises per weightmap texture and per layer sampled in the material; `NumWeightmapLayerAllocations` feeds the shader complexity view (`Private/LandscapeRender.cpp:1394`, `:2677`).

### Runtime virtual texturing (RVT) on landscapes in 5.9
- Still present and not deprecated. Landscape side, `Classes/LandscapeProxy.h`:
  - `RuntimeVirtualTextures` (:626), UI name "Draw in Virtual Textures"
  - `bVirtualTextureRenderWithQuad` (~:641) and `bVirtualTextureRenderWithQuadHQ` (~:649)
  - `VirtualTextureNumLods` (~:657, default 6), `VirtualTextureLodBias`
  - `VirtualTextureRenderPassType` (:663, `ERuntimeVirtualTextureMainPassType`)
- The material also has to write to the RVT ("The material also needs to be set up to output to a virtual texture", comment at :622).
- Cvar `landscape.RuntimeVirtualTextureRenderWithQuad` (`LandscapeRender.cpp:232-235`).
- Engine sample: `Engine/Plugins/Experimental/PCGBiomeSample/Content/Materials/BiomeSample_Height_RVT.uasset` (not opened, binary).

### Nanite landscape and displacement in 5.9
- Landscape side, `Classes/LandscapeProxy.h`: `bEnableNanite` (:491, default false), `NaniteLODIndex` (:500), `bNaniteSkirtEnabled` (:503), `NaniteSkirtDepth` (:506), `NanitePositionPrecision` (:509), `NaniteMaxEdgeLengthFactor` (:512, default 16). Per-LOD override materials are "not effective on Nanite landscape" (:493).
- Engine auto-sets the Nanite usage flag on the landscape materials: `Landscape.cpp:468`, `LandscapeProxy.h:1416`, `LandscapeEdit.cpp:870`.
- Displacement is a material feature: `bEnableTessellation` ("Required for displacement to work", `Engine/Source/Runtime/Engine/Public/Materials/Material.h:587`), `DisplacementScaling` (:503), `bEnableDisplacementFade` (:592), `DisplacementFadeRange` (:506). Landscape render path handles per-cluster displacement fallback (`LandscapeRender.cpp:223-226`, `:4916-4920`, cvar `r.Landscape.AllowNanitePerClusterDisplacementDisable`).
- Not found: any "experimental" tag on this in the headers I read. Whether it is production ready is not verified. On an 8 GB GPU I would leave Nanite landscape and displacement off in v1.

---

## Step 2. Python recipe: 8-layer landscape material

Classes and fields (all found in source above):
- `unreal.Material` created with `unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, path, unreal.Material, unreal.MaterialFactoryNew())` (factory not opened; standard).
- `unreal.MaterialEditingLibrary` (`Engine/Source/Editor/MaterialEditor/Public/MaterialEditingLibrary.h`):
  - `create_material_expression(material, expr_class, x, y)` :243
  - `connect_material_expressions(from, from_out, to, to_in)` :318
  - `connect_material_property(from, from_out, property)` :307
  - `recompile_material(material)` :347
  - `set_base_material_usage(material, usage, value)` :280 (impl `Private/MaterialEditingLibrary.cpp:1078-1094`; it recompiles itself)
  - `get_material_expression_input_names(expr)` :418 (use this to read the exact pin names back)
  - `layout_material_expressions` :381
- Expression classes: `LandscapeLayerBlend`, `LandscapeLayerCoords`, `LandscapeLayerSample`, `TextureSampleParameter2D` (or `TextureSample`), `LandscapeGrassOutput`.

Steps:
1. `blend = mel.create_material_expression(mat, unreal.MaterialExpressionLandscapeLayerBlend, -400, 0)`.
2. Fill the layer array. `LayerInput` and `HeightInput` have no Edit flag, so Python cannot set them. Set the struct fields that are editable, then connect pins:
   ```
   layers = []
   for n in names:                     # 8 names, equal to layer info LayerName
       e = unreal.LayerBlendInput()
       e.set_editor_property('layer_name', n)
       e.set_editor_property('blend_type', unreal.LandscapeLayerBlendType.LB_WEIGHT_BLEND)
       e.set_editor_property('preview_weight', 0.0)
       e.set_editor_property('const_layer_input', unreal.Vector(0,0,0))
       e.set_editor_property('const_height_input', 0.0)
       layers.append(e)
   blend.set_editor_property('layers', layers)
   ```
   Property names are the snake case of the UPROPERTY names (`LayerBlendInput.h:32-52`). Enum member spelling not verified.
3. Per layer, build a texture sample, then `mel.connect_material_expressions(tex, 'RGB', blend, 'Layer <name>')`. `GetExpressionInputByName` matches the shortened pin name first, then the full `GetInputName` (`MaterialEditingLibrary.cpp:70-97`), so `"Layer Grass"` works. Read the names back with `get_material_expression_input_names(blend)` and assert 8 matches.
4. Connect to the material: `mel.connect_material_property(blend, '', unreal.MaterialProperty.MP_BASE_COLOR)`. For normal and roughness use a second blend node, or set the node to output material attributes (`IsResultMaterialAttributes`, `.h:80`). Not verified from Python.
5. Usage flags: `mel.set_base_material_usage(mat, unreal.MaterialUsage.MATUSAGE_NANITE, True)` only if Nanite landscape is on (the engine also sets it itself). `EMaterialUsage` list at `Engine/Source/Runtime/Engine/Public/Materials/MaterialInterface.h:77-~125`. No landscape-specific usage flag exists in this enum or in `Material.h` (not found).
6. `mel.recompile_material(mat)`; check the returned string list for errors. Then set `landscape.set_editor_property('landscape_material', mat)` (property `LandscapeMaterial`, `LandscapeProxy.h:~602`).

Cannot be done from Python (or not shown in source):
- Setting `LayerInput` / `HeightInput` as properties (no Edit flag). Use the connect call.
- Creating the Landscape Layer Info assets through a dedicated Python API: not found. `ULandscapeLayerInfoObject` has PythonCallable setters (:121-135, :138...) but `SetLayerName` is not Python callable (:123), and the comment at :120 says layer name is not settable from scripts. Your import path already makes them; reuse it.
- Compile check on the GPU: only the string array from `recompile_material`.

---

## Step 3. Grass

### Landscape Grass Types
- Asset: `ULandscapeGrassType`, `Engine/Source/Runtime/Landscape/Classes/LandscapeGrassType.h:171`, BlueprintType. Fields: `GrassVarieties` (:175), `bEnableDensityScaling` (:182, follows `grass.densityScale`).
- Per-variety struct `FGrassVariety` (:31, BlueprintType, all fields EditAnywhere):
  - `GrassMesh` (:37), `OverrideMaterials` (:40)
  - `GrassDensity` (:44, "Instances per 10 square meters", max 1000), `GrassDensityQuality` (:47)
  - `bUseGrid` (:51), `PlacementJitter` (:54)
  - `StartCullDistance` (:58), `EndCullDistance` (:68), plus `...Quality` forms (:61, :71). 0 disables. Needs a PerInstanceFadeAmount node for the fade.
  - `MinLOD` (:78), `AllowedDensityRange` (:82)
  - `Scaling` (:86, `EGrassScaling` Uniform / Free / LockXY, enum :20), `ScaleX` (:90), `ScaleY` (:94), `ScaleZ` (:98), `bWeightAttenuatesMaxScale` (:102)
  - `RandomRotation` (:110), `AlignToSurface` (:114)
  - Lighting and shadow: `bCastDynamicShadow`, `bCastContactShadow`, `bAffectDistanceFieldLighting`, `bUseLandscapeLightmap`, `bReceivesDecals`, `InstanceWorldPositionOffsetDisableDistance`
  - No collision field exists in `FGrassVariety` (read the whole struct). Landscape grass has no collision control.
- Grass Output node: `UMaterialExpressionLandscapeGrassOutput`, `Classes/Materials/MaterialExpressionLandscapeGrassOutput.h:41`. `GrassTypes` array (:71-72) of `FGrassInput` (:17-38: `Name` :22, `GrassType` :25, `Input` :28, required). Max 32 grass types (`MaxGrassTypes`, :46).
- Python: the array fields are EditAnywhere, so `grass_output.set_editor_property('grass_types', [...])` should work; connect each `Input` pin with `connect_material_expressions(layer_sample, '', out, '<Name>')`. Not run.
- Creating the asset: factory is `ULandscapeGrassTypeFactory` (`Engine/Source/Editor/FoliageEdit/Private/LandscapeGrassTypeFactory.h:21`, private header). Whether Python exposes it as `unreal.LandscapeGrassTypeFactory`: not verified. Fallback: `asset_tools.create_asset(name, path, unreal.LandscapeGrassType, factory)` with that factory, or duplicate an existing grass type asset (PCGBiomeSample has material assets only that I confirmed).
- Cvars in `Private/LandscapeGrass.cpp` (names read): `grass.Enable`, `grass.densityScale`, `grass.CullDistanceScale`, `grass.MaxInstancesPerComponent`, `grass.MaxAsyncTasks`, `grass.TickInterval`, `grass.GrassMap.UseRuntimeGeneration`, `grass.CullSubsections`, `grass.DisableDynamicShadows`.

### PCG runtime grass (Epic recipe, read in full)
Files: `Engine/Plugins/PCG/Skills/runtime-generation-setup/landscape/SKILL.md`, `.../performance/SKILL.md`, `.../runtime-generation-validation/landscape/SKILL.md`, `.../runtime-generation/low-end-devices/SKILL.md`.
- Component: PCG component created without a graph, generation trigger `GenerateAtRuntime`, partitioning and generation sources set before the graph is assigned.
- Graph: `Get Landscape Data -> Change Grid Size -> Generate Landscape Textures (Height, GrassMaps) -> Spawn Grass (Custom HLSL point generator) -> Static Mesh Spawner`. Graph default grid Unbounded; Change Grid Size on the landscape branch only.
- Grass mask: `SelectedGrassTypes` names are the Grass Output input names, not layer names or asset names. So a PCG grass setup still needs a material with Grass Output nodes (no grass type assets needed, but the input names are used).
- Cells: ~128 m. Component width up to 192 m: one cell per component. Above 192 m: half width (2 x 2). Examples: 6300 cm uses Grid64 x (6300/6400); 12600 cm uses Grid128 x (12600/12800). Align with `GridCellOffset`.
- Density: 10 candidates per m2 before mask filter. `NumElements = min(1000000, ceil(density * cellAreaM2))`. 63 m cell: 39690. 126 m cell: 158760.
- Spawner: GPU execution on, Primitive Data, `meshAttribute = MeshPath`, `primitiveIndexAttribute = MeshIndex`. `EndCullDistance` default 12800 cm via `primitiveOverrideAttributes` to `InstanceEndCullDistance`. WPO stays on.
- Mesh mix example: 70/30 two clump meshes. Helper `.../scripts/create_grass_clumps.py` builds two ~80 cm tube-blade meshes (396 and 484 triangles) and a shared material.
- Perf: `pcg.LogProfilingData 1` to profile; `pcg.FrameTime` default 5 ms (suggest 1 ms, spreads work over frames); editor world uses `pcg.EditorFrameTime` 15 ms. Do shared work at Unbounded. Keep GPU nodes together.
- Low-end: `pcg.RuntimeGeneration.NumGeneratingComponents` default 4 (use 1 to cut memory spikes), `pcg.VirtualTexturePriming.Enable=0`, `bSetCulling Cells` (experimental, default false) with `Culling Cell Size` 2048 cm, Generate Landscape Textures `bOutputTextureArray = true`.

### Comparison
| | Landscape Grass Type | PCG runtime grass |
|---|---|---|
| Setup by script | Material nodes + 1 asset; all fields EditAnywhere. Short | Component + graph + HLSL; Epic ships a skill and a helper script. Long, graph edits through PCG API |
| Control | Density, cull, scale, align per variety; mask is the layer weight | Any HLSL logic, many meshes, per-row cull distance, same mask |
| Cost | CPU/GPU grass map update by engine; scalability via `grass.*` | GPU spawn; bounded by cell and candidate counts; tune `pcg.FrameTime` |
| Collision | None | Per descriptor (see Step 5) |
| Maturity | Old and stable | Newer; Epic notes some features experimental (culling cells) |
My pick for v1: Landscape Grass Types (fewest moving parts); move to PCG when you need more than ~3 varieties or custom rules.

---

## Step 4. Water (Water plugin)
- The plugin is flagged experimental and off by default: `Engine/Plugins/Experimental/Water/Water.uplugin:15` (`IsExperimentalVersion: true`), `EnabledByDefault: false`. It depends on Landmass, Niagara, GeometryProcessing.
- Actors: base `AWaterBody` (`Source/Runtime/Public/WaterBodyActor.h:47`, abstract), `AWaterBodyLake` (`WaterBodyLakeActor.h:33`), `AWaterBodyRiver` (`WaterBodyRiverActor.h:28`). Each has a component, `UWaterBodyLakeComponent` / `UWaterBodyRiverComponent`.
- Shape comes from the spline `UWaterSplineComponent` (`WaterSplineComponent.h`, a `USplineComponent`). Lake: closed loop. River: open spline. Python-ready calls on `USplineComponent` (`Engine/Source/Runtime/Engine/Classes/Components/SplineComponent.h`): `SetSplinePoints(points, coord_space, update)` :605, `ClearSplinePoints` :573, `SetClosedLoop` :561, all BlueprintCallable.
- Width and depth:
  - River width: `UWaterSplineMetadata::RiverWidth` (`WaterSplineMetadata.h:~90`, `FInterpCurveFloat`, "width from center in each direction"), per spline point. Depth: `UWaterSplineMetadata::Depth` (`:~83`). Spline scale editing is disabled (`WaterSplineComponent.h:53`).
  - Carve profile: `FWaterCurveSettings` (`WaterCurveSettings.h:14-27`): `bUseCurveChannel`, `ElevationCurveAsset`, `ChannelEdgeOffset`, `ChannelDepth`, `CurveRampWidth` (default 512). On the component as `CurveSettings` (`WaterBodyComponent.h:597`).
  - `FixedWaterDepth` (:695, default 512) only matters when the water material uses Fixed Depth.
  - Whether `FInterpCurveFloat` can be filled from Python: not verified.
- Creating from a script: `unreal.EditorActorSubsystem.spawn_actor_from_class(unreal.WaterBodyLake, location)` then `get_component_by_class(WaterSplineComponent)`. Class availability in Python not verified; spawn through the actor subsystem is the generic route.
- Landscape brush: `bAffectsLandscape` (`WaterBodyComponent.h:630`, default true, set in `Private/WaterBodyComponent.cpp:106`). When on, the body carves the landscape through the water brush (`Source/Editor/Private/WaterBrushManager.h`, editor only; needs Landmass and edit layers). Controls: `WaterHeightmapSettings` (:616, `FWaterBodyHeightmapSettings`: `BlendMode`, `FalloffSettings`, `Effects`) and `LayerWeightmapSettings` (:619, paints a landscape layer near water, fields `FalloffWidth`, `EdgeOffset`, `FinalOpacity` in `WaterBodyWeightmapSettings.h:25-44`). Not required: with `bAffectsLandscape = false` the water just renders. Then the lake level must match the baked terrain.
- Water zone: `AWaterZone` (`WaterZoneActor.h:35`) with `ZoneExtent` (:182), `RenderTargetResolution` (:174), `bAutoIncludeLandscapesAsTerrain` (:~213, default true). Whether one is created automatically for a scripted lake: not verified.
- Cheap fallback: a static mesh plane at the lake height with a water material; the engine ships `Engine/Plugins/Experimental/PCGBiomeSample/Content/Materials/PCG_WaterPlane.uasset` (name only, not opened). No collision, no waves, no buoyancy. Also paint a wet/sand layer in the baked masks.

---

## Step 5. Collision for scatter
- PCG static mesh spawner uses `FPCGSoftISMComponentDescriptor` (header `Engine/Plugins/PCG/Source/PCG/Public/...PCGISMDescriptor`, not opened) that derives from `FSoftISMComponentDescriptor` (`Engine/Source/Runtime/Engine/Public/ISMPartition/ISMComponentDescriptor.h:316`) and `FISMComponentDescriptorBase` (:20).
- Fields for collision in the base descriptor: `BodyInstance` (`FBodyInstance`, :88; use its collision enabled / profile to turn collision off), `bUseDefaultCollision` (:227, uint8 bit), `bGenerateOverlapEvents` (:230), `bFillCollisionUnderneathForNavmesh` (:245). Cull: `InstanceStartCullDistance` (:94), `InstanceEndCullDistance` (:97).
- The engine copies `bUseDefaultCollision` and compares `BodyInstance.GetCollisionEnabled()` when merging descriptors (`Private/ISMPartition/ISMComponentDescriptor.cpp:144`, `:313`, `:440`). Different collision settings means different ISM components.
- Epic's performance recipe says nothing about collision. The landscape setup skill only says "Preserve intended material, WPO, collision and instance-packer settings" (`runtime-generation-setup/landscape/SKILL.md:47`). Its helper builds grass meshes with `enable_collision=False` (`scripts/create_grass_clumps.py:148`).
- Python route: copy the descriptor struct, set `body_instance` collision to NoCollision, assign the copy back with `set_editor_property` (Epic's own advice, SKILL.md:49). Exact snake-case names not verified.

---

## Step 6. Numbers for a first version
- Material: 1 landscape material, 8 `LB_WeightBlend` layers, 8 Advanced-Weight-Blending layer infos, Shared Wrap samplers, under 16 samplers total. Target 2 textures per layer (BC7 albedo+height-in-alpha, packed normal/ORM at 1024 or 2048).
- Grass: 1 grass type, 2 varieties, `GrassDensity` ~20, `StartCullDistance` 2000, `EndCullDistance` 4000, `grass.CullDistanceScale` kept at 1 until measured.
- Water: plane fallback first. Water plugin lake: closed spline of 8 to 16 points, `bAffectsLandscape` false, `CurveSettings.ChannelDepth` ignored.
- Scatter: no collision for anything under ~1 m tall; collision on trees and rocks only.

## Verified by opening
- `Engine/Source/Runtime/Landscape/Classes/Materials/`: LayerBlend.h, LayerWeight.h, LayerSample.h (props), LayerCoords.h (props), GrassOutput.h (full).
- `Engine/Source/Runtime/Landscape/Classes/LandscapeLayerInfoObject.h` (:58-260 region), `LandscapeGrassType.h`, `LandscapeProxy.h` (RVT, Nanite blocks), `LandscapeComponent.h:139-160`.
- `Engine/Source/Runtime/Landscape/Public/LandscapeEditTypes.h:32-38`.
- `MaterialExpressionLandscapeLayerBlend.cpp` (cvar text, `GetInputName`).
- `MaterialEditingLibrary.h/.cpp` (pin lookup, usage setter).
- `EngineTypes.h:283-293`, `DataDrivenShaderPlatformInfo.cpp/.h`, `Config/Windows/DataDrivenPlatformInfo.ini`.
- `ISMComponentDescriptor.h` (fields and lines).
- Water: `Water.uplugin`, `WaterBodyActor.h`, `WaterBodyLakeActor.h`, `WaterBodyLakeComponent.h`, `WaterBodyComponent.h` (props), `WaterCurveSettings.h`, `WaterSplineMetadata.h`, `WaterBodyHeightmapSettings.h`, `WaterBodyWeightmapSettings.h`, `WaterZoneActor.h`, `SplineComponent.h`.
- PCG Skills: landscape setup SKILL.md (full), performance SKILL.md (full), landscape validation SKILL.md, low-end-devices SKILL.md (numbers only).

## Not verified
- Any Python name or enum spelling (snake case is inferred). Nothing was run in the editor.
- That `LandscapeGrassTypeFactory` is reachable from Python, and that `FInterpCurveFloat` and `FBodyInstance` can be edited from Python.
- Layers per component: 4 per weightmap texture is an inference.
- RVT and Nanite displacement production status; no Epic doc was read. `LandscapeProxy.h` RVT line numbers marked ~ are approximate.
- Not opened: `WaterBodyRiverComponent.h` details (width at runtime), `WaterBrushManager.h` body, `PCGISMDescriptor.h`, `_RuntimeGrass` graph and `PCG_LandscapeLarge` (binary assets).
- Whether a scripted lake needs a manual `AWaterZone`.
