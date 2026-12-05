---
updated: 2026-12-05
type: research
source: UE 5.9.0 engine source and shaders read where cited (Landscape, PCG, DynamicWind, PythonScriptPlugin, MaterialEditor), 5.8 diffed for the grass header and cvars, folder listings of the installed packs. Nothing was run, no editor started, no project asset opened. Paths are from the engine root
---
# Grass and plants by cover map (UE 5.9)

Feeds gp step 3, part 2. See [[Dynamic Grass and Ground Cover]], [[Landscape Material Grass and Water]], [[UE 5.9 PCG Scatter]], [[Tree Memory Budget]].

## Answer first

1. A cover map in the grass pins works. The grass bake is a full material pixel shader (`Engine/Shaders/Private/LandscapeGrassWeight.usf:91-93`), so a TextureSample is fine.
2. **A new map with the same material does not rebuild the grass maps.** The hash skips texture state (`Runtime/Landscape/Private/LandscapeGrassMapsBuilder.cpp:167`). Run `grass.FlushCache`.
3. **`grass_density` is per 10 m x 10 m (100 m2).** The header says 10 m2, the code divides cm2 by 1000 x 1000 (`LandscapeGrass.cpp:2084`). Default 400 is 4 per m2. Notes saying "per 10 m2" are 10 times off.
4. Weight is the keep chance: kept if `Weight >= random` (`:2442`, `:2505`). Instances = candidates x cover.
5. Python cannot run a grass bake, read a grass map or reach the Dynamic Wind subsystem. It can set cvars, run console commands, count grass components.

## 1. Grass output from a map

| Node (Python class) | Setting |
|---|---|
| `MaterialExpressionLandscapeLayerCoords` | `mapping_type` TCMT_XY, `custom_uv_type` LCCT_NONE, `mapping_scale` 2017, `mapping_pan_u`, `mapping_pan_v` 0.000247893 (0.5/2017) |
| `MaterialExpressionTextureSampleParameter2D` | `texture`, `mip_value_mode` TMVM_MIP_LEVEL, `const_mip_value` 0 |
| `MaterialExpressionLandscapeGrassOutput` | `grass_types`: `GrassInput(name, grass_type)`. Pin = `name` |

Wire `connect_material_expressions(coords, "", tex, "Coordinates")`, then `(tex, "R", out, "<name>")`. The map holds the bound (D-022), so skip the layer multiply: it squares the edge falloff.

- **UV, checked.** `TexCoords[0] = LocalPosition.xy + SectionBase`, in quads (`Shaders/Private/LandscapeVertexFactory.ush:369,569`; `LandscapeRender.cpp:2324`). LayerCoords divides by `MappingScale`, adds the pan (`Materials/MaterialExpressionLandscapeLayerCoords.cpp:79-88`). Actor scale and place do not enter. Assumes section base 0.
- **Half texel, checked.** The bake puts a pixel centre on each vertex (`LandscapeGrassWeightExporter.cpp:772`). Texel i centre is (i+0.5)/N, so `u = (vx+0.5)/N`. Row 0 must be vertex y 0.
- **Texture.** sRGB off, `TC_VECTOR_DISPLACEMENTMAP`, `TMGS_NO_MIPMAPS`, `never_stream`, nearest, clamp.
- **Pins.** Max 32 (`Materials/MaterialExpressionLandscapeGrassOutput.h:46`). 4 channels per pass, 2 go to height, so passes = ceil((N+2)/4) (`LandscapeGrassWeightExporter.cpp:1248`): 2 types 1 pass, 3 to 6 types 2. Memory 1 byte per vertex per type, 4 MB at 2017 x 2017. Empty types are stripped (`LandscapeGrass.cpp:1849`).
- **Speed.** The editor bakes 3 components per frame (`grass.GrassMap.MaxComponentsRendering`) and streams 1. The 2d probe saw no grass in 64 frames.
- **Game worlds** need baked data (`LandscapeGrass.cpp:3016`). The bake is C++ only (`ULandscapeSubsystem::BuildGrassMaps`).

## 2. LandscapeGrassType and GrassVariety

Defaults `LandscapeGrass.cpp:1495-1518`. All EditAnywhere, so `set_editor_property` works (only EditConst blocks, `PropertyAccessUtil.h:104`).

| Python name | Default | Note |
|---|---|---|
| `grass_density` | 400 | per 100 m2, max 1000 |
| `use_grid`, `placement_jitter` | true, 1 | else Halton |
| `start_cull_distance`, `end_cull_distance` | 10000, 10000 cm | start fades only with PerInstanceFadeAmount, 0 off. End culls |
| `min_lod` | -1 | -1 = the mesh's. No max LOD |
| `allowed_density_range` | 0 to 1 | weight window for this variety |
| `scaling`, `scale_x/y/z` | Uniform, 1 to 1 | Free or LockXY for Y, Z |
| `weight_attenuates_max_scale`, `max_scale_weight_attenuation` | false, 0.5 | scale falls with cover |
| `random_rotation`, `align_to_surface`, `align_to_triangle_normals` | true x3 | |
| `use_landscape_lightmap`, `affect_distance_field_lighting` | false, false | keep off |
| `receives_decals`, `cast_dynamic_shadow`, `cast_contact_shadow` | true x3 | |
| `shadow_cache_invalidation_behavior` | Auto | RIGID stops WPO invalidating shadows (`SceneTypes.h:224-234`) |
| `instance_world_position_offset_disable_distance` | 0 | 0 = never. Use about 2000 |

Type: `enable_density_scaling` true. Header equals 5.8. No collision. Seeds are a CRC of names and tile (`:3173`), so rebuilds repeat.

Cvars (`LandscapeGrass.cpp:90-210`): `grass.densityScale` 1, `grass.CullDistanceScale` 1 (FoliageQuality 0 to 3 sets density 0, 0.4, 0.8, 1, `Config/BaseScalability.ini:1015`), `grass.Enable` 1, `grass.MaxInstancesPerComponent` 65536, `grass.MaxCreatePerFrame` 1, `grass.MaxAsyncTasks` 4, `grass.GuardBandMultiplier` 1.3, `...DiscardMultiplier` 1.4, `grass.MinTimeToKeepGrass` 5 s, `grass.DisableDynamicShadows` 0. Commands: `grass.FlushCache`, `grass.DumpGrassData -full`.

## 3. Wind

- `SimpleGrassWind` (`Engine/Content/Functions/Engine_MaterialFunctions01/WorldPositionOffset/`). From its name table, graph unread: WindIntensity, WindSpeed, WindWeight (vertex colour or UV mask), AdditionalWPO. "Last WPO node." Direction input unknown. List pins: `mel.get_material_function_inputs(func)` (`MaterialEditingLibrary.h:875`).
- The Megascans pack ships `QMF_WindAnimation`, `QMF_WindGust`, `QMPC_GlobalFoliageActor`, `BP_GlobalFoliageActor` (listing). M_MS_Foliage is probably driven by that MPC. Inferred from names.
- List an instance: `mel.get_scalar/vector/texture/static_switch_parameter_names(mi)` (`:648-660`, includes parent). Parent graph: `mel.get_material_expressions(mat)`, then `material_function` on function calls and `collection`, `parameter_name` on `MaterialExpressionCollectionParameter`. If a wind switch exists, set it with `set_material_instance_static_switch_parameter_value`. An instance cannot add WPO.
- Shared wind: Dynamic Wind keeps direction in a render-thread provider (`Plugins/Experimental/DynamicWind/.../DynamicWindSubsystem.cpp:223`), no getter, no material node. `GetWorldSubsystem` is BlueprintInternalUseOnly, so Python has no handle (`PyGenUtil.cpp:2154-2161`). Keep one source in `tuning.py`, write it to our own MPC defaults for materials, and to Dynamic Wind by a route still to find.

## 4. PCG reads a density map

| Class | Pins | Properties |
|---|---|---|
| `PCGTextureSamplerSettings` ("Get Texture Data") | out `Out` | `texture`, `transform`, `use_absolute_transform`, `color_channel` (default Alpha), `filter`, `force_editor_only_cpu_sampling` |
| `PCGSampleTextureSettings` | `Point`, `BaseTexture` | `density_merge_function`, writes `$Color` |
| `PCGSurfaceSamplerSettings` | `Surface`, `Bounding Shape` | `apply_density_to_points`, `points_per_squared_meter`, `seed` |

- **Placement.** The data spans local -1 to 1. Not absolute means component transform x bounds half extent (`PCGTextureSampler.cpp:232-246`). Use absolute: location = origin + (N-1)/2 quads, scale x,y = N x quad / 2. Row 0 is low y. Texel centres sit at i+0.5 (`PCGTextureData.cpp:98-114,141`), so texel lands on vertex.
- **Thin by density, cheapest.** Surface Sampler (Surface = landscape, Bounding Shape = texture data of one channel, `apply_density_to_points` false). Density becomes cover and zero-cover points are never made (`:272`). Then Attribute Noise (Add, -1 to 0), then Density Filter lower 0.001. Kept share = cover. Random Choice is a fixed ratio, no fit.
- **Seed.** Cell seed from the context seed (`PCGSurfaceSampler.cpp:281`), noise from point `$Seed` (`PCGAttributeNoise.cpp:283`). Fixed seeds repeat.
- **CPU read order** (`PCGTextureData.cpp:1008-1052`): CPU copy, then editor bulk data of mip 0, then GPU readback. sRGB off, one mip, BGRA8 takes the bulk path, no GPU. One node holds about 65 MB at 2017 x 2017.
- **Process.** Main thread, polls each frame while the texture compiles (`PCGTextureSampler.h:172`). A non-ticking commandlet may hang, unproven.

## 5. Skinned Megaplants

- Listing: no `SM_` assets, 154 `SKM_`. No static meshes ship.
- Per instance a `FTransform3f` plus a `uint32` (`InstancedSkinnedMeshComponent.h:32-60`), about 44 to 64 B. Per asset a bone batch, 8 slices x bones x 2 x 48 bytes, about 38 KB at 50 bones. Wind 8 B per instance per frame.
- Caps: `instance_end_cull_distance`, `instance_min_draw_distance`, `animation_min_screen_size` (0 = global 0.1, negative off, `:90-95`). A 0.3 m plant is under 0.1 screen past a few metres, so aerial views are bind pose.
- Verdict: sane at 10,000 to 100,000, end cull up to 6000 cm, in tiles like `step_trees.py`.

## 6. Culling and scale on 8 GB

- Candidates per variety: `pi x R^2 x D / 100` (R m). D 400, R 100 m: 125,664. Built radius is 1.3 x end cull (`:3029`).
- Sub tiles per side: `clamp(ceil(sqrtMax/256), 1, 16)`, at most 65,536 instances each (`:3043`).
- Creation is 1 component per frame, 4 tasks (`:3149`): pop-in for a fast drone. Raise both.
- Levers: end cull, the two scale cvars, fewer varieties.

## Build recipe (riskiest first)

1. Fixture: one component, 64 x 64 vertices, a 64 x 64 RGBA PNG, R 255 on a 4 x 4 block, 0 elsewhere. Use a running editor, not the commandlet (grass needs ticks).
2. Import the texture (section 1 settings).
3. LayerCoords (scale 64, pan 0.5/64), texture sample, R to one Grass Output pin. Recompile.
4. Grass type, density 400, end cull 6000.
5. Raise `grass.GrassMap.MaxComponentsRendering` and `grass.MaxCreatePerFrame`, run `grass.FlushCache`, wait.
6. Count HierarchicalInstancedStaticMeshComponents on the landscape, read each instance position (names unverified).
7. PASS: about 4 per m2 x block area, all inside the block plus half a quad. FAIL: shifted or flipped.
8. Change one texel, re-import, `grass.FlushCache`. PASS: count changes.
9. Scale to 2017: scale 2017, pan 0.5/2017.
10. One grass type and pin per `grass_type` group, map only.
11. RIGID shadows, WPO disable 2000, no dynamic shadow for cover.
12. List the Megascans parameters and parent function calls (section 3).
13. One MPC (direction, speed) from `tuning.py`. `SimpleGrassWind` in our own grass material, or the Quixel switch.
14. PCG fixture: Get Texture Data (R, absolute transform) into Surface Sampler's Bounding Shape, Attribute Noise (Add -1 to 0), Density Filter 0.001 to 1, then the existing place and spawn chain.
15. PASS: points near rate x area x mean cover, same on rerun.
16. Four groups per image: 3 Get Texture Data nodes (about 195 MB) or one Sample Texture, then Maths Abs on `$Color.R` into `$Density`.
17. Megaplants as `InstancedSkinnedMeshComponent` tiles, end cull 6000, raised `animation_min_screen_size`.
18. Measure 10,000 then 100,000 plants (`stat gpu`). Frames to the owner.

## Not verified

- Nothing ran. Python names come from headers: enum spellings, `get_instance_transform` may be off.
- Bake time at 2017 x 2017. Sampler in a commandlet.
- `SimpleGrassWind` direction, M_MS_Foliage parameters, Megaplant bones and Nanite state (graphs unread).
- A Python route to the Dynamic Wind subsystem.
- Per-instance GPU bytes.
