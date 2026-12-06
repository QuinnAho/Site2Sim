---
updated: 2026-12-05
type: research
source: UE 5.9.0 engine source, shaders and plugin descriptors, the project's measured numbers in [[Tree Memory Budget]], file sizes of the installed packs. Nothing was run, no editor started, no asset opened. Paths are from the engine root.
---
# Geometry ground in UE 5.9 (research note)

Builds on [[Landscape Level Ground Cover (Engine)]], [[Grass and Plants by Cover Map]], [[Nanite Displacement and Tessellation]].

## Answer first

1. The grass system can do full geometric cover now. A variety is a static mesh, Nanite meshes are accepted, one density channel drives any number of varieties.
2. Memory is not the limit: 48 bytes per instance in GPU Scene, so 6.3 M resident instances is about 290 MiB. The limits are 65,536 instances per component, one component created per frame, 4.19 M visible Nanite clusters, and shadow cost. None measured.
3. A scanned patch about 1 m across needs 1.5 to 3 instances per m2 for full cover, not 20 to 60.
4. Landscape displacement is wrong only because the actor scale is (100, 100, Z). A uniform 100 would make it exact. Read from the shader, not run.
5. Python cannot count grass instances, tag grass components for custom depth, or run a grass bake. Checks read frames.

## Q1. Grass system at full cover

| Item | Finding | Source |
|---|---|---|
| Varieties per type | No limit, a plain array | `Engine/Source/Runtime/Landscape/Classes/LandscapeGrassType.h:176` |
| Types per material | 32 output pins. One weight map per type (1 byte per vertex), shared by its varieties, each with its own random stream | `Landscape/Classes/Materials/MaterialExpressionLandscapeGrassOutput.h:46`, `Landscape/Private/LandscapeGrass.cpp:3171-3175` |
| Per variety cap | 1000 per 100 m2 = 10 per m2 | `LandscapeGrassType.h:43-44`, `LandscapeGrass.cpp:2084` |
| Ceiling | 32 types x N varieties x 10 per m2. Hard caps: 16,777,216 instances in GPU Scene, 4,194,304 visible Nanite clusters | `Engine/Shaders/Shared/SceneDefinitions.h:15,22`, `Renderer/Private/Nanite/NaniteShared.cpp:63` |
| Nanite variety | Accepted. A HISM (`Foliage/Public/GrassInstancedStaticMeshComponent.h:10`) with a `Nanite::FSceneProxy` (`Engine/Private/HierarchicalInstancedStaticMesh.cpp:2856-2866`). Keeps a CPU copy of instance data, RAM only (`Engine/Private/InstancedStaticMesh.cpp:4618-4631`) | |
| GPU Scene per instance | 3 float4 = 48 B (compressed transforms, on for SM6), else 64 B | `Engine/Public/InstanceUniformShaderParameters.h:72-86`, `Engine/Config/Windows/DataDrivenPlatformInfo.ini:97` |
| Check, 19.5 MiB at 105,980 | 105,980 x 48 B = 4.85 MiB. The buffer grows in 16 MiB chunks (349,525 instances each), so 19.5 MiB is a step, not 193 B each | `Renderer/Private/GPUScene.cpp:143,997-1007` |
| Cull, LOD, scale | Start and end cull per variety, per instance on the GPU for Nanite (`Engine/Private/Rendering/NaniteResources.cpp:1729`). `MinLOD` only. Scale modes | `LandscapeGrassType.h:78-107` |
| Radius rule | Cells built within 1.3 x end cull, kept to 1.4 x. A component splits into up to 16 x 16 cells of at most 65,536 instances. Whole cells are built, so cell size sets what is resident | `LandscapeGrass.cpp:3029-3043` |
| Build pace | `grass.MaxCreatePerFrame` 1, `grass.MaxAsyncTasks` 4, `grass.MinTimeToKeepGrass` 5 s | `LandscapeGrass.cpp:114-194` |

Project layout: 16 x 16 components of 126 m (`pipeline/src/site2sim/frames/landscape_layout.py`). Above 4.1 per m2 per variety a component splits to 63 m cells.

## Q2. One instance that covers a lot

- Nothing blocks a 1 m patch with thousands of triangles. Clusters hold 128 triangles (`Engine/Shaders/Shared/NaniteDefinitions.h:21`), each mesh keeps one 32 KiB root page resident (`:56`), pool 512 MiB (`Engine/Private/Rendering/NaniteStreamingManager.cpp:56`).
- Dead Leaves meshes are 138 to 263 KB on disk, three per scan. Triangle counts not read.
- Alignment: height comes from the LOD0 grass height map (`LandscapeGrass.cpp:2641-2662`), steps of scale_z / 128 cm. On a lower landscape LOD a patch can float or sink. No engine bias. Lift the pivot 1 to 2 cm. Reasoned.
- Overlap: co-planar patches may z-fight. No engine fix. Try 3 varieties with pivot offsets 0, 1.5, 3 cm.
- Shadow thrash levers:
  - `cast_dynamic_shadow` off with `cast_contact_shadow` on gives contact-only (`LandscapeGrass.cpp:3206-3209`). Use for blades and small leaves.
  - No WPO on litter. For wind: `instance_world_position_offset_disable_distance` about 2000, Rigid invalidation. Static components cache pages (`r.Shadow.Virtual.Cache.FramesStaticThreshold` 100).
  - Pool: `r.Shadow.Virtual.MaxPhysicalPages` code default 2048 pages of 128 x 128 (`VirtualShadowMapDefinitions.h:13`). Overflow drops shadow (`Renderer/Private/VirtualShadowMaps/VirtualShadowMapCacheManager.cpp:735`), after `DynamicRes.MaxPagePoolLoadFactor` 0.85 biases resolution down. 2048 pages is 128 MiB, the measured pool is 512 MiB, so the live value is unknown.

## Q3. Real displacement of the surface

- Displacement is `(N - Center) x Magnitude x Fade` along `NormalClip` (`Engine/Shaders/Private/Nanite/NaniteRasterizationCommon.ush:661-680`). The normal is `mul(TangentZ, LocalToTranslatedWorld)`, not normalised (`NaniteVertexFactory.ush:373-377`). `NANITE_TESSELLATION_NORMALIZE` is a fixed 0 (`NaniteTessellation.ush:9`). The landscape module adds nothing to magnitude (`LandscapeRender.cpp:223, 4916`, fade fallback only).
- One local unit moves the point by S x n, S the actor scale. With (100, 100, 25) flat ground moves 25 and a wall 100: the measured 4x. UE-367789 not re-read.
- Fixes:
  1. Actor scale (100, 100, 100). S x n = 100 n, exact. Cost: height step 0.78 cm instead of 0.195 cm at Z 25, and a change to the height encoding (`pipeline/src/site2sim/frames/height_encoding.py`). Owner call.
  2. Keep Z 25, Magnitude = target cm / 25 (flat exact), mask walls by slope.
  3. No setting fixes it. Normalising needs a shader edit.
- Radius: no distance setting. Fade depth = `MaxDisp x LODScale x NonUniformScale.w / FadePixels`, `w` the largest scale axis (`NaniteRasterizationCommon.ush:555-575`). Magnitude 0.16 (4 cm at Z 25), 1080p, 90 degrees (LODScale about 540): full to 21.6 m at 4 px, gone by 86 m at 1 px. Per component: `OverrideMaterial` exists (`LandscapeComponent.h:456`), per-LOD overrides are "not effective on Nanite landscape" (`LandscapeProxy.h:493`). Not checked.
- Memory: 4.07 M vertices, 8.13 M triangles. Bytes per triangle not measured. Pools are fixed.
- Mesh terrain: cells are Nanite static meshes by default (`Engine/Plugins/Experimental/MeshPartition/Source/MeshPartitionEditor/Public/MeshPartitionStaticMeshTransformer.h:232`), plugin experimental. At scale 1, S is uniform: no fault. Python only makes a flat rectangle, so not a route now.

## Q4. Other routes

| Route | Status | Python | Density texture |
|---|---|---|---|
| PCG Static Mesh Spawner on GPU: writes instances into GPU Scene as `PCGProceduralISMComponent`, Nanite proxy supported (`Engine/Plugins/PCG/Source/PCG/Private/Components/PCGProceduralISMComponent.cpp:245-265`) | Plugin not beta or experimental. Culling cells "Experimental" (`PCGStaticMeshSpawner.h:131`) | Settings `EditAnywhere`. Not tried | Yes: texture and virtual texture interfaces, HLSL kernels |
| Epic's own GPU ground scatter graphs (`Engine/Plugins/Experimental/PCGBiomeCore/Content/Runtime/GroundScatter/`, HLSL point generators) | Experimental, off | Same | Landscape slope, RVT biome |
| Nanite assemblies: parts are not scene instances. `UNaniteAssemblyStaticMeshBuilder.AddAssemblyParts` is BlueprintCallable | Plugin experimental, off. `r.Nanite.AllowAssemblies` 0, read-only (`NaniteResources.cpp:126`). Part cap 262,144 | In principle | No. Bake a tile |
| Procedural foliage volume | No label. Seeded random spread, not a UFUNCTION to run (`Foliage/Public/ProceduralFoliageComponent.h:111`) | Place only | No |

## Q5. Sitting in the ground

- Variety `bCastContactShadow` and `r.ContactShadows` are on, but the sun's `ContactShadowLength` defaults to 0 (`Engine/Private/Components/LightComponent.cpp:470`). Try 0.02 to 0.05 (guess).
- `r.Lumen.ScreenProbeGather.ShortRangeAO` 1: AO at roots (`Renderer/Private/Lumen/LumenScreenProbeGather.cpp:299`).
- Variety `bAffectDistanceFieldLighting` false: keep. Capsule shadows do not apply to static meshes.
- VSM `r.Shadow.Virtual.NormalBias` 0.5: raise for acne on small leaves.

## Q6. Budget (8 GB card)

Headroom: stop 7.8 GiB = 7,987 MiB, highest reading 6,338 MiB, left 1,649 MiB, minus 25 percent = about 1,240 MiB. Fixed pools do not grow with instances.

Assumptions: end cull = R. Resident = worst-case cell-aligned area `(2 x 1.3 R + 63)^2`, 63 m cells. 48 B per instance. 5, 20, 60 per m2 = 1, 2, 6 varieties. One component per variety per cell.

| R m | per m2 | Drawn (pi R2 x d) | Resident | GPU Scene MiB | Comps |
|---|---|---|---|---|---|
| 30 | 5 | 14,137 | 99,405 | 4.6 | 5 |
| 30 | 20 | 56,549 | 397,620 | 18.2 | 10 |
| 30 | 60 | 169,646 | 1,192,860 | 54.6 | 30 |
| 60 | 5 | 56,549 | 239,805 | 11.0 | 12 |
| 60 | 20 | 226,195 | 959,220 | 43.9 | 24 |
| 60 | 60 | 678,584 | 2,877,660 | 131.7 | 73 |
| 100 | 5 | 157,080 | 521,645 | 23.9 | 26 |
| 100 | 20 | 628,319 | 2,086,580 | 95.5 | 53 |
| 100 | 60 | 1,884,956 | 6,259,740 | 286.5 | 158 |

- All nine fit. Add about 130 MiB for 8 scan materials (assumed 16 MiB each at 2K) and 5 MiB of meshes: worst row under 430 MiB.
- At 300 triangles per instance the drawn rows are 4 M to 566 M source triangles. Raster work is bounded by screen pixels, not by that.
- Visible clusters about drawn x 1 to 3: the R 100, 60 per m2 row is 1.9 to 5.7 M against 4.19 M. Treat it as over.
- 158 components at 1 per frame is under 3 s of creation, plus async build time (not in source). Not counted: Lumen, shadow raster, CPU RAM.
- Patch case: 2 per m2 at R 100 is 208,658 resident, 9.6 MiB.

## Q7. A check that the ground is geometry

Tools: toolset `SceneCaptureToolset.Capture`, modes `Normal`, `SceneDepth`, `VisualizeNanite` (sub-mode `Mask`), `Lit` (`Engine/Plugins/Experimental/Toolsets/SceneCaptureToolset/Source/SceneCaptureToolset/Private/SceneCaptureToolset.cpp:350-396`, `Engine/Source/Runtime/Engine/Private/NaniteVisualizationData.cpp:31-73`), 8-bit PNG. Or `SceneCapture2D` with a float target, `SCS_SceneDepth` (depth in R) and `SCS_Normal` (`EngineTypes.h:536-545`), read by `RenderingLibrary.read_render_target_raw`.

| Check | How | True fail | True pass |
|---|---|---|---|
| A. Nanite coverage | `VisualizeNanite` `Mask` (green Nanite, red not), landscape Nanite off. Green share of ground pixels at 20 degree pitch | flat material: red | cover: green high |
| B. Depth plane fit | `SCS_SceneDepth` float, unproject, plane fit per 64 x 64 tile, RMS and share above 1 cm | flat, even with a normal map: about 0 | geometry at 15 degrees: well above 0 |
| C. Normal variance | `SCS_Normal`. A normal map spreads as much as geometry, so only as a ratio to B | | |
| D. Stencil | `render_custom_depth` and stencil on a PCG or ISM component, `r.CustomDepth 3` (`Engine/Private/SceneUtils.cpp:17`) | none | cover |
| E. Shadow share | Same pose, cover shadows on and off, share of dark ground pixels | equal | differs |

D cannot tag grass components (engine-made). The agent editor draws no grass ([[Known]]): use the windowed editor. Each check needs one true pass and one true fail. None run.

## Build recipe (riskiest first)

1. Fixture: one 126 m landscape, one grass type, one Nanite leaf patch variety at density 200. Checks A and B in a windowed editor.
2. Half-zero density map. Green share follows the map.
3. Read GPU Scene MiB, `stat nanite`, `stat gpu` at R 30, 60, 100. Compare 48 B.
4. Z-fight: three varieties offset 0, 1.5, 3 cm, frame at 10 degrees.
5. Shadow: contact only against VSM casting (check E, pool warning).
6. Three blade varieties at 10 per m2, end cull 40 m. Repeat 3.
7. Uniform-scale-100 Nanite landscape, Magnitude 0.04. Wall depth against the height read-back.
8. Root contact: ShortRangeAO, sun contact length.
9. PCG GPU spawner on the same texture, R 60.
10. Assembly litter tile from Python (200 parts), placed by the grass system.
11. Wire the pipeline channels to types. 12. Card peak against 7,987 MiB.

## Ranked routes

Forest floor: (1) grass system, Nanite litter patch varieties (leaf scans, twigs, stones). (2) PCG GPU spawner, same maps. (3) Assembly litter tile placed by the grass system.

Lawn: (1) grass system, three solid blade clump varieties at 10 per m2. (2) PCG GPU spawner, near range. (3) Displacement on a uniform-scale landscape for fine relief.

## Not verified

Nothing was run. Scan triangle counts. Build time per grass cell. Lumen cost per Nanite instance. Shadow raster time. Live shadow pool size. Nanite landscape memory. `OverrideMaterial` on Nanite. Nanite against landscape z-fight. Python reach of PCG and assembly classes (names inferred). UE-367789 not re-read.
