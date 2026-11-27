---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# UE 5.9.0 Mesh Terrain and Gaussian Splat, read from source on disk

> [!note] Orchestrator review, 2026-11-27
> - No corrections. The verdicts stand: slice 1 stays on a classic Landscape, and both features are spikes for later.


Root: D:\UnrealVersions\UE_5.9\Engine\Plugins (written P/ below). Source only, nothing was run.

## Verdicts

| Feature | Verdict | Why | What would change it |
|---|---|---|---|
| Mesh Terrain / Mesh Partition | spike later | Both plugins experimental and off by default. Needs World Partition. Python can only make a flat rectangle. Heightmap import is an editor tool (PNG), not Python-callable. Epic PCG recipe docs are stubs. Landscape is the known path. | Python or commandlet heightmap import appears, or a spike shows flat rectangle + texture-patch modifier gives a drivable 2 km area in a packaged build. |
| Gaussian Splat plugin | spike later (slice 2) | Real asset, importer and renderer, fits scans. But experimental, no collision or shadows found, depth write off by default, no Python API. | A spike shows it draws in SceneCapture2D with depth (needed for drone camera output). |

Plan impact: keep slice 1 on classic Landscape. Neither feature changes it.

## 1. Mesh Terrain / Mesh Partition

Plugins: P/Experimental/MeshPartition (IsExperimentalVersion true), P/Experimental/MeshTerrainMode (EnabledByDefault false, experimental). uplugin DocsURL points at the KB page (see Web).

### Key classes (paths under P/Experimental/MeshPartition/Source/)
- AMeshPartition, NotPlaceable actor: MeshPartition/Public/MeshPartition.h:24. Only BlueprintCallable: GetMeshPartitionDefinition (:51).
- UMeshPartitionDefinition, shared settings data asset: MeshPartition/Public/MeshPartitionDefinition.h:139. Holds Material, ChannelMap (paint/weight channels), ChannelTexelSize default 100 units (1 texel per m), PhysicalMaterialChannels, build variants, per-platform runtime settings.
- ACompiledSection, the runtime streamed actor built from modifiers: MeshPartitionCompiledSection.h:164.
- UMeshPartitionCollisionComponent: MeshPartitionCollisionComponent.h:34.
- Modifiers (edits are non-destructive modifiers, not baked heights): MeshPartitionEditor/Public/MeshPartitionModifierComponent.h and Public/Modifiers/*.h (Patch, TexturePatch, Spline, Noise, Boolean, Lattice, Remesh and more).
- uplugin text: "Large-scale mesh authoring system through spatial partitioning, non-destructive modifier editing, and platform-adaptive runtime representations."

### How data gets in
1. Convert a static mesh: YES, verified. MeshPartitionModelingToolset/Private/MeshPartitionConvertTool.cpp (Accept path about :120-200). Splits the mesh into a section grid, spawns base modifiers with it, destroys the source actor. Editor tool only (command "Convert", MeshPartitionModelingToolCommands.cpp:23). Requires World Partition (UI error "Mesh Partition requires World Partition to be enabled", CanAccept false without it). The earlier unverified claim is now verified for 5.9. Size limits not seen, not tested.
2. Import heightmap: MeshPartitionEditor/Public/MeshPartitionHeightmapImporter.h, plain C++ class FHeightmapImporter, not reflected. PNG only, 8 or 16 bit grayscale (Private/MeshPartitionHeightmapImporter.cpp:131-185, error "only supports .png files" at :185). Height = pixel / 65535 (:327-331). Tool UI: MeshPartitionModelingToolset/Public/MeshPartitionHeightmapImportTool.h:37-110 (defaults: resolution 1024x1024, size 1024x1024x250, auto sections at 512*512*2 triangles, save-and-unload and location volumes need World Partition). Not Python-callable.
3. Convert a Landscape: NOT FOUND. Grep for Landscape in MeshPartition and MeshTerrainMode source hits only an icon name (MeshPartitionEditorUIModule.cpp:182) and a "LandscapePatch" UFUNCTION category label (TexturePatchModifier.h:377).
4. Flat rectangle from Python: UMeshPartitionToolsetSubsystem::CreateRectangleMeshPartition, MeshPartitionEditor/Public/MeshPartitionToolsetSubsystem.h:53-63, meta PythonCallable and AICallable. Args: mesh size, resolution, sections, MaxTrianglesPerSection (default 500000), transform, bSaveAndUnload (needs saved WP level). Flat, no heights.
5. Heights after creation, via modifiers: UTexturePatchModifier (MeshPartitionEditor/Public/Modifiers/MeshPartitionTexturePatchModifier.h:363) has a HeightChannel texture entry and WeightChannels, with BlueprintCallable setters (SetUnscaledCoverage :377, UpdateFromTexture :488). Python driving not tested, so spike.

### Python / Blueprint surface (all found)
- Python: CreateRectangleMeshPartition, GetModifiersAffectingBounds (ToolsetSubsystem.h:71), IsModifierPreviewBuildPending (:80).
- Blueprint: GetMeshPartitionDefinition (MeshPartition.h:51); GetModifierTypePriorities (Definition.h:162); modifier SetAffectedMeshPartition (ModifierComponent.h:303) and BindToNearestMeshPartition (:316); SetStaticMesh (Modifiers/MeshPartitionMeshBasedModifierBase.h:147); SetSplineComponent (SplineModifier.h:153); texture patch setters above.
- Build step is a World Partition builder commandlet (WorldPartitionMeshPartitionBuilder.h, comment shows -run=WorldPartitionBuilderCommandlet -Builder=WorldPartitionMeshPartitionBuilder). PIE builds placeholder sections on the fly (CompiledSection.h bIsPlaceholder). Packaged runtime needs compiled sections built first (inferred).

### Materials and paint layers
- One material per definition. Layers are named channels (MeshPartitionChannel.h) rasterised to textures at ChannelTexelSize (default 100 = 1 m, min 0.05). UV layout default ReferenceBoxProject; VolumeEncoded (VEUV) is UE_EXPERIMENTAL(5.8) (Definition.h:182-184). Material cache textures property marked Experimental (CompiledSection.h:283).

### Collision
- Complex tri-mesh only, from the compiled mesh (CollisionComponent.h GetPhysicsTriMeshData). Physical materials come from channel weights; CollisionGeneration.cpp:375 "TODO: expose options for how the layer weights are combined". Debug-draw TODO at CollisionComponent.cpp:563. Cook is editor-time, async.

### LOD and Nanite
- Nanite optional per build variant (MeshPartitionEditor/Private/MeshPartitionEditorUtils.cpp:341-347). Far-field transformer uses no Nanite (FarFieldTransformer.cpp:190). RVT fallback mesh forces Nanite off (MeshPartition/Private/MeshPartitionCompiledSection.cpp:144-153, :344).
- MeshPartitionMeshData.h:376: "Computing tangents for the custom mesh format is not yet supported". SeparateWorldBuilder.cpp:746: bRecomputeTangents "not yet supported".

### World Partition
- Required for convert and heightmap save-and-unload. Compiled sections are WP actors. Base modifiers inside level instances are ignored with a warning (SeparateWorldBuilder.cpp:500, WorldPartitionHelpers.cpp:278). Modifier-set hash "DOES NOT WORK IN LEVEL INSTANCES" (EditorUtils.cpp:182). Spatially streaming modifiers unsupported (DescriptorCache.cpp:475).

### PCG
- P/Experimental/PCGMeshPartitionInterop has nodes for get section, channel textures, texel sizes, grass types, query, write, sculpt-layer write, patch and projection spawners (Private/Elements/*.h). Epic skill docs are stubs: P/PCG/Skills/runtime-generation-setup/meshterrain/SKILL.md says "This recipe is intentionally unfinished" and "Do not assume Landscape texture nodes apply to MeshTerrain". The validation SKILL.md is also 14 lines (body not read).
- P/Experimental/PCGPrimitives_MeshPartitionInterop has no Source folder.

### Water
- P/Experimental/MeshPartitionWater has Lake, Ocean, River and Water modifiers (Public/*.h). Not read in depth.

### Notes for 2 km x 2 km
- 2 km at 1 m = 2000x2000 quads = 8M triangles; at the 500k default section limit that is about 16 sections. Fine by design, but the whole chain is editor and commandlet driven.
- Default channel texel 1 m means 2000x2000 texels per layer, tunable.
- Everything is experimental, with many TODOs in modifier and builder code.

## 2. Gaussian Splat

Plugin P/GaussianSplat: "Gaussian Splat asset and ES3.1+ rendering", EnabledByDefault false, experimental. Niagara modules have LoadingPhase None (not loaded by default).

### Asset and component (Source/GaussianSplat/Internal/)
- UGaussianSplat (BlueprintType, Experimental meta): GaussianSplat.h:27. NumSplats, Bounds, SHDegree, MaxSHDegree 0-3 per platform (:153), MinLOD (:146), bUseQuantizedFormat default true, MaxSplatsPerCluster 16-1024 default 64, LOD aggregation (:162-170). LOD levels and clusters exist (LevelOfDetailBuilder, ClusterBuilder).
- UGaussianSplatComponent (USceneComponent): GaussianSplatComponent.h:14. Asset, PointScaleFactor, OpacityScale, bInvertToneCurve plus strength and expand-gamut. AGaussianSplatActor: GaussianSplatActor.h:13.
- Python/Blueprint: grep finds no UFUNCTION in the plugin. Only reflected properties, so Python can set properties and spawn the actor, nothing more.

### Import (Source/GaussianSplatEditor/Private/)
- GaussianSplatFactory.cpp: formats ply and spz only (:805-806). PLY reads x,y,z, opacity, scale_0-2, rot_0-3 and SH (:661-671), assumed RH_RDF (:846). SPZ assumed RH_RUB (:837). .splat and .sog: NOT FOUND.
- Options: GaussianSplatImportOptions.h:34-44. ImportScale default 100 (metres to cm), coordinate space Automatic, SHMaxDegree.
- No georeferencing; placement comes from the component transform.

### Render path (Source/GaussianSplatSceneViewExtension/Private/)
- Not a scene proxy. A scene view extension adds a post-process callback at BeforeDOF (GaussianSplatViewExtension.cpp, SubscribeToPostProcessingPass), drawing splats over SceneColor.
- Pipeline: cluster cull, GPU radix sort by depth (sort key 16/20/24/32 bits, r.GaussianSplat.SortQuality), hardware rasterise by default (r.GaussianSplat.HardwareRasterization=1) or tiled compute. GaussianSplatRenderPipeline.cpp:42-135.
- Depth write: r.GaussianSplat.Depth default 0 = off; 1 hardware, 2 stochastic, 3 expected depth (:68-76). Stochastic and expected fall back to hardware on some platforms (:420-434).
- r.GaussianSplat default 1 (GaussianSplat/Private/GaussianSplatModule.cpp:15-19). Tone-curve inversion keeps SDR scan colors; ACES 2.0 inverse "not yet supported" (Component.h comment).
- Max splats: one GPU buffer, capped at 4 GiB (GaussianSplatBuilder.cpp:58-61) and by RHI MaxViewSizeBytesForNonTypedBuffer (GaussianSplatRenderResource.cpp:66-76). Strides: float 56 B, quantized 20 B, plus (SHDim-1) x 12 B float or x 4 B quantized (Shaders/Shared/GaussianSplatShared.h:35,41; RenderResource.cpp:49-57). My arithmetic: quantized SH0 about 214M splats, quantized SH3 about 53M, float SH3 about 18M. Importer rejects oversize (Factory.cpp:778-791). If the hierarchy does not fit, LOD levels are truncated (RenderResource.cpp:140-146).
- r.GaussianSplat.MaxSplatOverlap default 16 (RenderPipeline.cpp:42).
- Shadows, Lumen, lighting, collision: grep for shadow, Lumen, Collision finds nothing in the plugin, so splats look unlit, non-casting and non-colliding. This is absence of matches, not a doc statement.
- SceneCapture2D: grep finds no mention. The extension is an FWorldSceneViewExtension with only the base active check (ViewExtension.cpp:158-166), so captures in the same world probably run it, but nothing confirms that. Unknown, needs a spike.
- IsSupportedOn needs feature level ES3_1 or higher (GaussianSplatSceneViewExtensionRenderer.cpp:10).

## 3. Web
- https://dev.epicgames.com/community/learning/knowledge-base/nK7J/unreal-engine-introduction-to-mesh-terrain : fetch returned only the title (script-rendered). Not read.
- https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-8-release-notes : fetch returned only "Table of Contents" (script-rendered). Not read.
- No search snippets used. 5.9 release notes and roadmap not tried after those two failed.

## Verified by opening
- Both .uplugin files; GaussianSplat.h, GaussianSplatComponent.h, GaussianSplatFactory.cpp (formats, size gate), GaussianSplatViewExtension.cpp, GaussianSplatRenderPipeline.cpp (cvars, depth modes), GaussianSplatRenderResource.cpp, GaussianSplatBuilder.cpp, GaussianSplatShared.h (grep lines).
- MeshPartition.h, MeshPartitionDefinition.h, MeshPartitionCollisionComponent.h, MeshPartitionToolsetSubsystem.h, MeshPartitionHeightmapImporter.h/.cpp (parts), MeshPartitionHeightmapImportTool.h, MeshPartitionConvertTool.cpp, TexturePatchModifier.h (excerpts), WorldPartitionMeshPartitionBuilder.h (head), PCG meshterrain setup SKILL.md in full.
- TODO / unsupported grep over MeshPartition, MeshTerrainMode, PCG interop and Water sources.

## Not verified
- Mesh Terrain: how heightmap pixel maps to Z (MeshSize.Z assumed, not traced); Landscape-to-Mesh-Partition conversion (not found); packaged-build streaming; real triangle and memory cost at 2 km; Python driving of the texture patch; Mesh Terrain Mode UI beyond file names; Water modifiers; PCGPrimitives_MeshPartitionInterop; validation SKILL.md body.
- Splat: SceneCapture2D behavior; shadows and lighting at runtime; stability of depth modes 1-3; real PLY/SPZ import; Niagara splat modules; performance.
- Any 5.8 or 5.9 release-note or roadmap statement (pages did not render).
