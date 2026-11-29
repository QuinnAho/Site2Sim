---
updated: 2026-11-29
type: research
source: a research agent (sonnet) on 2026-11-29, from the UE 5.9.0 source and content on disk, a shipped Epic landscape project in the launcher cache, and Epic docs. Nothing was run
---
# Ground blending, state of the art in UE 5.9 (research note)

Why: D-040, the ground reads bland. Feeds the queued blending pass (D-034). Builds on [[Landscape Look]] and [[Landscape Material Grass and Water]].

## Recipe (try in this order, one frame set after each)

1. **Macro colour and roughness noise, after the layer blend.** In `step_ground_material.py`, after the four `LandscapeLayerBlend` nodes: sample the engine's `Engine/Content/EngineMaterials/T_Default_MacroVariation` at about 40 m and 7 m per tile (2 samples for the whole material, not per layer). Multiply base colour by lerp(0.8, 1.2, n) and roughness by lerp(0.9, 1.1, n). It changes values only, never weights, so the mask rule holds.
2. **Tune the height blend, then a noisy band inside the ramp.** Today each layer's raw `H` red channel is the height input (`top_layer`, `world_axes_layer`). Add a per-layer contrast (`CheapContrast`, 1.5 to 3). Then the noise: `w' = w + (n - 0.5) * k * 4 * w * (1 - w)`, k about 0.5. It adds nothing at w = 0 or 1. It needs the weight itself, so read it with `LandscapeLayerSample` per layer and feed `w'` to the blend as an alpha-style input. Do not add noise to the height input: at w = 0 and h near 1 it would give the layer ground it does not own (see Q3).
3. **Stochastic sampling on the two worst repeaters only** (grass and forest floor, the leaves-against-grass edge). Use `Engine/Content/Functions/Engine_MaterialFunctions01/Texturing/Texture_Bombing` (inputs include Texture Scale, Cosine Blend, Offset Strength, Enable Height Lerp) in `top_layer` in place of the plain sample. Keep the samplers on shared wrap. If bombing shows seams, try the 5.9 BaseMaterial plugin's hex tile functions.

Frames, from the board's poses: grass against leaves at 2 m and 10 m, each surface at 30 m and 300 m, one from 2 km. Before and after each step. The read-back unchanged is the gate. Add one weight check: render once with every layer a flat debug colour and count pixels where a layer's colour sits on ground whose mask weight is 0. It must be 0.

## Q1. The techniques

| Technique | Fixes | Cost | In 5.9 |
|---|---|---|---|
| Height blend | flat cross-fade at layer edges | 1 extra input per layer, already on (`GROUND_HEIGHT_BLEND`) | Yes, `LB_HeightBlend` |
| Macro variation | flat colour from 30 m up | 1 to 2 samples total | Yes, `T_Default_MacroVariation`, `MacroUVs` function (not opened) |
| Two tile sizes by distance | repeat at distance | doubles samples per layer, or 1 shared overlay | By hand; Rural Australia does it (Q2) |
| Stochastic or hex tiling | repeat everywhere | bombing about 1 sample plus a custom HLSL node; hex 3 samples, "Dither" variants 1 (from the function names, unmeasured) | Yes: `Texture_Bombing`, plugin `BaseMaterial` (beta flag, enabled by default) |
| Slope and curvature | rock on slopes, dirt in hollows | a few instructions | Slope: `SlopeMask` function. Curvature: none built in |
| Noise-widened bands | straight edges | 1 sample | By hand (step 2) |
| RVT | blends meshes and splines into the ground | memory plus a volume; static meshes only | Yes, needs an RVT volume and the output node |
| Nanite landscape displacement | flat close-up relief | our route C, off | Yes, `Material.h:587` |
| Substrate | richer layering | not documented | Beta in 5.9, per Epic's page |

Read in `Engine/Source/Runtime/Landscape/Private/Materials/MaterialExpressionLandscapeLayerBlend.cpp`:
- Height blend is `clamp(lerp(-1, 1, w) + h, 0.0001, 1)` (lines 210 to 230, again 591 to 605). With h in 0..1 a layer at w = 0 stays at or below 0.0001, and a layer at w = 1 stays at 1. So height blend only changes pixels where 0 < w < 1. The file calls the name a misnomer: it is a weight blend with the weight adjusted.
- Weights are normalised only when their sum is above 1.
- Epic's page: several height-blended layers can leave black spots where normals sum to (0,0,0), and the fix is `LB_AlphaBlend` for one layer. It also says a Nanite landscape has "no cost in the landscape material" for opaque materials. https://dev.epicgames.com/documentation/en-us/unreal-engine/landscape-materials-in-unreal-engine
- RVT page: static primitives only, no instance culling or LOD for instanced meshes, needs an RVT volume. https://dev.epicgames.com/documentation/en-us/unreal-engine/runtime-virtual-texturing-in-unreal-engine
- Substrate: "Beta" on the 5.9 page. https://dev.epicgames.com/documentation/en-us/unreal-engine/substrate-materials-in-unreal-engine
- Hex tiling: Mikkelsen, "Practical Real-Time Hex-Tiling", JCGT 2022. From memory, the page would not load.

## Q2. What shipped projects do

- **Rural Australia** (Epic and Quixel project in the launcher cache, built for UE 4.23). The closest match to ours: layers Dirt, Grass, Gravel, Leaves, Roadside, Stones. Read from the `.uasset` files by class names and function references only, the wiring is not traced.
  - `Landscape/M_Landscape`: one `LandscapeLayerBlend` using `LB_HeightBlend` and `LB_AlphaBlend`, a grass output, `VertexNormalWS`, and `Blend_Overlay`.
  - Each layer is a function (`Layers/MF_LandscapeLayer_Leaves`): one colour texture, one two-channel normal texture, `CheapContrast`, a world-position UV.
  - Each layer calls `Presets/MF_DistantTextureOverlay`: one shared distant ground texture in world space, `Blend_Overlay` into the colour, faded in by `MF_CheapCameraFade` (camera distance, saturate).
  - Also presets `MF_RockStains`, `MF_WorldProjectedTexture`, `MF_DetailTexture`.
  - So Epic's answer to repeat there is a shared far overlay plus height contrast, not hex tiling.
- **PCG biome sample landscape** (`Engine/Plugins/Experimental/PCGBiomeSample/Content/Materials/PCG_LandscapeLarge`): a layer blend of constants, a world position, a layer sample, an RVT output and a grass output. No ground textures. A data landscape for PCG, not a look reference. `BiomeSample_Height_RVT` is a world-height RVT.
- **BaseMaterial plugin** (`Engine/Plugins/BaseMaterial`, 5.9): coordinate frames Triplanar, Biplanar, Octaplanar, CellBomb, HexTile, TextureVariation, CircleSplat, each with Dither and POM variants. Cell bombing reads `T_Voronoi_Perturbed_1k`. Hex tile has per-hex rotation, scale and offset ranges and a blend width. They are material layers, so a landscape blend needs the function form (`MF_ResolveCoordinateFrame_HexTile_BasicUV`).
- **Electric Dreams** (D-026): its launcher cache folder is empty on disk (0 bytes under `data`). City Sample, Valley of the Ancient and the marketplace auto-materials are not on this PC. None read.

## Q3. What fits the mask rule

Keeps it (values only, or weights moved only where 0 < w < 1):
- Macro noise on colour and roughness after the blend. A distance overlay. Stochastic sampling of a layer's own texture. Height blend with the formula above. Noise on the ramp shaped by `w(1-w)`.

Breaks it:
- Anything that adds to a weight where it is 0. Slope rock or curvature dirt as new layers. Noise added to the height input (at w = 0 it gives lerp(-1,1,0) + h + noise = h - 1 + noise, which goes above 0 once noise exceeds 1 - h). A noise threshold on w without the `w(1-w)` factor.
- Meshes blended in with RVT are scatter, not a layer, so they are fine.

Limit, plainly: a band cannot get wider than the mask's own ramp. Our weights are 1 m texels, so a hard edge is a 1 m ramp. Noise makes it ragged inside that metre and height blend picks which texture wins. Wider softness needs either feathered masks from the pipeline (a D-022 call for the owner, not a material trick) or scatter (grass, leaf litter) that crosses the edge, which we already have.

## Q4. Edits per step

- Step 1: a `macro_variation(g, wp, colour, rough)` helper in `step_ground_material.py`, called between the blend nodes and `connect_material_property`. Constants in `tuning.py`.
- Step 2: in `top_layer` and `world_axes_layer`, route `height` through a contrast node with `T.HEIGHT_CONTRAST`. For the noisy band, add a `LandscapeLayerSample` per layer and compute `w'` as above, then switch that layer to alpha-style weighting or feed it through a custom blend. This is the least certain edit, see below.
- Step 3: swap `g.sample` for a bombing call in `top_layer` for two layer names listed in `tuning.py`.

Not verified: no node wiring of Rural Australia was traced (class names and references only). `Texture_Bombing` sample count and cost are unmeasured. `T_Default_MacroVariation` content and tileability are unseen. Whether the step 2 noisy band can be built from Python on the layer blend node is untested. Substrate with a landscape layer blend, and Nanite displacement status in 5.9, are unconfirmed. The hex-tiling paper page did not load. Electric Dreams, City Sample, Valley of the Ancient and any marketplace auto-material were not read. Costs are estimates.
