---
updated: 2026-11-30
type: approaches
source: three research notes of 2026-11-30 ([[Dynamic Grass and Ground Cover]], [[Ground Surface Realism]], [[Ground Placement from Site Data]]), the earlier ground notes they build on, and the base site level's frames of 2026-11-30. Read, not run, except the frames
---
# Realistic ground for the site: approaches

The owner asked on 2026-11-30: how to make the most realistic ground for the area, which methods, dynamic grass and so on. Also: rock and mud by terrain too, from Megascans.

## The short answer

Real-looking ground is three layers that agree with each other, all placed by the site's own data:

1. **The surface:** the ground material. Colour that varies at every distance, no visible tiling, wet and mossy where the land is wet.
2. **Things lying on it:** leaves and twigs, rocks under cliffs, stones in streams. Meshes, because only meshes give a real outline and shadow.
3. **Things growing on it:** grass, sedge, moss, ferns, forbs, moving in the wind.

The industry standard for a real place is a mask-driven scatter: data layers become scores, the scores pick a mix per ground class, and each class has its own density (Horizon's "ecotopes", Unigine's land-cover masks, Flight Simulator's fill from imagery). That is the shape we already have. What we lack is the scores and the content.

## What today's frames show

From the base site level of 2026-11-30 (`.runs/reprocess-2026-11-30/frames/`):

- The forest floor is one even grey-brown from every height. No macro variation.
- Trail ribbons read as bright white paint from the air.
- Grass clearings and car park verges are flat green paint, with no plants (grass is switched off since 2d).
- Under the trees: ferns, branches and leaf piles, sparse. No moss, no small plants, no litter meshes.
- No mud, talus or stream stones.

## Layer 1: the surface

| Option | What | Read |
|---|---|---|
| S1 | The cheap stack: macro and micro variation with a distance blend, stronger height blending, 2-sample anti-tiling on grass and leaves | Stable, a few texture samples. Call of Duty's terrain talk uses the same family (random rotation per tile, a far UV set faded in by distance) |
| S2 | Wetness and moss as value changes: darker, shinier where a wet mask says so, moss on rock by slope, wetness and cracks | A few instructions. Needs a wet mask from the pipeline. No new paint layer |
| S3 | Nanite tessellation on more layers | Experimental, and Epic's open bug UE-367789 pushes displacement the wrong way on a landscape with a Z scale, our 4x wall fault. Keep it to gravel |
| S4 | Substrate for wet rock and moss | Beta in 5.9. Skip for now |

**Recommendation: S1, then S2.** Also check the trail surface's brightness against a real dirt trail. It reads as paint.

## Layer 2: things lying on it

- **Leaf and twig litter as meshes** on `forest_floor`, near the camera. The flat leaf texture carries it past 10 m.
- **Talus:** Nanite rock meshes under cliff walls, big near the wall and smaller downslope, sunk into the ground. The recipe is in [[Gorge Walls and Recess Caves]].
- **Stream stones:** cobbles by distance to the mapped streams.
- **Mud:** the Soil Mud surface already paints bare soil and the water bed. A wet-hollow mask adds the wet look (S2) without a new layer.

**Recommendation:** all four, from Megascans, free only. Every one reads the paint weights and the measured slope, so none moves the ground (D-022).

## Layer 3: things growing on it, and dynamic grass

| Option | What | Read |
|---|---|---|
| G1 | Landscape grass types for dense low cover (grass, sedge, clover, moss), whole site, made near the camera | Old and stable, stores nothing. Static meshes only |
| G2 | PCG runtime on the GPU for the grass | Beta, its fast path Experimental. GPU-only instances: no collision, no ray tracing. No measured cost on an 8 GB card |
| G3 | Nanite Foliage for ground cover | Experimental, built for trees and shrubs. Epic gives no ground cover guidance |
| P | Ferns, forbs and low shrubs as a new branch of our PCG graph, by score | Our existing seam. Electric Dreams' numbers to start: ferns culled at 100 to 200 m, small cover scaled 0.3 to 0.66 |

**Dynamic:**
- **Wind on grass** is a material job: one world wind direction, shared with the trees, and gusts from a scrolling noise (Ghost of Tsushima's trick). The Megaplants plants get the 5.9 Dynamic Wind the trees use.
- **Grass bending under a body or a drone's downwash** is a render target of push directions read by the grass material. Shown in a UE4 tutorial only, not on grass types. It needs a small proof before anything is built on it.

**Recommendation: G1 plus P,** with material wind. Hold G2 until a measured test on the 8 GB card beats G1. No G3 for ground cover.

## Where things go: the scores

The pipeline writes a few score layers. The paint layers stay the bounds.

| Score | From | Drives |
|---|---|---|
| Light | canopy height: gap, edge, closed. A leaf-off bonus for spring | grass and forbs in gaps and edges, ferns under closed canopy |
| Wet | the moisture index (built for n2), a stream buffer, soil drainage and wetlands as bounds | mud look, moss, sedge, wet ferns, thinner litter |
| Steep and rough | slope and roughness from the 1 m terrain | talus (25 to 40 degrees), bare soil, moss on rock over 40 degrees |
| Open ground | NAIP greenness, only where the canopy is open | grass against bare against rock in clearings |

Under a closed summer canopy the aerial image sees nothing of the floor, so the floor is decided by light, wet and slope, never by the image. Every threshold is a starting value: no source gives cover percentages for Hocking Hills. The check: about 30 labelled points, open ground from NAIP and gorge floors from photos, each class must beat chance.

## The order, if the owner agrees

1. The score layers in the pipeline, with tests. No Unreal.
2. The surface: S1, S2, and the trail brightness.
3. Grass types on, with wind (G1), and the PCG plant branch (P), on the patch.
4. Litter, talus, stream stones.
5. Measure video memory and frame cost on the 8 GB card at each step. Frames to the owner before each merge.

This is lane gp widened to the whole ground layer (gp's pick 5), in steps 1 to 4. Steps 2 to 5 need Unreal.

## Picks for the owner

1. **Scope:** one lane for the whole ground layer (recommended), or plants first and surface later.
2. **The surface:** S1 then S2 (recommended), or S1 only.
3. **Grass:** G1 plus P (recommended), or wait for a G2 test.
4. **Downwash bend:** a small proof later (recommended), or not now.
5. **Labelled points for the check:** who labels them (the same open call as rung V3).

## Not verified

- Nothing here was run except the frames. Every cost is read, none measured on the 8 GB card.
- No Hocking Hills cover numbers for ferns, moss, mud or bare soil were found.
- The shipped-game tricks mostly come from summaries, since the talks were gated (Far Cry 5, Horizon, Red Dead Redemption 2, Ghost of Tsushima's slides).
- Epic's 5.9 release notes and the grass type page loaded empty for the readers.
