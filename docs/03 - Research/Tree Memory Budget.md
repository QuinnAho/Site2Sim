---
updated: 2026-11-30
type: research
source: a research agent read the UE 5.9.0 engine source on disk and the pages linked below on 2026-11-30. Nothing was run in Unreal. [O] official page read, [S] engine source read (path from Engine/Source or Engine/Plugins, line), [F] forum, talk or press mention only.
---
# Tree memory budget: what holds GPU memory, and the levers

Asked: 47,520 trees peaked at 6,208 MiB in frames and 92,020 trees at 7,263 MiB on the 8 GB card, about 1,840 MiB of it held by other apps. The next layer could add 100,000 to 400,000 smaller trees. What holds the memory, and which lever comes first. Builds on [[PVE and Wind]] and the last section of [[Geo Plugin Prior Art]], and does not repeat them.

## 1. What holds GPU memory

Short answer: almost nothing here scales with the tree count by the book. Per instance the engine holds a few hundred bytes. The measured step of about 24 KiB per added tree (1,055 MiB over 44,500 trees) is not explained by the structs below. It is unexplained until section 6's measurement splits it.

| Owner | Scales with | What it holds | Source |
|---|---|---|---|
| Instance data (CPU array and GPU Scene) | instances | `FSkinnedMeshInstanceData`: one `FTransform3f` plus a `uint32 AnimationIndex`. Custom data is `NumCustomDataFloats` floats per instance. `PerInstancePrevTransform` is another transform per instance, only if `bHasPreviousTransforms` | [S] Engine/Source/Runtime/Engine/Classes/Components/InstancedSkinnedMeshComponent.h:32-60, 72-90, 118 |
| Bone transforms | assets, not instances | One batch per (asset, provider) pair, so all tile components of one variant share one region. Size is `UniqueAnimationCount x MaxTransformCount x 2` transforms (the 2 is current and previous). Our provider: `UniqueAnimationCount` = 8 yaw slices + the pool floor (floor default 0). `FCompressedBoneTransform` is a 3x4 matrix, since `USE_COMPRESSED_BONE_TRANSFORM` is 0 | [S] Engine/Source/Runtime/Renderer/Private/Skinning/SkinningSceneExtension.cpp:795, 1141-1172, 1330-1370; Engine/Plugins/Experimental/DynamicWind/Source/DynamicWind/Private/DynamicWindData.cpp:72-80; Engine/Shaders/Shared/SkinningDefinitions.h:5, 115-125; Engine/Source/Runtime/Engine/Private/SkinningSceneExtensionProxy.cpp:228-250 |
| Skinning headers | components | One `FSkinningHeader` per primitive (the buffer `HeaderDataBuffer`). Bone map, hierarchy and object-space buffers are shared inside a batch | [S] SkinningSceneExtension.h:132-155, 197-210 |
| Wind state | assets (elastic pool), plus one 8-byte slot per instance per frame | Pool buffers `DynamicWind.TrackSlots`, `HashTable`, `SlotBitmap`, `BendState`, `WorldState`, sized by the allocator. Budget is `DynamicWind.MaxActiveInstances` = 256 tracks per mesh (default), floor `MinActiveInstances` = 0. `DynamicWind.VisibleInstances` is `TotalInstances` x 8 bytes per frame (`uint InstanceId; uint bCanPromote`), so 92k trees is about 0.7 MB | [S] DynamicWindProvider.cpp:795-815, 3395-3440, 3590-3612, 3815-3822; DynamicWind/Shaders/Shared/DynamicWindCommon.h:366-370 |
| Nanite geometry | assets | Root pages of every Nanite asset stay resident. Streaming pool default 512 MB (`r.Nanite.Streaming.StreamingPoolSize`). Foliage and assemblies: [O] Epic says assemblies took one tree from 3.5 GB to about 29 MB on disk and about 36 MB to 2.7 MB streamed | [S] Engine/Source/Runtime/Engine/Private/Rendering/NaniteStreamingManager.cpp:56-60; [O] Nanite Foliage page |
| Nanite culling buffers | fixed | `r.Nanite.MaxCandidateClusters` 16M, `MaxVisibleClusters` 4M, `MaxNodes` 2M, `MaxVisibleAssemblyParts`. Fixed caps, not per instance | [S] Engine/Source/Runtime/Renderer/Private/Nanite/NaniteShared.cpp:39-80; NaniteFeedback.cpp:61 |

The tree proxy is `FNaniteInstancedSkinnedMeshSceneProxy` when Nanite is on (Engine/Source/Runtime/Engine/Private/InstancedSkinnedMeshSceneProxy.h:42-101).

Bone batch worked out (my arithmetic, bone count not read from our assets): the Nanite foliage example tree in [O] has 850 bones. 8 slices x 850 x 2 x 48 bytes = about 0.65 MB per variant, about 16 MB for 24 variants. Small.

Candidates for the unexplained step (not shown by any struct above): Nanite pages and shadow depth for more visible trees, Virtual Shadow Map pages, Lumen, and more instances passing the cull. Only a split by owner answers it.

## 2. World Partition: does it stream the tile actors out

- Spatially loaded actors load by distance to a streaming source. `AActor::bIsSpatiallyLoaded` is a bit on the actor, and the doc comment says the actor loads in range of any streaming source. [S] Engine/Source/Runtime/Engine/Classes/GameFramework/Actor.h:1324-1330.
- Runtime grid defaults. The older spatial hash grid: `CellSize` 12800 cm (128 m) and `LoadingRange` 25600 cm (256 m). [S] Engine/Source/Runtime/Engine/Public/WorldPartition/WorldPartitionRuntimeSpatialHash.h:225-235. The newer hash set partition (`URuntimePartitionLHGrid`): `CellSize` 25600 cm, and the code sets `CellSize = LoadingRange / 2` when the loading range is edited. [S] Engine/Source/Runtime/Engine/Public/WorldPartition/RuntimeHashSet/RuntimePartitionLHGrid.h:57; Private/WorldPartition/RuntimeHashSet/RuntimePartitionLHGrid.cpp:178. Which hash our level uses was not checked.
- So in a packaged build, a loading range of 256 m means trees beyond 256 m of the streaming source are not in memory at all, and the drone's distant forest would be empty unless the range is raised or HLOD fills it. The range can be tried live with `wp.Runtime.OverrideRuntimeSpatialHashLoadingRange` ([S] WorldPartitionRuntimeSpatialHash.cpp:134).
- Our tile is 256 m (`TREE_TILE_M`), larger than the 128 m default cell. A tile actor sits in one cell by its bounds or location, so the actor, not the cell, is the unit that loads. Not verified how a 256 m actor is placed in a 128 m grid.
- Editor. The brief assumed the editor loads everything. Our own run shows it does not: opened fresh, no tree tile was loaded, and after Load on the area volume 4 tiles and 2,300 trees were. [S] docs/05 - Log/Lane Notes/2e trees.md:223 and the loading note in tuning.py (SCATTER_AREA_LABEL). Editor loading is by user-loaded regions, not by distance. A commandlet that spawns actors keeps them in memory until it exits, whatever the flag.
- Not verified: that a PIE or packaged run of this level streams the tree tiles out. Nothing was run.

## 3. Levers

| Lever | 5.9 name | Expected effect | Source |
|---|---|---|---|
| Cull distance per component | `InstanceMinDrawDistance`, `InstanceStartCullDistance`, `InstanceEndCullDistance` (int cm), `SetCullDistances(start, end)` | Instances past the end distance are not drawn. Saves render work and Nanite pages. Does not free the instance data, which stays in GPU Scene. The Nanite proxy overrides `GetInstanceDrawDistanceMinMax` and `SetInstanceCullDistance_RenderThread`, so Nanite honours it | [S] InstancedSkinnedMeshComponent.h:97-106, 397-398; InstancedSkinnedMeshSceneProxy.h:30-33, 67-75 |
| Animation off in the distance | `AnimationMinScreenSize` (0 = global default, negative disables the cutoff), `r.Skinning.DefaultAnimationMinScreenSize` default 0.1 | Compute and bone writes only. [O] "disabled instanced meshes render like a fixed function static mesh (in bind pose)" | [S] InstancedSkinnedMeshComponent.h:93-96; SkinningSceneExtension.cpp:123; [O] Nanite Foliage page |
| LOD for skinned instances | `bUseGpuLodSelection` (default true) | Only applies when the mesh has more than 1 LOD, and for non-Nanite skin needs a unified bone map. Nanite assets pick detail by cluster, so it does little for us | [S] InstancedSkinnedMeshComponent.h:128-130; InstancedSkeletalMeshObject.cpp:28 |
| Nanite foliage switches | `r.Nanite.Foliage` (read-only, default 0), `r.Nanite.AllowAssemblies` (read-only, default 0), `r.Nanite.AllowVoxels`, per-mesh Shape Preservation Voxelize | Foliage and assemblies are what keep disk and streaming small. Turning them off raises memory. Keep on | [S] Engine/Source/Runtime/Engine/Private/Rendering/NaniteResources.cpp:109-135 |
| HLOD for instanced skinned meshes | `UHLODBuilderInstancing` | Supported. `UHLODBuilder::BatchInstances` batches `UInstancedSkinnedMeshComponent` by descriptor into `UHLODInstancedSkinnedMeshComponent`, so the HLOD is still the same skinned mesh, not a cheaper one. The instancing builder can filter by `MinimumExtent`, `MinimumArea` or `MinimumVolume`, which drops small trees from the far layer. The mesh-merge, simplify and approximate builders do not mention skinned meshes in their source | [S] Engine/Source/Runtime/Engine/Private/WorldPartition/HLOD/HLODBuilder.cpp:150-300; Engine/Plugins/Editor/WorldPartitionHLODUtilities/Source/Private/WorldPartition/HLOD/Builders/HLODBuilderInstancing.cpp:1-60; HLODInstancedSkinnedMeshComponent.h:11-34. `IsHLODRelevant` needs a non-movable, visible component with `bEnableAutoLODGeneration` ([S] InstancedSkinnedMeshComponent.cpp:1012-1042) |
| Static stand-ins | a static mesh (ISM or HISM) of the same tree, no transform provider | No wind, no skinning header, no bone batch, no wind pool. Wind is [S] only for skinned instances, per [[PVE and Wind]]. For trees under the canopy the sway is hard to see. No swap-at-distance API exists on one component: use two components with cull ranges that meet | [S] design reading, not an engine feature |
| Wind cost | `DynamicWind.Mode` 0 (parametric), `DynamicWind.MaxActiveInstances` (256), `DynamicWind.MinActiveInstances` (0) | Cuts wind compute and the per-asset pool. Small in memory | [S] DynamicWindProvider.cpp:359-364, 795-815 |
| Skinning buffer controls | `r.Skinning.Buffers.Defrag`, `r.Skinning.Buffers.TransformDataMinSizeBytes`, `r.InstancedSkinnedMeshes.ForceRefPose` | Defrag is on by default. `ForceRefPose` makes every instance a bind-pose mesh with no provider, which is a quick A/B for what the provider costs | [S] SkinningSceneExtension.cpp:44-110; InstancedSkinnedMeshComponent.cpp:50-59 |
| Engine PCG runtime generation | PCG generation modes (partitioned, hierarchical, runtime) | PCG output is split per cell for streaming. [O] says so. It places instances, it does not make them cheaper once placed | [F] Epic doc: PCG generation modes; a forum thread on hierarchical runtime generation, snippet only |

There is no console variable that caps animation memory directly. The only caps found are the Nanite pool size and the DynamicWind pool limits above.

## 4. What Epic's own samples do

- Nanite Foliage page [O]: one example tree is 41 million triangles with 12 unique assembly parts, 2,160 part instances and 850 bones. It says an experimental scene can render 500k instances of dozens of tree variants. Skinning: 100,000 bones updating cost about 0.1 ms of GPU, and animation stops below a screen size of 0.1 by default. Wind limits: global direction only, no collision. It calls the feature experimental and says to use caution when shipping. The page names the Witcher 4 tech demo forest as the reason assemblies exist. It gives no memory figure for skinning and no count of animated trees in that demo.
- Electric Dreams [O, snippet through search]: a 4 km by 4 km World Partition level with streaming disabled, called resource intensive. Our own dump of its stored scatter (0.007 trees per m2, 2.1 million instances in the full level) is in [[Electric Dreams PCG Graphs]]. Epic runs it in one piece with no streaming, on a larger card than ours.
- City Sample trees and the Witcher 4 demo counts: not found in a source. A talk would be the place to look (Unreal Fest 2025 Witcher 4 session): not opened.
- Pattern across what was read: assemblies keep each tree small, animation is switched off by screen size, and nothing found says how a 500k scene fits in a fixed card.

## 5. Proposed method

Order to try, cheapest and most likely first. Each step is its own measurement against section 6.

1. Measure first (section 6) on the 92,020-tree level, to see which owner grows with the count.
2. Put the new under-canopy trees on static Nanite meshes (HISM or ISM, one component per variant per tile) with no transform provider. They get no skinning header, no bone batch and no wind pool. Expected saving: all per-instance skinning and wind cost for the 100,000 to 400,000. Memory per instance saved is unmeasured.
3. Add `InstanceEndCullDistance` on the under-canopy components, starting at 150 m, tune after a flight pose. It saves render and Nanite page work, not instance data.
4. Keep the tall canopy trees skinned, and raise `AnimationMinScreenSize` on them to 0.2 and try `DynamicWind.Mode 0`.
5. If the packaged build is the target: set the runtime grid loading range from the drone's view range, and build an Instancing HLOD layer with `MinimumExtent` so far cells hold only large trees.
6. Last resort: fewer variants for the small trees (each variant is one bone batch and one Nanite root).

## 6. Cheapest measurement first

All names read in source. None run.

1. `stat SkinningSceneExtension` ([S] SkinningSceneExtension.cpp:20-40): header, bone transform, bone map, hierarchy, object-space buffer sizes and the allocator size, plus Num Primitives. This splits the skinning share.
2. `stat NaniteStreaming` ([S] NaniteStreamingManager.cpp:256-275): root pool, streaming pool and hierarchy sizes in MB. This splits Nanite geometry.
3. `rhi.DumpResourceMemory 40 Name=DynamicWind` and then with `Name=Nanite`, `Name=GPUScene` ([S] RHI.cpp:1054-1070, filters `Name=`, `Type=`, `summary`, `csv`). This splits the rest by owner.
4. `rhi.DumpMemory` for the totals ([S] RHI.cpp:126). Both RHI dumps sit inside a `#if` that may exclude shipping builds.
5. `r.InstancedSkinnedMeshes.ForceRefPose 1` at 92,020 trees, then read nvidia-smi: the drop is what the transform provider costs.
6. Run each at 47,520 and 92,020 trees and compare owners. The owner that grows by about 1,000 MiB is the lever.

Usable from editor Python with `unreal.SystemLibrary.execute_console_command`. A commandlet with `-AllowCommandletRendering` may not tick the scene extension for stat output: not checked, so run the first split in the editor or a game session.

## Measured, 2026-12-05 (run, x4 step 8)

Run in the editor on the 8 GB card, trees loaded and drawn, record `.runs/x4/memory/20261205T172829` on the dev PC. MB is the engine's MiB.

| Level | Pose | Unreal's own (LocalUsed) | Whole card | Nanite | Dynamic Wind | GPU Scene | Bone transforms |
|---|---|---|---|---|---|---|---|
| 92,020 trees | above 120 m | 4,461 | 5,337 | 1,137 | 40.6 | 19.5 | 48 |
| 92,020 trees | eye, forest floor | 4,730 | 5,881 | 1,137 | 40.5 | 19.5 | 48 |
| 47,520 trees | above 120 m | 4,862 | 5,779 | 1,137 | 40.5 | 18.5 | 48 |
| 47,520 trees | eye, forest floor | 4,830 | 6,024 | 1,138 | 40.5 | 18.5 | 48 |

- **Memory does not follow the tree count.** From 47,520 to 92,020 trees only GPU Scene moved, by 1 MiB. Nanite, Dynamic Wind and the skinning buffers are flat. So the 24 KiB per added tree of section 1 was not Unreal's own share: the old numbers were whole-card readings.
- **Fixed pools hold the card.** The ten largest resources on the 92,020 level from above: Nanite cluster page data 528, the virtual shadow physical page pool 512, Nanite candidate clusters 192, the shadow HZB pool 85, Lumen's radiance atlas 72, the virtual texture pool 65, three Lumen scene lighting targets at 64 each, Nanite visible clusters 64.
- **The levers are pool sizes, not instance counts:** the Nanite streaming pool, the virtual shadow page pool and Lumen's targets. Putting under-canopy trees on static meshes (section 5, step 2) saves little memory by this measure, though it may still save frame time.
- **Room for ground cover:** the highest card reading seen was 6,338 MiB with about 1,200 MiB held by other apps, against the 7.8 GB stop.
- **A crash to avoid:** setting `r.InstancedSkinnedMeshes.ForceRefPose 1` in the live editor at 47,520 skinned instances crashed 5.9.0 on an assertion in the skinning scene extension (object space buffer offset over 22 bits). The script no longer toggles it, so what the transform provider costs is still unmeasured.
- **Not measured:** a true peak (the watcher's log was empty), frame time, and a packaged build.

## Not verified

- The lines below date from before the run of 2026-12-05. The stat and RHI commands, and the filter names, are now proven.
- Anything run. No stat, dump or console variable was tried, and no Unreal process was started.
- The cause of the 24 KiB per tree step. The structs above do not explain it.
- The bone counts of our 24 PVE variants, so the bone batch size is an estimate.
- Which runtime hash our level uses, its cell size, and how a 256 m actor is placed in the grid.
- That the packaged build streams tree tiles out by distance.
- Whether the `rhi.DumpResourceMemory` filter names match our buffer names, and whether the dump compiles into the build used.
- GPU Scene instance stride in bytes (the shader struct was not found).
- Epic counts for the Witcher 4 demo, City Sample trees and Electric Dreams forest. The Unreal Fest talk was not opened.
- The instancing HLOD result on a skinned component in a built level.

## Sources

- [Nanite Foliage](https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-foliage) [O], read through a summarising fetch.
- [Electric Dreams environment](https://dev.epicgames.com/documentation/unreal-engine/electric-dreams-environment-in-unreal-engine) [O], search snippet only.
- [PCG generation modes](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-pcg-generation-modes-in-unreal-engine) [O], snippet only.
- [UE5.7 Nanite Foliage, character interaction](https://forums.unrealengine.com/t/ue5-7-nanite-foliage-character-interaction-support-and-future-direction/2698270) [F], seen in results, not opened.
- Engine source paths above, from the UE 5.9.0 install.
