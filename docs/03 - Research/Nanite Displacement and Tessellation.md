---
updated: 2026-11-29
type: research
source: a research agent (sonnet) on 2026-11-29, from the UE 5.9.0 source and shaders on disk, the .uasset name tables of two Epic materials, Epic's docs page and two forum threads. Nothing was run in Unreal
---
# Nanite displacement and tessellation in UE 5.9 (research note)

Why: D-034, gravel at 4 cm looked good and the other surfaces did not. Builds on lane 2b, route C (`2b ground material`) and [[Ground Blending State of the Art]]. Rules: D-022, D-031.

## Recipe (try first, one frame set after each step)

1. **Keep the switch off by default.** Nothing to add: 5.9 has tessellation on (`r.Nanite.Tessellation=1`, the default). The per-material tick is the real gate. Do not bother setting `r.Nanite.AllowTessellation`: it is not in the 5.9 source (Q1).
2. **Turn on Displacement Fade in the landscape material.** Start 4 px, end 1 px (the engine defaults, `EngineTypes.h:3506`). Far ground then sheds displacement and its cost (Q3).
3. **Mask by slope.** Multiply the displacement strength by `saturate((N.z - 0.6) / 0.25)`. It is 0 on walls steeper than about 53 degrees and 1 on ground flatter than about 32 degrees (acos 0.6 and acos 0.85, checked by the orchestrator). This is the cheap fix for the 4x wall problem (Q2).
4. **Then try the length fix.** Divide the displacement by `length(S * nl)`, where `nl` is the unit local normal and S is (100, 100, 25). It fixes length only, not direction (Q2). Needs a frame pair on a wall to prove.
5. **Per-surface values.** Gravel keeps the 4 cm that worked. Every other surface: no displacement (a constant 0.5 at centre 0.5) until a 4K `_H` map is installed. A surface with no real height map must not displace.
6. **Cap the cost.** Set `r.Nanite.DicingRate` to 3 on the 8 GB card (default 2.0). Set `r.Shadow.Virtual.Nanite.AllowTessellationLocal=0`.
7. **Check.** Use the Q6 bound: `Magnitude * max(Center, 1 - Center) * 100` worst case (steep), `* 25` on flat ground, magnitude in local units.

## Q1. What 5.9 offers

Read in source:
- The runtime switch is `r.Nanite.Tessellation`, default 1, scalability class (`Renderer/Private/Nanite/NaniteCullRaster.cpp:96`). `UseNaniteTessellation()` also needs programmable raster and compute raster on (`RenderCore/Private/RenderUtils.cpp:1600`).
- `r.Nanite.AllowTessellation` is **not defined anywhere in the 5.9 source** (searched Engine, RenderCore, Renderer, RHI, Landscape). Epic's page and a forum thread still say to set it under `[/Script/Engine.RendererSettings]`, read-only. Treat it as old guidance: harmless to leave, not needed.
- Per material: `bEnableTessellation` (`Engine/Public/Materials/Material.h:586`), `DisplacementScaling` (Magnitude default 4, Center 0.5, `EngineTypes.h:3473`), a fade range, and a scalar Displacement input (0 to 1).
- Cvars: `r.Nanite.DicingRate` (2.0, `NaniteCullRaster.cpp:150`), `r.Nanite.MaxPixelsPerEdge` (1.0, line 136), `r.Shadow.Virtual.Nanite.AllowTessellationDirectional` and `...Local` (`VirtualShadowMapArray.cpp:220,232`), `r.Landscape.AllowNanitePerClusterDisplacementDisable` (default 1, `LandscapeRender.cpp:223`), `r.Nanite.AdaptiveTessellation.Mode` (build cache key only, `StaticMesh.cpp:4217`).
- Static meshes also have build-time `DisplacementMaps` (texture, magnitude, centre) in the Nanite settings (`EngineTypes.h:3239,3388`). That bakes detail in. It is a different feature from the runtime one.

Status: Epic's page says "This feature of Nanite is experimental". The main Nanite page gives no status. Landscape works once Nanite is built for it. Scalar only. No crack-free solution for UV seams and hard edges. Pixel Depth Offset is ignored with tessellation. Displacement follows the vertex normal, in local space before object scale.

## Q2. The walls

Cause, read in the shaders:
- `NaniteVertexFactory.ush:366,377`: `NormalWorld = mul(TangentZ, LocalToTranslatedWorld)`. A plain direction transform: not normalised, not the inverse transpose.
- `NaniteRasterizationCommon.ush:661,679`: `Displacement = (N - Center) * Magnitude * Fade`, then `PointClip = BaseClip + NormalClip * Displacement`.

So one local unit of displacement moves the point by `S * nl` in world. For scale (100, 100, 25): a flat face moves 25 per unit, a vertical wall 100 per unit. That is the measured 4x. The direction also tilts toward X and Y, since it is `S * nl` and not the true world normal. A scalar cannot fix the tilt.
- There is **no world-space option** in 5.9. `NANITE_TESSELLATION_NORMALIZE` is hard-set to 0 (`NaniteTessellation.ush:8`, checked by the orchestrator). The normalised path exists in code and is not exposed.
- Epic's page says landscape magnitude should be about 64x smaller because of the large landscape scale. It agrees with the local-space finding.
- Material-side fixes, not yet tried: the slope mask (step 3) and the length divide (step 4). Whether the domain-stage material can read the vertex normal is **not verified**.

## Q3. Fade and cost

- Fade exists: Start and End Fade Size in pixels of the max displacement (`EngineTypes.h:3506`). The shader solves a depth slope from them (`NaniteRasterizationCommon.ush:556-571`) and scales displacement by `saturate(w * slope + offset)` (line 649). Start must be larger than End.
- Past the end distance, clusters go to a fallback raster with no displacement (`NaniteCullingCommon.ush:532-539`, `NaniteTessellation.ush:51-59`). For landscape that is gated by `r.Landscape.AllowNanitePerClusterDisplacementDisable`.
- There is no max distance in metres. Distance comes from magnitude and the pixel sizes.
- Frame time (a forum poster, not Epic): about 2 ms GPU when strongly visible. An Epic staff reply on the same thread called the guidelines "pretty sound": keep magnitude small, use the full 0 to 1 input range, turn fade on. Shadowed point and spot lights hitting tessellation are the worst case. Try `r.Nanite.DicingRate` 3 or 4. A decent base mesh density performs better than leaning on displacement.
- Video memory: Epic gives no number and no 8 GB advice (the Nanite page says only DX12 SM6). Our measure from 2b: 222 MB on disk against 38.8 MB.

## Q4. Per-surface tuning in Epic's samples

Read from the name tables only. Values were not parsed.
- `M_MS_Srf`, `M_MS_Srf_Masked`, `M_MS_Srf_Trm` (`ue/Content/Fab/Materials/Standard`): a `Displacement` name and a `HeightTexture` parameter. No `bEnableTessellation` or `DisplacementScaling` property name is stored, so they sit at defaults: tessellation off.
- `PCG_LandscapeLarge` (`Engine/Plugins/Experimental/PCGBiomeSample/Content/Materials`): `HeightInput` and layer blend names. No tessellation property stored. Its height input feeds the layer blend, not displacement.
- Electric Dreams is not on this PC. [[Electric Dreams PCG Graphs]] covers the graphs only.

So Epic's samples give no per-layer magnitude to copy. Epic's page gives the rule: magnitude is the full min-to-max span, centre 0.5 is equal in and out, centre 0 is outward only.

## Q5. Meshes

- Runtime tessellation on cliff or rock meshes needs UVs and cracks at hard edges and UV seams (Epic's page). Rock meshes have both. Expect cracks.
- It does not move collision either, so the same check gap as the ground (not run for meshes).
- For the Board's hand-detail idea: it helps only as small relief on a mesh that is already dense. The detail that reads as rock comes from the mesh. Prefer Nanite cliff meshes as they are, and the build-time `DisplacementMaps` only if a mesh needs finer relief. Not tried.

## Q6. Checks

- Read: collision and line traces see the landscape collision, not the displaced mesh (measured in 2b). The height read-back sees the measured surface, so displacement cannot fail it.
- Bound: the render offset is at most `Magnitude * max(Center, 1 - Center) * k` in world units. k is 25 on flat ground and up to 100 on walls. Magnitude is in local units. Past the fade end size the offset is 0.
- To measure it: capture depth at fixed poses with the switch on and off, unproject, and difference against the measured surface. The max difference must stay under the bound. A depth capture should go through the Nanite pass, so it should see displacement. Not run.

## Not verified

Nothing was run. Whether the domain-stage material can read the normal. Whether `r.Nanite.AllowTessellation` does anything in 5.9 (not in source). Epic's status text is from a docs page of unknown engine version. Sample material values. The 8 GB card cost. Whether a depth capture shows displacement.

Sources: https://dev.epicgames.com/documentation/unreal-engine/working-with-naniteenabled-content , https://forums.unrealengine.com/t/nanite-tessellation-usage-recommendation/2663223 (staff reply, 2025-09-08), https://forums.unrealengine.com/t/nanite-and-tessellation-in-ue5-smooth-displacement-on-landscapes/1767879
