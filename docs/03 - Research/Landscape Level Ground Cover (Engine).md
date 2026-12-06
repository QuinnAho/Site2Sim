---
updated: 2026-12-05
type: research
source: the UE 5.9.0 source, shaders and shipped content on disk (headers, .usf and .ush, plugin descriptors, and the strings inside .uasset files, which hold the HLSL of Epic's material functions). Nothing was run, no editor was started. Paths are from the engine root.
---
# Landscape-level ground cover from the engine (research note)

Why: D-061, flat ground, no random spread, one technique per region, driven by site data. Builds on [[Nanite Displacement and Tessellation]], [[Ground Blending State of the Art]], [[Landscape Material Grass and Water]], [[Grass and Plants by Cover Map]].

## Answer first

- No engine feature does shell moss or fur on a Landscape. Parallax occlusion mapping (POM) is the one real depth tool that works on a Landscape and can be built from Python. It is a material function, no C++.
- PDO is off in every shadow pass and Lumen traces the heightfield, so POM relief shows in the main view only. The ray march runs twice (prepass and base pass).
- Runtime virtual textures (RVT) are the way for grass to take the ground colour. Grass only reads them, so the "static meshes only" limit does not bite.
- Nanite landscape displacement stays the weakest route (scale bug in 5.9).

## Q1. Parallax occlusion mapping

| Item | Finding |
|---|---|
| Function | `Engine/Content/Functions/Engine_MaterialFunctions01/Texturing/ParallaxOcclusionMapping.uasset`. Variants beside it: `_BoundedUVs` (UV box, mask when the ray leaves it), `Parallax_For_Bomb`, `TextureBomb_SingleSample_POM`. |
| Inputs | Heightmap Texture (Texture Object), Heightmap Channel (default alpha), Height Ratio (depth over width, "typically 0.05 to 0.1"), Min Steps (looking down), Max Steps (glancing), Reference Plane (1 or more: all relief goes down), UVs, Light Vector (tangent space), Shadow Steps, Shadow Penumbra, Render Shadows (static switch, off by default), Use World Coordinates, manual texture size (PDO only). |
| Outputs | Parallax UVs, Offset Only, Pixel Depth Offset, World Position, Shadow, Tangent Light Vector. |
| Loop | Custom HLSL: `while (i < MaxSteps+2)`, one `SampleGrad` per step, linear interpolation at the hit. Shadows add `ShadowSteps` taps. Instruction count will not show the cost (its own text). |
| Height source | One texture, one channel, one UV. A blend of layer heights with different tilings cannot go through it. Use the single leaf layer only, or a Custom node summing weighted taps per step (cost times layers). |
| Landscape | Works. Per-pixel tangent basis comes from the heightmap normal (`Engine/Shaders/Private/LandscapeVertexFactory.ush:381-400`). Feed it `LandscapeLayerCoords` or world XY. |
| Newer variant | `Engine/Plugins/BaseMaterial/Content/Materials/Functions/MF_Coordinate_Parallax.uasset` (saved 5.7, plugin Beta). Inputs include HeightTex, HeightStrength, Reference Plane, MaxSteps, QualityBias. Outputs UVs, mask, PDO. Shared wrap sampler. No shadow term. Wrapped as `MF_ResolveCoordinateFrame_*_POM` and `*_DitherPOM` (noisy ray start), incl. Triplanar. No contact refinement, relief or cone stepping ships. `BumpOffset_Advanced` is one tap. |
| PDO | Works in the base pass of a Landscape. Off for RVT writes (`Engine/Shaders/Private/MaterialTemplate.ush:4757`). Only pushes away from the camera (clamp, `:4835`). Needs the prepass pixel shader (`Engine/Source/Runtime/Renderer/Private/DepthRendering.cpp:172`, `DepthOnlyPixelShader.usf:47-53`), so the march runs there too. |
| Shadows, Lumen | PDO is disabled in shadow passes, "has always been disabled" (`Engine/Shaders/Private/Nanite/NaniteRasterizationCommon.ush:713-716`). `ShadowDepthPixelShader.usf` has no PDO. Virtual shadow maps never see relief. The Shadow output fakes self shadow from one light vector. Lumen traces the landscape as a heightfield (`Renderer/Private/Lumen/LumenHeightfields.cpp`), so no relief in GI. |
| Python | Yes. `MaterialExpressionMaterialFunctionCall` with `material_function`, connect pins by name. A Custom node is scriptable too (Code, Inputs, AdditionalOutputs are EditAnywhere, `Engine/Source/Runtime/Engine/Public/Materials/MaterialExpressionCustom.h:78-97`). |
| Cost | Taps = view steps (+2) + shadow steps + 1, then layer taps. Doubled by PDO. |

## Q2. Displacement in 5.9

- Settings: `bEnableTessellation` (`Engine/Source/Runtime/Engine/Public/Materials/Material.h:587`), `DisplacementScaling`, `DisplacementFadeRange` (:503-508). Landscape: `bEnableNanite` (default false, `Landscape/Classes/LandscapeProxy.h:489-511`). Switch `r.Nanite.Tessellation`, default 1 (`Renderer/Private/Nanite/NaniteCullRaster.cpp:96`). No "experimental" tag on these in the headers. The only one found is on `r.Nanite.Foliage` (`RendererSettings.h:1571`).
- The Z scale bug is in the 5.9 source: `(N - Center) * Magnitude * Fade` along `NormalClip` (`NaniteRasterizationCommon.ush:661-680`), normal from a plain direction transform (`NaniteVertexFactory.ush:366`), and the normalise path is compiled out (`NaniteTessellation.ush:9`). The Landscape module only handles the per-cluster fade fallback (`LandscapeRender.cpp:223`, `:4916`) and does not scale magnitude.
- PDO is skipped with tessellation (`NaniteRasterizationCommon.ush:715`).
- Since 5.5: not diffed (no older source on disk). New in the tree: RVT `Displacement` type, `PixelDepthOffsetMode`.
- Other: `Plugins/Experimental/VirtualHeightfieldMesh` (experimental, off, replaces the landscape draw). `NaniteDisplacedMesh` (Beta, off, static meshes only). No landscape detail mesh feature found.

## Q3. RVT with a Landscape

- Landscape: `RuntimeVirtualTextures` array, `VirtualTextureRenderPassType` (`LandscapeProxy.h:625-663`). Needs `r.VirtualTextures` on (`RendererSettings.h:413`, project does not set it).
- Writing: a `RuntimeVirtualTextureOutput` node (pins BaseColor, Specular, Roughness, Normal, WorldHeight, Opacity, Mask, Displacement, Mask4). One RVT holds one content type (`Engine/Public/VT/RuntimeVirtualTextureEnum.h:37-48`): colour + normal + roughness (BC1 + BC3, 1.5 bytes a texel, `RuntimeVirtualTexture.cpp:443-480`), or World Height, or Mask4. No type has colour, normal and height together. Use two or three RVT assets (the array allows it).
- Reading: a `RuntimeVirtualTextureSample` node (`MaterialExpressionRuntimeVirtualTextureSample.h:109-162`; pins Coordinates, WorldPosition, MipValue; set `virtual_texture`, `material_type`). Read-only, so grass instances can sample it. Sample at the pivot, blend toward it at the root. The only shipped material using the sample node is `Plugins/Experimental/VirtualHeightfieldMesh/Content/Samples/Landscape/Mat_Landscape.uasset`. No Epic grass material doing it was found: the path is confirmed, "Epic does this for grass" is not.
- POM relief is not in the RVT (flat top-down write, PDO off). Leaf colour and normal are.
- Volume from Python: `RuntimeVirtualTextureVolume` actor. Its box is the unit cube transformed by the actor (`RuntimeVirtualTextureComponent.cpp:271`). Location = site minimum corner, scale = size in cm and height range. Set `virtual_texture` on its component. "Set Bounds" is editor UI.
- Memory at 2 km: virtual size = tiles x tile size. Defaults 256 x 256 px = 65,536 px, about 3.1 cm a texel over 2017 m (`RuntimeVirtualTexture.h:29-37`). Virtual only. Resident memory is the physical pool, 64 MB for unmatched formats (`VirtualTexturePoolConfig.h:64`). Rough: 256 MB holds about 170 M texels. 8 cm over 2 km is 25,200 px a side, about 1 GB before mips, so go coarser. Not tested.

## Q4. Dense cover with the landscape grass system

- Density is per 100 m2, not per 10 m2 as the tooltip says: `ceil(sqrt(ExtentX * ExtentY * Density / 1000 / 1000))`, extents in cm (`Landscape/Private/LandscapeGrass.cpp:2084`). Cap 1000 (`LandscapeGrassType.h:44`): 10 per m2 per variety. Default 400.
- `grass.MaxInstancesPerComponent` 65,536 (`LandscapeGrass.cpp:120`). A landscape component splits into up to 16 x 16 sub-sections to stay under it (:3043), each a HISM component (`Foliage/Public/GrassInstancedStaticMeshComponent.h:10`).
- Varieties stack. At the cap, one variety within 60 m is about 113,000 instances. `bUseGrid` (default) is a grid with `PlacementJitter`, off is Halton.
- Cost tools: Start and End cull distance (fade needs `PerInstanceFadeAmount`), `MinLOD`, `grass.densityScale`, `grass.CullDistanceScale`, WPO disable distance, shadows off per variety (`LandscapeGrassType.h:44-154`).
- Nanite meshes: allowed. Grass rebuilds when `r.Nanite` changes (`LandscapeGrass.cpp:1002-1014`), and it is a normal HISM. Sensible for solid blades. Masked cards cost more. Nanite foliage is experimental (project sets `r.Nanite.Foliage=1`). Not measured.

## Q5. Shells for moss and short grass

No. No shell, fur or layered-card feature in the engine's content, plugins or source. A shell stack would be a separate mesh. Moss goes in the ground material (Q7).

## Q6. Decals for leaf carpets

- DBuffer is on (`r.DBuffer` default 1, `Core/Private/HAL/ConsoleManager.cpp:4547`, not overridden). It forces a full prepass, already paid.
- DBuffer changes colour, normal and roughness only. No height.
- With Substrate only Simple and Single types take DBuffer (`Renderer/Private/BasePassRendering.cpp:1941`). One slab stays Single even with fuzz (`Engine/Shaders/Private/Substrate/Substrate.ush:335-365`). Mixed or layered slabs are Complex: no decals.
- Hundreds of square metres in one decal is a screen fill, a material layer with extra cost. Not for carpets.

## Q7. Substrate on a ground material

- The Slab has Fuzz (amount, colour, roughness), second roughness with weight (haze), SSS, glint, anisotropy (`Engine/Source/Runtime/Engine/Public/Materials/MaterialExpressionSubstrate.h:274-386`). Fuzz gives moss its sheen. Haze, lower roughness, darker albedo give wet ground. All stay Single.
- A Landscape layer blend does not blend Substrate slabs: the new translator ignores that attribute and returns a default slab (`Landscape/Private/Materials/MaterialExpressionLandscapeLayerBlend.cpp:518-521, 652-655`). So blend colour, normal, roughness, AO and extra scalars (fuzz, haze, wet) per layer as now, then feed one Slab.
- Python: Substrate expressions are normal material expressions with plain `FExpressionInput` pins, so connect by name. Pin names not checked.

## Q8. Parallax leaf litter recipe

1. Leaf layer: the scan's 4K height, colour, normal, ORM, one tiling, planar world UV, shared wrap sampler.
2. Call `ParallaxOcclusionMapping` with the height texture. Height Ratio about 0.015 (3 cm on a 2 m tile). Reference Plane 1, so relief only goes down. Min 8, Max 20. Shadows off first, then 3 steps from the sun vector in a parameter collection.
3. Multiply Height Ratio by the region mask (density map, 1 texel a vertex). Mask 0 gives offset 0, no tear.
4. Shifted UV for the leaf layer only. Other layers keep their UVs.
5. Macro variation: one noise tap (about 20 m) on ratio and albedo.
6. PDO to the root (cm), so rocks and trunks sink into the litter. Expect double cost and no shadow from it.
7. Samplers: none added on a shared wrap sampler. Worst case about 22 height + 4 shadow + 3 layer + 2 mask and noise taps.
8. Prove first on a fixture (100 m flat patch, a 30 degree slope, a half-buried rock and trunk): slope tilt, PDO at the rock, frame time via the step debug colour, mask edge, one sun shadow check.

## Ranked recommendation

1. Forest floor: POM leaf layer by the density map, leaf scan's own height. Try first. Riskiest: PDO doubles cost on 8 GB and gives no shadow, and the layer edge can show a UV seam.
2. Lawn grass: landscape grass on the grid, cover-map weighted, RVT colour at the pivot. Riskiest: RVT pool size at 2 km, counts near 10 per m2.
3. Moss and wet: one Single Slab, fuzz and haze driven by the wet and moisture maps. Riskiest: scripting Substrate pins.
4. Order: POM fixture, RVT for grass, Substrate scalars. Nanite displacement last (scale bug, no PDO).

## Not verified

Nothing was run. HLSL came from strings in the .uasset files, not an editor graph. Function pin order. Python pin names for POM and the Slab. Engine default of `r.VirtualTextures`. RVT pool sizes. 8 GB cost of any step count. Surface cache and PDO. Nanite grass cost. 5.5 to 5.8 behaviour. The bug ticket text.
