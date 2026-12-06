---
updated: 2026-12-05
type: research
source: UE 5.9.0 engine source, plugin descriptors and the PCG plugin's own agent skills, diffed against the installed 5.8 tree (plugin descriptors and cvar names). Epic's release notes page read in part (see Release notes). Nothing was run, no editor or commandlet started. Paths are from the engine root.
---
# Engine features for the ground, 5.8 and 5.9 (research note)

Builds on [[Geometry Ground in UE 5.9]], [[Landscape Level Ground Cover (Engine)]], [[Dynamic Grass and Ground Cover]], [[Nanite Displacement and Tessellation]], [[Grass and Plants by Cover Map]]. The owner's steer: engine features first, experimental included, everything on Nanite.

## Answer first
1. `r.Nanite.Foliage=1`, already set, turns on Nanite assemblies and voxels too. They are OR-ed (`Engine/Source/Runtime/RenderCore/Private/RenderUtils.cpp:1558-1573`). The old worry that `r.Nanite.AllowAssemblies` is 0 and read-only does not block anything.
2. Epic ships a recipe for exactly our case: Generate Landscape Textures (height and grass maps) into a Custom HLSL point generator into the GPU Static Mesh Spawner, seen in the editor viewport (`Engine/Plugins/PCG/Skills/runtime-generation-setup/landscape/SKILL.md:16-47,95`). Our density channels are the grass maps.
3. PCGBiomeCore ground scatter cannot read our density textures. Its generators sample slope, noise and biome points, or a world-height RVT. Build our own graph from the recipe above.
4. A plugin or a cvar can be set from the command line with no project edit: `-EnablePlugins=`, `-ini:Engine:[SystemSettings]:cvar=value`. Read-only cvars are blocked from the console only, not from ini.
5. Nothing in 5.8 or 5.9 fixes the uneven landscape scale for displacement. New in 5.9: a Python landscape API, MeshPartition Python entry points, Dynamic Wind force and push components.

## Q3. Switches without editing project files
| Need | Flag | Source |
|---|---|---|
| Enable plugins | `-EnablePlugins=A,B`, also `-EnableAllPlugins`, `-ExceptPlugins=` | `Runtime/Projects/Private/PluginManager.cpp:1589-1623` |
| Disable plugins | `-DisablePlugins=A` | `PluginManager.cpp:1639` |
| Set an ini value | `-ini:Engine:[SystemSettings]:r.X=1,[Sec2]:Key=V`. Not in shipping builds | `Runtime/Core/Private/Misc/ConfigCacheIni.cpp:1729,2325-2339` |
| Whole ini file swap | `-iniFile=<path>` | `ConfigCacheIni.cpp:1729,1760` |
| Startup console file | `-cvarsini=<file>`, `[Startup]` section | `ConfigCacheIni.cpp:6997-7003` |
| Run commands after start | `-ExecCmds="a,b"` (console rules apply, so not for read-only) | `Runtime/Engine/Private/UnrealEngine.cpp:2551` |
| Read-only cvar at start | `ECVF_ReadOnly` means "cannot be changed from console. Changing from C++ or ini is still possible" | `Runtime/Core/Public/HAL/IConsoleManager.h:81-85` |

Caution: the ini history helper logs "Failed to change Readonly CVAR" on a re-apply (`Runtime/Core/Private/Misc/ConfigUtilities.cpp:554`). Whether `-ini:` on a read-only cvar sticks was not run. Prove it on a fixture. A mesh built under a different `r.Nanite.Foliage` has a different DDC key (`Developer/NaniteBuilder/Private/NaniteBuilder.cpp:138-148`), so switch it for a whole run, not mid-run.

## Inventory: Nanite
| Feature | Added | Label as written | Switch | Python reach |
|---|---|---|---|---|
| Nanite Foliage (umbrella) | 5.7 or older | "Nanite Foliage (Experimental)", `Runtime/Engine/Classes/Engine/RendererSettings.h:1571` | `r.Nanite.Foliage` 0, read-only (`Runtime/Engine/Private/Rendering/NaniteResources.cpp:121`) | project setting |
| Assemblies | 5.6 or 5.7, changed | plugin `NaniteAssemblyEditorUtils` "Experimental", off | `r.Nanite.AllowAssemblies` 0 ro (`:127`), or Foliage | `UNaniteAssemblyStaticMeshBuilder` BlueprintCallable (see 4a) |
| Voxels | same | none | `r.Nanite.AllowVoxels` 0 ro (`:133`), or Foliage | `MeshNaniteSettings` (see 4b) |
| Skinned meshes | older | none | `r.Nanite.AllowSkinnedMeshes` 1 ro (`:109`) | n/a |
| Curves, translucency, work graph | | none | `AllowCurves` 0, `AllowTranslucency` 0, `AllowWorkGraphMaterials` 0, all ro (`:91-139`) | n/a |
| Masked materials | older | none | `r.Nanite.AllowMaskedMaterials` 1, live (`:146`) | cvar |
| Translucent materials, translucent shadows | 5.9 (not in 5.8) | none | `r.Nanite.AllowTranslucentMaterials` 0 (`:158`), `r.Nanite.TranslucentShadows` | cvar |
| Tessellation, displacement | older | page says Experimental | `r.Nanite.Tessellation` 1 (`Renderer/Private/Nanite/NaniteCullRaster.cpp:96`) | material `enable_tessellation`, `displacement_scaling`, `displacement_fade_range` (`Runtime/Engine/Public/Materials/Material.h:503-507,588`) |
| Pre-displaced meshes | older | plugin `NaniteDisplacedMesh` "Beta", off | plugin | not read |
| Niagara Nanite renderer | | plugin `NiagaraNanite` "Experimental", off | plugin | not read |
| Per-instance occlusion queries | | "EXPERIMENTAL", `ECVF_Preview` | `r.InstanceCulling.OcclusionQueries` 0 (`Renderer/Private/InstanceCulling/InstanceCullingOcclusionQuery.cpp:28-32`) | cvar |
| Reserved streaming resources | | "EXPERIMENTAL" | `Engine/Private/Rendering/NaniteStreamingManager.cpp:191` | cvar |

## Inventory: landscape, PCG, vegetation, wind
| Feature | Added | Label | Switch | Python reach |
|---|---|---|---|---|
| Landscape script API | 5.9 (absent in 5.8) | `UE_EXPERIMENTAL(6.0)`, "may change without deprecation" | none, always loaded | `ULandscapeEditorSubsystem`: `CreateLandscape`, `Get/SetHeightmapData`, `Get/SetWeightmapData`, edit layers, import and export (`Editor/LandscapeEditor/Public/LandscapeEditorSubsystem.h:30-324`) |
| Landscape grass | no new cvar in 5.9 (name diff) | none | `grass.GrassMap.UseRuntimeGeneration` 0 (`Runtime/Landscape/Private/LandscapeGrassMapsBuilder.cpp:45`) | cvar |
| Landscape Nanite | older | none | `landscape.RenderNanite` 1, `r.Landscape.AllowNanitePerClusterDisplacementDisable` 1 (`LandscapeRender.cpp:223`) | cvar |
| PCG GPU | 5.7, changed | plugin not labelled. Epic's page says Beta | `pcg.GraphExecution.GPU.Enable` true (`Plugins/PCG/Source/PCG/Private/Graph/PCGGraphCompiler.cpp:32`) | settings `bExecuteOnGPU` EditAnywhere (`PCGSettings.h:688`) |
| PCG culling cells | 5.7 | "Experimental" | `bSetupCullingCells` false, `CullingCellSize` 2048, min 64 (`PCG/Public/Elements/PCGStaticMeshSpawner.h:131-136`) | EditAnywhere, protected |
| PCG runtime generation | older | none | `pcg.RuntimeGeneration.Enable` true (`PCG/Private/RuntimeGen/PCGRuntimeGenScheduler.cpp:63`) | component |
| PCG instance occlusion | 5.9 | none | `pcg.ProceduralISM.AllowInstanceOcclusionQueries` 1 | cvar |
| PCG Python and graph tools | | `PCGPythonInterop` "Beta"; `PCGToolset` "Experimental" | plugins, off | `PCGToolset`: `CreateGraph`, `SpawnGraphInstance`, `ExecuteGraphInstance`, `RunPCGInstantGraph` |
| PCG Nanite assembly builder node | 5.7 or 5.9 | "[EXPERIMENTAL]" (`PCGNaniteAssemblyStaticMeshBuilder.cpp:31`) | plugin `PCGNaniteAssembliesInterop`, off | node |
| PCG FastGeo, MeshPartition, Biome interops | | "Experimental", off | plugins | not read |
| PCGBiomeCore, PCGBiomeSample | | "Experimental", off | plugins | graphs |
| PVE | older. Python API new in 5.9 | "Experimental", off | plugin | `UProceduralVegetationEditorSubsystem` PythonCallable (`ProceduralVegetationEditorSubsystem.h:130-268`) |
| Dynamic Wind | older. Force and push components new in 5.9 | "Extremely experimental dynamic wind support for Nanite foliage" | plugin | `UDynamicWindForceComponent` (sphere), `UDynamicWindPushCapsuleComponent` (deflects bones on overlap), BlueprintCallable setters |
| MeshPartition, MeshTerrainMode | older | "Experimental" | plugins | see 4f |
| VirtualHeightfieldMesh | old | "Experimental" | plugin | not read |
| FastGeoStreaming | | "Experimental" | plugin | not read |

## Inventory: materials, lighting, automation
| Feature | Label | Switch |
|---|---|---|
| Substrate | none | `r.Substrate` (project: on). Layer support "(Experimental)", rough refraction "(Experimental)" (`RendererSettings.h:1324,1352`) |
| MegaLights | "Experimental feature". Needs hardware RT, no directional light (`RendererSettings.h:657-659`) | `r.MegaLights.EnableForProject` |
| Lumen World Cache, LumenPT | new in 5.9. Hardware RT path | `r.Lumen.WorldCache.Supported` false, ro (`Renderer/Private/Lumen/LumenWorldCache.cpp:28-38`) |
| VSM soft shadow for the sun | new in 5.9 | `r.Shadow.Virtual.ProjectionMethodDirectional` 0 SMRT, 1 SPCSS (`VirtualShadowMaps/VirtualShadowMapProjection.cpp:118-123`) |
| Heterogeneous volumes, OIT | "(Beta)", "(Experimental)" (`RendererSettings.h:1200,1398`) | `r.HeterogeneousVolumes`, `r.OIT.SortedPixels` |
| MCP server and all toolsets | "Experimental". On by default in 5.9, off in 5.8 (descriptor diff) | plugins `ModelContextProtocol`, `AllToolsets` |
| Toolsets for us | "Experimental" | `SceneCaptureToolset`, `ConsoleToolset` (`SetCVarValue`), `ConfigSettingsToolset`, `PluginToolset` (`SetPluginEnabled` edits the project), `PerfToolset` (`TriggerGPUProfile`, `GetStatCounters`), `PCGToolset` |
| Python | `PythonScriptPlugin` "Beta" | plugin |

## 4a. Assemblies
- Build: `UNaniteAssemblyStaticMeshBuilder.BeginNewStaticMeshAssemblyBuild(params)`, `AddAssemblyParts(mesh, transforms)`, `FinishAssemblyBuild` (`Plugins/Experimental/NaniteAssemblyEditorUtils/Source/NaniteAssemblyEditorUtils/Public/NaniteAssemblyStaticMeshBuilder.h:26,39,49`). Needs the plugin and `r.Nanite.Foliage` or `AllowAssemblies`. It sets Nanite on for the target (`...Private/NaniteAssemblyStaticMeshBuilder.cpp:81`).
- Limits: 65,535 parts per mesh (`Engine/Shaders/Shared/NaniteDefinitions.h:120-121`). A part cannot itself be an assembly (`NaniteAssemblyBuilder.h:201-204`). Visible parts in a view: `r.Nanite.MaxVisibleAssemblyParts` 262,144, not read-only, hard cap 2^24 - 1 (`Renderer/Private/Nanite/NaniteShared.cpp:87-95`, `NaniteDefinitions.h:123-124`). The earlier "cap 262,144" was the view cap, not the per-mesh cap.
- As a grass variety or PCG spawner mesh: no assembly check found in `InstancedStaticMesh.cpp` or `HierarchicalInstancedStaticMesh.cpp` (search came back empty). Treated as allowed. Not run.

## 4b. Foliage settings on a plain static mesh
`r.Nanite.Foliage` changes nothing for a plain mesh except the build key and the two support flags above. Per-mesh settings in `FMeshNaniteSettings` (`Runtime/Engine/Classes/Engine/EngineTypes.h:3286-3391`), all BlueprintReadWrite, set through `StaticMeshEditorSubsystem.get_nanite_settings` and `set_nanite_settings` (`Editor/StaticMeshEditor/Public/StaticMeshEditorSubsystem.h:217,226`):
| Python field | Meaning | Default |
|---|---|---|
| `shape_preservation` | NONE, PRESERVE_AREA ("legacy foliage technique"), VOXELIZE (`EngineTypes.h:3272-3280`) | NONE |
| `voxel_ndf`, `voxel_opacity`, `num_rays`, `voxel_level`, `ray_back_up` | voxel build | 0, 0, 64, 0, 0 |
| `keep_percent_triangles`, `trim_relative_error`, `position_precision` | size and quality | 1, 0, auto |
| masked | material blend mode. Cvar `r.Nanite.AllowMaskedMaterials` 1 | |

Voxels are used only if `NaniteVoxelsSupported()` (`RenderUtils.cpp:1567`). Nothing says voxels suit a 1 m ground patch. Reasoned.

## 4c. Displacement on an even-scale instance
Supported by the code read. The fade scale is per instance: `InstanceData.NonUniformScale.w` (`Engine/Shaders/Private/Nanite/NaniteRasterizationCommon.ush:559-563`). Fade start and stop are in pixels, set on the material. A uniform-scale instance has S equal on all axes, so the 4x wall error does not arise. Cvars: `r.Nanite.Tessellation` 1, `r.Nanite.DicingRate` 2, `r.Nanite.MaxPixelsPerEdge` 1 (see [[Nanite Displacement and Tessellation]]). Not shown on a grass variety. Not run.

## 4d. PCG GPU
- Reads a texture: yes. Data interfaces for texture, texture array, virtual texture and landscape (`PCG/Private/Compute/DataInterfaces/PCGTextureDataInterface.cpp`, `PCGVirtualTextureDataInterface.cpp`, `PCGLandscapeDataInterface.cpp`). Node `Get Texture 2D Array Data` (`PCG/Public/Elements/PCGGetTexture2DArrayData.h`).
- Spawns Nanite meshes: the proxy supports it (`PCGProceduralISMComponent.cpp:245-265`, from the earlier note).
- In the editor viewport: Epic's recipe says start in the editor with the viewport as generation source (`SKILL.md:95`). Not run.
- GPU-capable nodes: CopyPoints, CullPointsOutsideActorBounds, DataNum, NormalToDensity, SkinnedMeshSpawner, StaticMeshSpawner, TransformPoints, WorldRaycast, MetadataPartition, plus Custom HLSL (header search for `DisplayExecuteOnGPUSetting`).
- Culling cells: the renderer drops whole cells early on the CPU. Epic's low-end skill: start at 2048 cm, measure (`runtime-generation/low-end-devices/SKILL.md:18`).
- PCGBiomeCore ground scatter (`Plugins/Experimental/PCGBiomeCore/Content/Runtime/GroundScatter/`): `PointGeneratorLS` and `PointGeneratorRVT` make a grid, density from slope and noise; the RVT one samples `WorldHeightRVT`. Biome choice reads `TileBiomePoints` (BiomeID) and `BiomeAssets` (Mesh, Weight). Read from uasset strings. No density texture input. To use our maps, copy the shape into our own graph.

## 4e. Also new
Per-instance occlusion queries, PCG's agent skills with a landscape grass recipe, Dynamic Wind push capsules (the older "no collision" line is out of date), the Landscape script API.

## 4f. Landscape scale and MeshPartition
- No 5.8 to 5.9 change to Nanite landscape displacement found: the Landscape cvar name diff shows none, and `LandscapeRender.cpp:223` is unchanged in kind. Source not diffed line by line.
- MeshPartition: "Experimental". Python: `UMeshPartitionToolsetSubsystem.CreateRectangleMeshPartition(size, resolution, sections, ...)`, `GetModifiersAffectingBounds`, `IsModifierPreviewBuildPending` (`Plugins/Experimental/MeshPartition/Source/MeshPartitionEditor/Public/MeshPartitionToolsetSubsystem.h:53,71,80`). The texture patch modifier has a `HeightChannel` input, EditAnywhere (`.../Modifiers/MeshPartitionTexturePatchModifier.h`). So height from a texture may be scriptable, which the older note ruled out. Whether a script can fill it was not read. Epic's meshterrain PCG skill says "To be authored" (`runtime-generation-setup/meshterrain/SKILL.md:12`).

## Release notes
- Epic's page at the 5.9 URL, read in part: its text says it covers 5.8. From the web, 5.8: PVE "Experimental", Mesh Terrain "Experimental", MCP server "Experimental", Lumen Lite "Beta", Fog Screen Space Scattering "Experimental", Substrate NPR "Experimental", MegaLights "Production Ready", PCG GPU scatter "same range as landscape GPU grass".
- Source disagrees on MegaLights: 5.9 tooltip says "Experimental feature" and needs hardware RT. Source wins.

## Ranked for us
Use now:
1. `r.Nanite.Foliage=1` stays. It already gives assemblies and voxels.
2. Grass system with Nanite varieties (known).
3. `-EnablePlugins=` for the experimental plugins on a fixture run, so the project file stays clean.
4. Landscape script API for heights and weights, if the owner wants fewer custom paths. Experimental, may change.
Try on the fixture:
1. Epic's PCG landscape grass recipe, our density channels as grass maps, GPU spawner, culling cells at 2048.
2. Assembly litter tile via `UNaniteAssemblyStaticMeshBuilder`, as a grass variety.
3. Displacement on an even-scale Nanite patch variety.
4. `r.InstanceCulling.OcclusionQueries=1` for dense cover.
5. MeshPartition with a texture patch height, uniform scale.
6. `shape_preservation` VOXELIZE on leaf patches.
Not for us: MegaLights, Lumen World Cache, PCGBiomeCore as is, Niagara Nanite, GaussianSplat.

## Not verified
Nothing was run. `-ini:` on a read-only cvar. Assembly as a grass variety. Displacement on a grass variety. PCG GPU in the editor viewport. MeshPartition height fill from Python. Landscape displacement fixes by line diff. Release notes for 5.9 and most of 5.8. Label of PCG GPU beyond the descriptor. NaniteDisplacedMesh, NiagaraNanite, VirtualHeightfieldMesh internals.
