---
updated: 2026-12-05
type: approaches
source: two research notes of 2026-12-05, [[Landscape Level Ground Cover (Engine)]] (UE 5.9 source and shaders) and [[Landscape Level Ground Cover (Practice)]] (web pages and talks). Read, not run. Nothing was built or measured.
---
# Ground cover technique: approaches

The owner's steer (D-061, D-062): the ground reads flat, no random spread, each region covered by a landscape-level technique, parallax leaves seen to work, somewhat physically based, from the open data. Research first, then a pick.

## The short answer

1. Forest floor: try a parallax occlusion (POM) leaf layer over the whole region, masked by the region map. It is the technique the owner named.
2. Expect to add a dense leaf layer near the camera, drawn by the landscape's own grass system from the same map.
3. Lawn: landscape grass at full density, blades taking the ground colour from a runtime virtual texture (RVT).
4. Moss and wet ground: a Substrate slab later. Nanite displacement last.
5. First step is one fixture level and a measured cost on the 8 GB card.

## Where the notes disagree with the steer

The practice note found no source where parallax alone carries a forest floor. Every floor it could open puts small meshes over a material floor. Epic's own Paragon used POM with pixel depth offset (PDO), but on foliage and ground, and the one shipped ground use found (RDR2) was ruts, not leaf cover.
The engine note found that POM relief shows in the main view only. PDO is off in every shadow pass, virtual shadow maps never see the relief, and Lumen traces a plain height field. PDO also runs the ray march twice, in the prepass and the base pass.
So option A alone gives depth you see but that casts and receives no real shadow, at double cost. The practice note also says it breaks at grazing angles and at layer blends. That is a forum report, not measured.
Two smaller splits. The notes disagree on grass density units: the engine note read the source (per 100 m2, cap 10 per m2 per variety), the practice note quotes a forum (per 10 m2). The source wins. And "parallax only matters in the first 10 to 20 m" is an inference, not a finding.

## The forest floor

| Option | What | Read |
|---|---|---|
| A | POM leaf layer alone, whole region, masked by the region map | The named technique and no mesh. A material function, scriptable from Python. Height from the leaf scan. No shipped source for it alone. No shadow, and cost doubled by PDO. Tangent basis works on a landscape |
| B | A, plus a dense leaf layer near the camera from the landscape grass system, same region map | The grass system fills a whole region at a set density, so it is coverage and not placement. Matches what shipped work does (small meshes over a material floor). Instances: about 113,000 per variety within 60 m at the cap. Nanite meshes allowed, cost not measured |
| C | Nanite displacement | Weakest in 5.9. Scale bug on a landscape with a Z scale, PDO skipped, and the Nanite landscape keeps two copies in memory |

**Recommendation: A first, expect B.** C last.

## Lawn grass

| Option | What | Read |
|---|---|---|
| L1 | Grass system at full density, blades read ground colour from an RVT | The route Epic staff advise. Grass only reads the RVT, so it works. Known faults: stretching at the landscape edge, banding, range limit. One RVT holds colour with normal and roughness, height needs another. About 3 cm a texel at defaults over 2 km, so go coarser |
| L2 | Grass system alone | Simpler. Blades and ground colour will not match, which is the flat look again |

**Recommendation: L1.** Sample at the blade pivot, blend toward the ground at the root.

## Moss and wet ground

| Option | What | Read |
|---|---|---|
| M1 | One Substrate slab, fuzz and haze driven by the wet map, now | Fuzz gives moss its sheen, haze and darker albedo give wet. One slab stays simple, so decals still work. Layer blend does not blend slabs, so blend scalars per layer, then feed one slab. Python pin names unchecked |
| M2 | Same, later | Leaves the leaf layer first |

**Recommendation: M2.** Shell moss has no engine feature and no shipped use found.

## Edges between regions

The notes say height blending of scan height maps is the standard, with noise-broken masks. Painted or data driven. Meshes sink in with PDO plus a dither under TAA. No source found for transition bands. The POM layer needs its edge faded by the mask so the offset goes to 0 with no tear.

## Recommendation (mine, to be challenged)

Prove A on a small fixture level first and measure it on the 8 GB card. Then B for the near field. Lawn with L1. Substrate later. Displacement last.
Where the notes push back:
- "One frame" is too small. The engine note's fixture needs a slope, a half-buried rock and trunk, a mask edge and a sun shadow check.
- The practice note ranks the mesh layer first and POM as a short-range trial. The engine note ranks POM first. I follow the engine note and the owner.
- No note gives a measured cost for POM or RVT on a mid-range card.

## The order, if the owner agrees

1. Fixture level: 100 m flat patch, a 30 degree slope, a buried rock and trunk. Proof: frames at 2 m, 10 m and from the air.
2. A: the POM leaf layer behind a switch. Proof: step-count debug frames and frame time on the 8 GB card.
3. B: the grass system leaf layer from the same map. Proof: instance count and frame time, with and without.
4. L1: lawn with the RVT. Proof: a frame where blade and ground colour match, and the RVT memory measured.
5. M2: Substrate fuzz and wet. Proof: a wet hollow frame and one pin-name check from Python.

## Physically based, from the open data

- Where: the paint layers set the bounds. The per-region density maps come from canopy height (light and leaf fall), terrain moisture and slope, and aerial greenness on open ground. The wet map drives fuzz, haze and wet.
- How much: each map sets the layer's strength per region. Every value carries its source or "starting value".
- Size and height: from the real scans. The leaf layer's relief is its own scan height, about 3 cm on a 2 m tile (ratio 0.015). Nothing moves the ground (D-022).

## Picks for the owner

1. **Forest floor:** A then B if needed (recommended), A only, or B first.
2. **Lawn colour:** RVT colour on the blades (recommended), or grass alone.
3. **Moss and wet:** Substrate later (recommended), or now.
4. **Displacement:** last (recommended), or drop it.
5. **Parked accents (ferns, branches, rocks):** come back later as accents (recommended), or stay parked.

## Not verified

- Nothing was run. HLSL came from strings in .uasset files, pin names for POM and the slab are unchecked.
- No measured cost for POM steps, PDO, RVT size or grass counts on the 8 GB card.
- Lumen and surface cache with PDO. Nanite grass cost.
- Grass density cap and fps drops are UE4 era forum reports. The source reading says per 100 m2.
- The Paragon thread is UE4 era. Self shadow and TAA remarks may differ in 5.9.
- Rows tagged SUMMARY in the practice note.
- No source for transition bands, or for cover percentages at this site.
