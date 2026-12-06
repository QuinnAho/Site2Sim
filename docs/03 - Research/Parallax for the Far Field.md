---
updated: 2026-12-05
type: research
source: UE 5.9.0 source, shaders and shipped content on disk (headers, .ush and .usf, and the strings inside .uasset files, which hold the HLSL of Epic's material functions), plus the project's ground material step. Epic's 5.8 and 5.9 release notes could not be read. Nothing was run, no editor started. Paths are from the engine root.
---
# Parallax for the far field (research note)

Builds on [[Landscape Level Ground Cover (Engine)]], [[Nanite Displacement and Tessellation]], [[Geometry Ground in UE 5.9]], [[Ground Blending State of the Art]].

## Answer first

1. For 2 to 5 cm of relief, parallax is under one pixel past about 19 to 48 m for the person and at every drone height of 30 m or more. Past that, a normal map is enough. Parallax earns its cost only inside the near patch band.
2. Cheapest real option: `BumpOffset` (one texture tap, already in the ground step). Real POM costs up to MaxSteps+2 taps, and the engine has no shadow or Lumen support for either.
3. Seven layers: freeze the paint weights at the shaded pixel, pack the seven heights into two RGBA textures at one shared tiling, march once on that. Or skip the march and use one shared height.
4. No engine tool bakes a field of Nanite patches top-down. Nanite meshes cannot write a runtime virtual texture. A Nanite instance cuts hard at its end cull, with no fade.
5. Hand-off by colour, not by relief: the landscape under the patches carries the full look, so a patch popping changes relief only.

## Q1. What 5.9 ships

| Item | Finding | Source |
|---|---|---|
| `BumpOffset` node | `UV + camera_tangent.xy * (Height*Ratio - Ref*Ratio)`. One height tap. Pin names Coordinate, Height, optional HeightRatioInput. | `Engine/Source/Runtime/Engine/Private/Materials/MaterialExpressions.cpp:6053-6073` |
| `ParallaxOcclusionMapping` | Ray march, `while (i < MaxSteps+2)`, one `SampleGrad` per step. Saved in 5.0, unchanged. Shadow steps add taps. Own text: cost does not show in instruction count. | `Engine/Content/Functions/Engine_MaterialFunctions01/Texturing/ParallaxOcclusionMapping.uasset` |
| `MF_Coordinate_Parallax` | Same march, shared wrap sampler, `QualityBias`, `HeightStrength`, outputs POM UVs, Intersection Mask, PDO, World Position. No shadow term. Saved 5.7. | `Engine/Plugins/BaseMaterial/Content/Materials/Functions/MF_Coordinate_Parallax.uasset` |
| Epic's Substrate sample | `M_OpenPBR_OpaquePOM_Parent` calls `MF_Substrate_OpenPBR_Opaque` and the POM function. 36 `ML_*POM_Parent` layers with POM Intensity, MaxSteps, Quality, RefPlane. Shows POM and Substrate coexist. | `Engine/Plugins/BaseMaterial/Content/Materials/Parents/`, `.../Layers/` |
| New in the tree | `PixelDepthOffsetMode` (Legacy or Along Camera Vector). | `Engine/Source/Runtime/Engine/Classes/Engine/EngineTypes.h:418-430`, `Engine/Public/Materials/Material.h:1217` |

- Substrate: parallax only moves UVs, so any slab input fed from the shifted UVs works. Not a Substrate feature. The landscape layer blend still drops slabs (earlier note).
- PDO is not applied in shadow passes (`Engine/Shaders/Private/Nanite/NaniteRasterizationCommon.ush:713-716`). Virtual shadow maps never see the relief. PDO is skipped with Nanite tessellation (same lines, `!NANITE_TESSELLATION`), so PDO and displacement cannot share a material.
- The Nanite raster evaluates PDO and writes `Pixel.Depth` (`:714-716`). The shading pass runs the material again, so the march runs twice (second run inferred).
- Contact shadows are a screen-space ray cast on depth (`Engine/Shaders/Private/ScreenSpaceShadowRayCast.ush`). They should see PDO depth. Inferred.
- Self-shadow: the POM `Shadow` output, from one light vector, "will be obsolete once PDO" (its own text). Cheap fake only.
- No 5.8 or 5.9 parallax change found in source. Release notes not read.

## Q2. Seven blended layers

- The march wants one height function. Per step cost = taps for that function.
- Option A, frozen weights: read the seven paint weights once at the shaded pixel. Each step then computes `sum(w_i * h_i(uv))`. With seven separate textures that is 7 taps a step.
- Option B, packed heights (recommended): bake the seven heights into two RGBA textures at one shared tile size. A step is 2 taps and a dot with the weights. The packing is a build-time Python step. Needs one shared tiling, which the current seven Megascans do not have. Reasoned.
- Option C, one shared height: march on a single generic soil or gravel height, then use the one UV offset for all layers. 1 tap a step. Wrong where a layer's relief differs, but invisible under 1 px.
- A runtime virtual texture does not carry POM relief (flat top-down write, PDO off for RVT: `Engine/Shaders/Private/MaterialTemplate.ush:4757`). It can carry colour, normal, roughness, or a `WorldHeight` or `Displacement` type (`Engine/Source/Runtime/Engine/Public/VT/RuntimeVirtualTextureEnum.h:37-48`). Reading a `Displacement` RVT as the one combined height for the march is possible and one tap, but no Epic content does it. Not found.
- Epic's own content: `MF_Coordinate_Parallax` is used per layer in the BaseMaterial layers, each layer marching its own height. No blended-height march found in engine or plugin content.
- Landscape lets grass read an RVT (`LandscapeRender.cpp:1445`, writes). Nanite meshes do not write one: `bSupportsRuntimeVirtualTexture` is set only in `StaticMeshSceneProxy.cpp:252`, `BaseDynamicMeshSceneProxy.cpp:73` and `LandscapeRender.cpp:1445`, and `Nanite::FSceneProxyBase` (`Engine/Public/NaniteSceneProxy.h:226`) derives from the plain primitive proxy. Inferred.

## Q3. Distance bands

Setup: 1920 px wide, 90 degree horizontal view, so focal length f = 960 px. Relief depth d. Elevation angle a (ground seen at a from horizontal), slant distance Z, camera height h.

- Static offset, how far the relief moves a feature along the view direction: `n_px = f * d * cos(a) / Z`. Derived, not in an engine source.
- Person at h = 1.7 m, ground distance g: `n = f*d*g / (g^2 + h^2)`. For g much larger than h: `n = f*d/g`, so one pixel at `g = 960 * d` metres.

| Relief | at 30 m | 60 m | 100 m | 1 px at |
|---|---|---|---|---|
| 2 cm | 0.64 px | 0.32 | 0.19 | 19 m |
| 5 cm | 1.6 px | 0.80 | 0.48 | 48 m |
| 25 cm (rock) | 8 px | 4 | 2.4 | 240 m |

- Drone at height H: `n = f*d*sin(2a) / (2H)`. Peak at a = 45 degrees: `n = f*d / (2H)`.

| Relief | H = 30 m | 60 m | 120 m |
|---|---|---|---|
| 2 cm | 0.32 px | 0.16 | 0.08 |
| 5 cm | 0.80 px | 0.40 | 0.20 |

- Looking straight down the offset is 0. Past 6.25 cm of relief the drone reaches 1 px at 30 m (`H = 480 * d`).
- Motion parallax, two views a sideways step b apart: feature against its rim moves `f * b * d * sin(a) / h^2` px (person). For b = 0.5 m, d = 5 cm: 4.1 px at g = 3 m, 1.4 px at 10 m, 0.7 px at 20 m.
- Bands: person, relief under 5 cm: parallax to about 50 m, normal map past. Drone: normal map and roughness only. Rock-scale relief (20 cm and up): geometry, never parallax. Upscaling (TSR) blurs sub-pixel shifts, so under 1 px is also unseen.

## Q4. The hand-off

- Colour first. The landscape material under the patches carries the whole look, so a patch that drops out at its cull changes relief, not colour. The patches take the ground colour from an RVT sample at the pivot (earlier note), so colour matches by construction.
- Mean match as a fallback: build step measures mean linear albedo and mean roughness of the seven surfaces weighted by coverage, and scales the far layer to it. Check with frames (Q6).
- Cull: per-instance centre test `InstanceDrawDistSq` between min and max (`Engine/Shaders/Private/Nanite/NaniteCullingCommon.ush:452-461`). Hard cut, no dither or fade. Nanite shaders do not read `PerInstanceParams` (no hit in `Engine/Shaders/Private/Nanite/`), so `PerInstanceFadeAmount` is not usable on Nanite grass. Grass fade text: `LandscapeGrassType.h:57-65`.
- To hide the cut: end cull at 60 to 100 m where a patch is under 1 px of relief anyway, and let the landscape layer hold the colour. Parallax only on the landscape between.
- Bake tools. None bakes a field of meshes top-down.
  - HLOD builders (Instancing, MeshMerge, MeshApproximate, `Engine/Plugins/Editor/WorldPartitionHLODUtilities`) bake into the merged mesh UVs. `ULandscapeHLODBuilder` bakes the landscape's own material only (`Engine/Source/Runtime/Landscape/Private/LandscapeHLODBuilder.cpp`).
  - Runtime virtual texture streaming mips (`RuntimeVirtualTextureComponent.h:109`) only bake what can write the RVT, and Nanite cannot.
  - `UMaterialCacheVirtualTexture` is Experimental, per mesh in UV space (`Engine/Source/Runtime/Engine/Internal/MaterialCache/MaterialCacheVirtualTexture.h:18`).
  - What is left: an orthographic top-down Scene Capture 2D of the patch field, or a Python bake outside the engine. Inferred, not tried.

## Q5. Tessellation against parallax, mid distance

| | Nanite tessellation | BumpOffset or POM |
|---|---|---|
| Silhouette, shadows, Lumen | yes | no (PDO off in shadow passes) |
| Cost | about 2 ms strongly visible (forum, not Epic), dicing rate 3 on 8 GB | 1 tap, or up to MaxSteps+2 taps, doubled with PDO |
| Fades itself | yes, 4 px to 1 px of displacement | no, set by hand |
| Landscape | scale bug at (100, 100, 25) | works |
| Status | experimental | stable |

- Both die at the same distance: displacement fades to nothing at 1 px, parallax is under 1 px past the Q3 numbers. So pick by what the surface needs. Rock-scale relief and anything that must shadow: tessellation, once the scale bug is fixed. Flat litter and dirt under 5 cm: BumpOffset to about 50 m.
- Both cannot share PDO. A normal map is the default past the band.

## Q6. Check by frames

1. Fixed pose, sun fixed, two captures with a sideways step b = 0.5 m, camera 1.7 m high, 10 m from a marked stone.
2. Mark two points: the stone's rim (on the surface plane) and a pit bottom 5 cm lower. Measure the pixel gap between them in both frames.
3. Run on the same level with the parallax switch on and off.
4. True pass: gap changes by 1.4 px or more with the switch on (formula, Q3), and by under 0.3 px with it off. True fail: no difference between on and off, or a change with it off (the texture is sliding).
5. Also keep a flat control: a plane with the same material and the switch on. It must show 0 px of change, or the measure is picking up camera error.

## Q7. Build recipe, riskiest first

1. Prove the check first (Q6) on a flat plane and a one-layer plane. Names: capture by the existing frame tools. Inferred.
2. Keep `MaterialExpressionBumpOffset` (read, `height_ratio`, `reference_plane`) as the base. It is already in `step_ground_material.py:162-172`. Set `reference_plane` to 1 so all relief goes down.
3. Bound it by distance: multiply `height_ratio` by `saturate((50 - dist_m) / 15)`, `dist_m` from `MaterialExpressionPixelDepth` (inferred) over 100. Zero past 50 m.
4. Pack seven heights into two RGBA textures at one tiling (build step, new module, Python names inferred). Use as Option B for a march.
5. If BumpOffset is not enough: `MaterialExpressionMaterialFunctionCall` with `material_function` = `ParallaxOcclusionMapping` (read) or `MF_Coordinate_Parallax` (read, 5.7). Pins: Heightmap Texture, Heightmap Channel, Height Ratio 0.05, Min Steps 4, Max Steps 8, Reference Plane 1, UVs.
6. Leave PDO unwired to start. If wired, `pixel_depth_offset_mode` (inferred from `EngineTypes.h:418`).
7. Keep the landscape layer the full look. Patches read the RVT (`RuntimeVirtualTextureSample`, read, earlier note).
8. Set the grass end cull between 60 and 100 m by frames, not by guess.
9. Match mean colour and roughness in the build step. Check it with the Q6 pair.
10. Tessellation only after the scale fix is proven: `bEnableTessellation` (read, `Material.h`), `r.Nanite.DicingRate` 3.

## Not verified

Nothing was run. Epic's 5.8 and 5.9 release notes were not read (the page text did not load), so a new 5.8 or 5.9 parallax feature may exist. The saved HLSL strings of the POM functions were read, not their node graphs. Whether Nanite grass and meshes really cannot write an RVT (inferred from proxy classes). Whether the Nanite shading pass runs the PDO march a second time. Whether contact shadows see PDO depth. Step counts, cost in ms on the 8 GB card. The pixel formulas are derived and unchecked against a capture. Scene Capture as a patch bake. A Displacement RVT as a march height.
