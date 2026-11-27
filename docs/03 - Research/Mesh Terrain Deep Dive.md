---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Mesh Terrain (Mesh Partition) in UE 5.9: what it adds over Landscape, and what a script tool needs

> [!note] Orchestrator review, 2026-11-27
> - This answers the owner's idea of using Mesh Terrain to fill gaps: yes for the gap cases (an overhang, a cave, perhaps the scan seam), no for the base terrain. The smallest experiment is queued in [[Roadmap]].
> - Nothing was run. The route that needs no C++ (a flat rectangle plus a texture patch) is unproven.


Paths are relative to `Engine\Plugins\Experimental\MeshPartition\Source\` unless noted. "MPE" = module MeshPartitionEditor. Read from the 5.9.0 source, nothing was run.

## Verdict (8 lines)
1. Mesh Terrain does what a heightmap cannot: overhangs, caves (Boolean modifier), a real mesh as terrain, varying resolution. Keep the base on classic Landscape.
2. Use it in the next 3 months only for the gap cases: a cave or cliff overhang, and possibly the scan-patch seam. Not for the whole site.
3. Python alone gets you a flat rectangle, plus spawning and setting modifiers. It cannot build a terrain from data. Route A (flat rectangle plus a texture patch fed the height texture) is nearly Python only, but unproven.
4. A small C++ editor module is the dependable route. It needs about 4 wrappers (list at the end).
5. The system is explicitly experimental. The plugin file says so, 0 automation tests ship, and Epic's own page and forum users report freezes at 4k x 4k.
6. No Landscape conversion exists. A Mesh Partition and a Landscape would sit side by side with a hand-made seam.
7. Smallest experiment: one 256 m flat rectangle, one texture patch with a 16-bit height PNG, one Boolean subtract cave. Pass and fail checks are in step 6.
8. Do not plan the 1 m full-site terrain on it. Section rebuild cost is the open risk.

## The 3 height routes
| Route | What it does | Python only? | Key calls | Biggest risk |
|---|---|---|---|---|
| A. Flat rectangle + texture patch | Rectangle mesh, then a texture patch modifier moves vertices from a height texture | Probably yes (spawn path unproven) | `UMeshPartitionToolsetSubsystem.create_rectangle_mesh_partition(...)`, spawn `TexturePatchModifier` through the modifier actor factory, `set_editor_property` on height entry | The rectangle must already be dense (1 m quads) unless adaptive tessellation is used. Texture read path (source data vs mips) not verified. |
| B. Static mesh, then convert | Build a mesh from the heightmap, convert it to base modifier sections | No, needs C++ | `UMeshPartitionEditorComponent::SpawnBaseModifier(FDynamicMesh3&&, Materials, Transform)` then `OnBoundsChanged(bounds, StateChange)` | Wrapper has to make an `FDynamicMesh3`, split into sections itself, and respect World Partition. |
| C. Wrap `FHeightmapImporter` | Epic's importer: PNG in, partitioned Mesh Partition out | No, needs C++ (3 lines of wrapper) | `FHeightmapImportParams` then `FHeightmapImporter::Import(nullptr)` | PNG only, normalised 0..1 times `MeshSize.Z`, and it opens a modal progress dialog. |

My pick if a height route is ever needed: C. It is the shortest wrapper and Epic's own tested path. A is the best no-C++ try.

## Step 1. Modifier system
Base class `UModifierComponent` (MPE `Public/MeshPartitionModifierComponent.h:219`) is an editor-only `UPrimitiveComponent`. Modifiers are components, not actors. They are hosted on `AModifierActor` (MPE `Public/MeshPartitionModifierActor.h:23`, property `Modifier` is VisibleAnywhere) or any actor.

Spawning from script: `UModifierActorFactory` (same header) is a `UActorFactory`. `SpawnActor` creates an `AModifierActor` and, if the asset is a `UClass` derived from `UModifierComponent`, adds that component (`Private/MeshPartitionModifierActor.cpp:~125-135`). For a spline modifier it also adds a spline component (`:84-97`). So `EditorActorSubsystem.spawn_actor_from_object(<modifier class>, loc)` should work via this factory. Not run. Fallback: Blueprint actor with the component (the modifiers carry `BlueprintSpawnableComponent`), or a C++ wrapper.

Binding: `BP_SetAffectedMegaMesh(AMeshPartition*)` (`MeshPartitionModifierComponent.h:303`) and `BP_BindToNearestMeshPartition()` (`:316`) are BlueprintCallable, so Python can call them.

Python reach rule: `set_editor_property` works on any UPROPERTY with an Edit flag, even when the C++ member is private. This is general engine behaviour, not tested here. Almost every modifier property below is `EditAnywhere`, so script-settable. Nested instanced objects (`HeightChannel`, `WeightChannels`) are `Instanced`, so they need to be created and assigned.

| Modifier (class, header) | What it does | Main properties | Script notes |
|---|---|---|---|
| Texture Patch (`UTexturePatchModifier`, `Modifiers/MeshPartitionTexturePatchModifier.h:363`) | Displaces vertices from a texture, writes weight channels | `UnscaledPatchCoverage` (:430), `VerticalPatchExtentUp/Down` (:436,442), `HeightChannel` (:461), `WeightChannels` (:464), `TessellationMode` (:505), `TessellationError` (:511) | `GetUnscaledCoverage/SetUnscaledCoverage` BlueprintCallable (:377,384). `UpdateFromTexture` BlueprintCallable (:489). Setters like `SetHeightChannel` are plain C++, not Python. Properties are set by name. |
| Instanced Texture Patch (`:14` in `MeshPartitionInstancedTexturePatchModifier.h`) | Same, many instances for PCG | instance data | Mainly PCG driven. |
| Patch (`UPatchModifier`, `MeshPartitionPatchModifier.h:27`) | Pulls vertices within a radius to the patch Z | radius, falloff | Simple flatten pad. |
| Spline (`USplineModifier`, `MeshPartitionSplineModifier.h:121`) | Ridges, channels, hills, pockets along a spline | falloff, interior value, weight writes | `SetSplineComponent` BlueprintCallable (:153). Needs a spline component. |
| Noise (`UNoiseModifier`, `MeshPartitionNoiseModifier.h:66`) | Noise displacement and weights | noise params, XY mode | Properties only. |
| Boolean (`UBooleanModifier`, `MeshPartitionBooleanModifier.h:105`) | CSG with a tool mesh: Union, Subtract, Trim (:23-32) | `BooleanOp`, `ToolMeshEmbedding` (Intersecting/Inside/Outside, :45-55), simplifier strength, `WeldSharedEdges`, expand operator bounds, weight transfer from the tool mesh | Tool mesh from a static mesh via base class `SetStaticMesh` (BlueprintCallable, `MeshPartitionMeshBasedModifierBase.h:147`) or a DynamicMeshComponent. |
| Mesh Project (`UMeshProjectModifier`, `MeshPartitionMeshProjectModifier.h:19`) | Projects terrain vertices onto a mesh | `BlendMode` (Set/Raise/Lower), `BlendSoftness`, `HeightFalloff`, `VerticalExtentUp/Down`, direction | `UpdateFromMesh` CallInEditor. See step 4. |
| Instanced Projection (`MeshPartitionInstancedProjectionModifier.h:47`) | Same projection with many instances | instance list | PCG oriented. |
| Remesh (`URemeshModifier`, `MeshPartitionRemeshModifier.h:291`) | Local remesh, tessellate, simplify | density, weight channel | Header note: only triangles with all vertices inside the box are affected (:287). |
| Spline Remesh (`MeshPartitionSplineRemeshModifier.h:21`) | Remesh near a spline | as above | Needs spline. |
| Lattice (`ULatticeModifier`, `MeshPartitionLatticeModifier.h:17`) | Free-form deform | lattice state | Edited by tool, awkward from script. |
| Brush / Project Mesh Layers (`UProjectMeshLayersModifier`, `MeshPartitionProjectSculptLayersModifier.h:86`) | Stored sculpt layers projected on the terrain | layers | Authored by the sculpt tool. |
| Weight Utility (`MeshPartitionWeightUtilityModifier.h:22`) | Radial weight profile | profile | Paint helper. |
| Simple Write (`USimpleWriteModifier`, `MeshPartitionSimpleWriteModifier.h:49`) | PCG write | n/a | PCG only. |
| Mesh Provider (`UMeshProviderModifier`, `MeshPartitionMeshProvider.h:28`) | The BASE layer: holds one section's dynamic mesh | `SetMesh(FDynamicMesh3&&)` | C++ only. |

Rebuild: any property change goes through `UModifierComponent::PostEditChangeProperty` and `OnChanged(bounds, EChangeType)` (`MeshPartitionModifierComponent.h:416`), which forwards to the editor component and queues preview section builds. Await from script: `UMeshPartitionToolsetSubsystem.is_modifier_preview_build_pending(modifier)` (PythonCallable, `MeshPartitionToolsetSubsystem.h:80`; its comment says "poll ... letting the editor tick, until this returns false"). `get_modifiers_affecting_bounds(partition, [boxes])` is also PythonCallable (:71). Setting properties from Python fires the same PostEdit path (assumed, not tested). The compiled (shippable) sections are built by a commandlet, see step 4.

## Step 2. Height from data
Route A numbers (`Modifiers/MeshPartitionTexturePatchModifier.h`, `Private/Modifiers/MeshPartitionTexturePatchModifier.cpp`):
- Height entry: `EncodingScale` default 1000 (:277, "scale in local space of the component"), `ZeroInEncoding` default 0.5 (:285). Alpha blend mode sets the vertex to patch plane + (value - zero) * scale. So for a 0..1 texture: Zero = 0, Scale = height range in cm.
- Alpha: default `SelfMask` makes zero-valued texels do nothing. Use `AlwaysOne` for a full surface.
- Blend modes: AlphaBlend, Additive, Min, Max (:30-44). Falloff: Linear, Smooth, CustomCurve; `FalloffDistance`, `CornerRadius` (:185-199).
- Mapping: coverage is measured between the centres of the first and last pixel (`.h:370-375`, `.cpp:~43-52`). The patch is centred on the component, X/Y at scale 1. So the world size = `UnscaledPatchCoverage`, texel pitch = coverage / (N-1).
- Texture rules: 2x2 minimum (`.cpp:43`). Virtual textures are rejected (`DisallowedAssetDataTags = VirtualTextureStreaming=True`, :138). A maximum size was not found. Texture is read into a float grid with `AssetUtils::ReadTexture` (`.cpp:256`). Whether that reads full 16-bit source or the compressed mip was not checked, so confirm with a 16-bit test.
- The patch does not see edits to the texture data: "will not know to trigger a reapplication" (:135). Call `UpdateFromTexture` (BlueprintCallable).
- Tessellation: modes None, Adaptive, AdaptiveFast with error tolerance (default 50 units, :505-511). With None the output detail equals the flat rectangle's detail.
- Rectangle: `create_rectangle_mesh_partition(mesh_size: Vector2D, mesh_resolution: IntPoint, sections_resolution, max_triangles_per_section=500000, location_volumes_resolution, transform, save_and_unload, existing)` (`MeshPartitionToolsetSubsystem.h:53-62`). Resolution is quads over the whole mesh, centred on the transform origin. `save_and_unload` needs a saved World Partition level. A 4 km square at 1 m is 16 M quads, 32 M triangles: heavy, see the forum report in step 5.

Route B (Convert tool, `MeshPartitionModelingToolset/Private/MeshPartitionConvertTool.cpp`): the tool, in `Shutdown(Accept)`, does: spawn `AMeshPartition`, create `UMeshPartitionEditorComponent`, `SetMeshPartitionComponent`; copy the static mesh as `FDynamicMesh3`; optionally cut it into a grid with `FMeshPlaneCut` and `FDynamicMeshEditor::SplitMesh` (`SplitMesh`, ~:240-290); for each part re-centre vertices, then `MegaMeshEditorComponent->SpawnBaseModifier(MoveTemp(mesh), Materials, SectionToWorld)`; finally `OnBoundsChanged(totalBounds, EChangeType::StateChange)` and destroy the source actor. It warns that World Partition is required (`Setup`, `CanAccept`). A wrapper would take a `UStaticMesh*` (or heights), build the `FDynamicMesh3`, and repeat those calls. Uses GeometryScripting-style mesh code, so extra module deps.

Route C (`MPE Public/MeshPartitionHeightmapImporter.h`, `Private/MeshPartitionHeightmapImporter.cpp`):
- `FHeightmapImportParams { UWorld* World; FString HeightmapFilename; FInt32Point MeshResolution; FVector MeshSize; FInt32Point SectionsResolution; bool bSaveAndUnload; FInt32Point LocationVolumesResolution; }` (.h:20-40). Not a USTRUCT, so no Python.
- `FHeightmapImporter(Params).Import(FPackageSourceControlHelper*)`; `GetErrorText()`, `GetMegaMesh()`, static `GetSectionInfos(Params)`. Class is `MESHPARTITIONEDITOR_API` exported.
- Rules in `Import` (.cpp:176-215): `.png` only; 16-bit used directly, 8-bit expanded `*0x101` (:150-163); sections X*Y at most 4096; sections not larger than resolution; location volumes at most 256.
- Height = pixel / 65535 * `MeshSize.Z` (.cpp:330, :422). The mesh is centred on the origin in X/Y (`MeshWorldOffset = -MeshSize/2`, :259), Z starts at 0. Bilinear sampling of the PNG per vertex (:335-356).
- Runs `FScopedSlowTask.MakeDialog(true)` (:229), so it pops a cancel dialog. Fine in editor, a nuisance in automation.

## Step 3. Paint layers
- Layers are "channels" declared on the `UMeshPartitionDefinition` data asset (`MeshPartition/Public/MeshPartitionDefinition.h`, `ChannelMap` ~:240, type `FChannelMap` in `MeshPartitionChannel.h`, a list of `FChannelDesc{FName Name}`). Default asset `MPD_Default` ships in `MeshPartition\Content\DataAssets`.
- Packing limit: the shader table fits 24 channels (comment in `MeshPartitionChannel.h` "with P = 4 and N = 5 we can represent 24 channels"); max index 31.
- Channel texture resolution: `ChannelTexelSize` default 100 units = 1 texel per metre (`MeshPartitionDefinition.h`, comment "Default is 100 units"). A coarser weight map than a 1 m landscape layer would be needed or this must be lowered (0.05 minimum).
- Fill from data: each `UTexturePatchWeightEntry` (`TexturePatchModifier.h:301`) has `WeightChannelName`, texture, channel index, `EncodingScale` (1.0), `ZeroInEncoding` (0.0), same falloff and alpha settings as height. `WeightChannels` is an array on the modifier (:464). Boolean and Project modifiers can also write weights from vertex colour, another weight, or a constant (`EBooleanModifierChannelSourceMode`, Boolean :59).
- Material binding: sections build a channel texture; the material reads it through the custom expression `UMaterialExpressionMeshPartitionResource` (`Private/MeshPartitionMaterialExpressionUtils.cpp:28-74`, outputs "Channel Texture" bound to the parameter `ChannelTextureParameterName`) and a texcoord expression (:246). The sample material is `M_MeshPartition_Default` in the plugin content. The definition's `Material` property picks the material (`MeshPartitionDefinition.h`, `Material`). Per-channel names resolve through `ResolveValue` (an `IMaterialEnumerationProvider`).
- Setting these from Python: channel list on a data asset is `EditAnywhere` so `set_editor_property` plausible; weight entries need `new_object` of the weight entry class. Untested.

## Step 4. True 3D cases, then runtime
Overhangs and caves:
- Boolean Subtract with a tool mesh (cave blob, tunnel) cuts and caps a locally closed surface. Trim leaves an open hole. `ToolMeshEmbedding` has a comment that fits caves: "create caverns underneath the surface terrain, without needing to extend the Boolean operator bounds all the way to the surface" (`MeshPartitionBooleanModifier.h:~262`). Epic's page notes jagged triangles at cuts are fixed by raising "Expand Operator Bounds" (knowledge base page, below).
- Mesh Project projects terrain vertices to a mesh along a direction; with `Set`, `Raise`, `Lower` (`EProjectModifierBlendMode`) and `BlendSoftness` (smooth min/max near the mesh). It is a heightfield-style projection (raycast along one direction, `MeshProjectModifier.h:~50-60`), so it moves terrain to a scanned surface, but it cannot make overhangs by itself. Vertical limits `VerticalExtentUp/Down` default 10000.
- Scanned patch blending: Mesh Project has an edge falloff (`HeightFalloff`: Linear, Smooth, CustomCurve, `Distance`, `CornerRadius`) and soft blend, so there is a real blend at the border for height. Weight channels can carry a paint mask at the same time. The scan can also be kept as a normal static mesh over the hole made by Boolean Trim; a seam skirt exists in the pipeline (`MeshPartitionSkirtTransformer.h`, `bApplyMeshSkirt` in the static mesh transformer) but that targets section edges, not scan borders.
- Remesh at borders: Remesh only touches triangles whose vertices are all inside its box (`RemeshModifier.h:287`), so a remesh border is a hard line. Texture patch has adaptive tessellation (above). No automatic "stitch" between a Landscape and a Mesh Partition was found.
- Landscape conversion: not found. The Convert tool takes static mesh actors only; Epic's page confirms.

Runtime:
- Editor shows transient preview sections; shippable sections are `ACompiledSection` actors (`MeshPartitionCompiledSection.h:165`, "Sections are built during the cook process"). Builder commandlet: `-run=WorldPartitionBuilderCommandlet -Builder=WorldPartitionMeshPartitionBuilder` (`WorldPartitionMeshPartitionBuilder.h`, comment line ~43). Reuse modes ForceRebuild / ByModifierHash / ByPackageHash.
- Nanite: on by default in `FMeshPartitionStaticMeshTransformer` (`MeshPartitionStaticMeshTransformer.h:232`), with fallback mesh and optional ray tracing proxy. Far-field uses non-Nanite meshes (`MeshPartitionFarFieldTransformer.cpp:190`).
- Collision: complex triangle mesh only, `CTF_UseComplexAsSimple` (`MeshPartition/Private/MeshPartitionCollisionComponent.cpp:236`), via `UMeshPartitionCollisionComponent`.
- Streaming: sections are World Partition actors (`GetStreamingBounds`, HLOD relevant components); level must be World Partition. Also RVT transformer, LOD streaming options, per-platform build variants.
- Cost numbers (frame time, memory, build time): not measured. Only the forum reports in step 5.

## Step 5. Stability
- Plugin descriptors say `IsExperimentalVersion: true`, Installed false (`MeshPartition/MeshPartition.uplugin`).
- Counts in source (`grep`, .h and .cpp): MeshPartition 82 TODO-style remarks and 13 "not supported / currently only / not implemented"; MeshTerrainMode 16 and 1; PCGMeshPartitionInterop 6 and 8; MeshPartitionWater 0 and 0. Total about 104 TODO and 22 "not supported". The count is by line match, so it overstates a little (some are comments about other things).
- Automation tests: none found (searched all four plugins for `IMPLEMENT_*AUTOMATION_TEST`, `DEFINE_SPEC`, `FAutomationTestBase`; no matches). A second search for files named `*Test*` found only two icon files.
- Epic docs: knowledge-base intro (read) says "experimental technology", pre-release overview for 5.8, requires a World Partition open world, limitations: large sections slow rebuilds (a small change recalculates the whole section), jagged boolean cuts, some water terraforming not translated. https://dev.epicgames.com/community/learning/knowledge-base/nK7J/unreal-engine-introduction-to-mesh-terrain
- Official doc page "What is Mesh Terrain?" exists (seen in search, not opened): https://dev.epicgames.com/documentation/unreal-engine/mesh-terrain-in-unreal-engine
- Forum, 2026, engine 5.8.0 (opened): 16 x 16 km at 2 m spacing, loading consumed most of 64 GB, 4k x 4k froze in a fresh project at about 17 GB; the one answer (community, no Epic staff) said use Landscape for the main terrain and Mesh Terrain only for overhangs. Dates Jul 29 to Sep 14. https://forums.unrealengine.com/t/mesh-terrain-workflow-for-8k-worlds-it-freezes-and-crashes/2739333
- Also seen only as titles: a forum thread on shadows on mesh terrain (https://forums.unrealengine.com/t/shadows-on-mesh-terrain/2744029) and a third-party guide recommending the hybrid Landscape plus Mesh Terrain approach. No 5.9 specific page or talk found.

## Step 6. Verdict, experiment, C++ list
Use it for: (1) a cave or a cliff overhang cut into the Landscape area, (2) the scan patch, only after the plain approach (hole in Landscape + static mesh + blend material) has been tried. Do not use it for the whole site. Industry norm today: Landscape for the base, static meshes or Mesh Terrain for the 3D cases.

Smallest experiment (one editor session, no cook):
1. New World Partition level, enable MeshPartition plugin. `create_rectangle_mesh_partition(Vector2D(25600,25600), IntPoint(256,256))` (100 cm quads, so small).
2. Spawn a `TexturePatchModifier` through the factory, bind it, assign a 129x129 16-bit height PNG as `HeightChannel` (Scale = 1000, Zero = 0, alpha AlwaysOne), coverage 25600.
3. Spawn a `BooleanModifier` with a static sphere mesh, Subtract, below the surface.
4. Poll `is_modifier_preview_build_pending` until false, then read the preview mesh bounds or screenshot.
Pass: surface height at 3 sample points matches the PNG (within 1 texel and 1 cm of scale error); the sphere makes a visible cavity; whole script runs with zero C++; no editor freeze over 30 s.
Fail: spawn through the factory from Python fails, the texture reads 8-bit quantised, or the patch does nothing until a manual click. Any of these means the C++ module is needed.

C++ functions a tool would wrap (all declared in MPE headers, all exported):
1. `FHeightmapImporter::FHeightmapImporter(FHeightmapImportParams)`, `::Import(nullptr)`, `::GetErrorText()`, `::GetMegaMesh()` (route C).
2. `UMeshPartitionEditorComponent::SpawnBaseModifier(FDynamicMesh3&&, TArray<UMaterialInterface*>, FTransform, bool)` and `::OnBoundsChanged(TConstArrayView<FBox>, EChangeType)` (route B), plus `AMeshPartition::SetMeshPartitionComponent`, `SetMeshPartitionDefinition`.
3. `UModifierComponent::SetAffectedMeshPartition` / `BindToNearestMeshPartition`, and the setters `UTexturePatchModifier::SetHeightChannel`, `UTexturePatchHeightEntry::SetTextureAsset` etc. (plain C++ today) if Python property setting does not hold.
4. `UMeshPartitionToolsetSubsystem::CreateRectangleMeshPartition` already Python; add a UFUNCTION that builds the Boolean/Project modifier with a `UStaticMesh*`: `UMeshBasedModifierBase::SetStaticMesh`.
5. A synchronous wait: loop `IsAnyPreviewSectionBuildActive()` (`MeshPartitionEditorComponent.h:390`) or `SetForceSynchronousPreviewSectionBuild(true)` (:376).
6. Builder commandlet call for compiled sections (class `UWorldPartitionMeshPartitionBuilder`).

## Verified by opening
- `MeshPartitionTexturePatchModifier.h` (whole), `MeshPartitionModifierComponent.h` (180-420), `MeshPartitionToolsetSubsystem.h` and its `.cpp` (66-221), `MeshPartitionHeightmapImporter.h` and `.cpp` (most), `MeshPartitionConvertTool.cpp` (whole), `MeshPartitionMeshBasedModifierBase.h`, `MeshPartitionMeshProjectModifier.h`, `MeshPartitionModifierActor.h` and `.cpp` (20-135), `MeshPartitionDefinition.h`, `MeshPartitionChannel.h`, `MeshPartitionStaticMeshTransformer.h` (215-260), `MeshPartitionCompiledSection.h` (155-200), `MeshPartitionCollisionComponent.cpp:236`, `MeshPartition.uplugin`.
- Web: the knowledge-base intro page and the 8k-worlds forum thread (through a text proxy).

## Not verified
- Anything running: no Python call, no build, no editor.
- That `spawn_actor_from_object` with a modifier class works, and that Python names are `TexturePatchModifier` etc. (namespace `UE::MeshPartition` is stripped by UHT, but not tested).
- Whether the texture read uses the 16-bit source or the compressed mip, and any maximum texture size.
- Exact world meaning of Scale when `bApplyComponentZScale` is on (:495); full body of Boolean/Project/Remesh/Spline property lists (only headers skimmed, Spline and Noise property names not listed).
- Numbers for runtime cost, rebuild time, memory.
- Boolean `ToolMeshEmbedding` behaviour on real caves; Mesh Project overhang limit (read from header comments, not the `.cpp`).
- The two titles-only forum links, the official docs page, and any 2026 talk (none found; search was US-only, standard depth).
- Per-file TODO counts are line greps, not read one by one.
