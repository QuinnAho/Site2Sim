---
updated: 2026-11-30
type: research
source: a research agent read the pages linked below on 2026-11-30, plus the four earlier ground notes in this folder. Read, not run. Nothing was built or opened in Unreal
---
# Ground surface realism (research note)

Why: the owner asked how to make the most realistic ground for the site. This part covers the surface itself, its depth, and the rocks and debris on it. Rule: heights stay measured, displacement adds small detail only (D-022). Builds on [[Ground Blending State of the Art]], [[Nanite Displacement and Tessellation]], [[Landscape Look]], [[Gorge Walls and Recess Caves]]. Grass is a different part.

Everything here was read, not run. "Read" means the page text came through. Several pages did not (see Not verified).

## 1. Surface techniques

| Technique | What it does | Cost | In 5.9 |
|---|---|---|---|
| Height blend | texture wins by its height at layer edges | 1 input per layer | Stable. Known black-spot bug when several layers overlap, fix is one layer on alpha blend ([Epic landscape materials](https://dev.epicgames.com/documentation/en-us/unreal-engine/landscape-materials-in-unreal-engine)) |
| Macro and micro tiles | breaks the flat colour at 30 m and up, adds grain up close | 1 to 2 extra samples | Stable, by hand. Call of Duty does "Vista UVs": a second, scaled-down UV set, lerped in by camera distance ([ATVI 2023](https://advances.realtimerendering.com/s2023/Etienne(ATVI)-Large%20Scale%20Terrain%20Rendering%20with%20notes%20(Advances%202023).pdf)) |
| Anti-tiling | hides repeats | 2 samples (offset index), 3 (hex), 4 (random tile offset), 9 (Voronoi) ([Quilez](https://iquilezles.org/articles/texturerepetition/), [Mikkelsen, JCGT 2022](https://jcgt.org/published/0011/03/05/paper.pdf), via search snippet) | Stable. Call of Duty rotates each layer by a random angle per vertex, 16 steps, called tile hiding, at the price of 4 samples a pixel (ATVI). Engine side: see the earlier blending note |
| Distance blend | one shared far texture fades in | 1 shared sample | Stable, by hand |
| Runtime virtual texture (RVT) | caches shading, so spline roads, decal-like layers and meshes can blend into the ground | memory pool, static content only, no instance culling or LOD for instanced meshes, landscape Num LODs 0 is best | Stable, page has no status label ([Epic RVT](https://dev.epicgames.com/documentation/en-us/unreal-engine/runtime-virtual-texturing-in-unreal-engine)). A Nanite landscape keeps its non-Nanite data too, since RVT and water need it, so memory is doubled ([Epic Nanite landscapes](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-nanite-with-landscapes-in-unreal-engine)) |
| Nanite landscape tessellation | real relief up close | about 2 ms GPU when strongly visible (a forum poster) | Epic's page says experimental. Open bug UE-367789: on a landscape with non-uniform Z scale the displacement runs almost vertical on slopes, listed 5.5 to 5.8, no fix target ([forum thread](https://forums.unrealengine.com/t/nanite-tessellation-pushes-displacement-in-the-wrong-direction-on-landscapes-with-z-scale-ue-367789-still-in-5-8/2845653)). It matches our own 4x wall finding. Not seen fixed in 5.9 |
| Substrate | layered wet, coat, moss-on-rock shading | not stated | Beta on the 5.9 page, "use caution when shipping" ([Epic Substrate](https://dev.epicgames.com/documentation/en-us/unreal-engine/substrate-materials-in-unreal-engine)). The page says nothing about landscapes |
| Wetness from data | darker colour, lower roughness, no new layer | 2 to 3 instructions | By hand, no Substrate needed. Drive it by a wetness mask the pipeline writes (stream distance, flow, low ground) |
| Decals | stains, moss, mud edges, puddles | per decal | Mesh decals are not supported on Nanite meshes ([Epic Nanite](https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-virtualized-geometry-in-unreal-engine)). Deferred decals on the landscape: the decal page was an index only, not read in depth |

Call of Duty also worked out why layer masks do not scale: 32 masks cost too much memory and shader cost is unpredictable. It moved to one index byte plus one BC1 colour per texel, so a pixel blends at most 4 neighbours. Its sharp edges need hand-made transition materials, which it is replacing with a runtime blend of two materials by a threshold (ATVI). Our 7 layers are far below that limit.

## 2. Debris and rock

| Item | Best route | Why |
|---|---|---|
| Leaf litter, flat | texture in the ground layer (done: Fallen Oak Leaves) | cheapest, reads at 10 m and up |
| Leaf litter, close | scatter of scanned leaf and twig meshes on top, by forest_floor weight | meshes give silhouette and shadow that displacement and decals cannot. Quixel's tree packs ship loose leaves found by the search "scattered leaves" ([Quixel on ArtStation](https://magazine.artstation.com/2022/11/quixel-megascans-trees/)). A 1 x 1 m scan scatter listing exists on Fab (search result only) |
| Leaf litter, displacement | not for this | a fallen-leaf scan has no real height and Epic says tessellated meshes crack at seams. Gravel is the one that worked |
| Talus and scree | Nanite rock meshes by PCG, below walls, sized large near the wall and small downslope, sunk into the ground | rocks have a silhouette. See [[Gorge Walls and Recess Caves]] for the placement recipe |
| Stream-bed stones | a gravel layer plus Nanite cobble scatter, density by distance to the stream | a Nanite landscape can still hold meshes. The water step hides the bed in deep parts |
| Moss on rock | in the material: blend moss in by slope under 50 degrees, by wetness, and by curvature in the cracks | the geology sheet says mosses and lichens give the sandstone "a green appearance in certain areas" ([Ohio Geological Survey GeoFacts 38](https://dam.assets.ohio.gov/image/upload/ohiodnr.gov/documents/geology/GF38_Hostetler_2024.pdf)), so patchy, not a coat |
| Mud | wet-hollow mask: dark, low roughness, a shine, plus a puddle decal where flat | a layer (done: Soil Mud) and the wetness trick |

Placement rule that keeps D-022: every scatter rule reads the paint weights and the measured slope, so it never moves the ground.

## 3. Tricks from shipped work

Read in full: the Call of Duty terrain deck (above). Its facts: one shared terrain per area on a quad tree, a simplified mesh at each branch, a 1-bit cutout map for holes such as caves, a virtual texture for the blended result, tile hiding, Vista UVs, a global 256 x 256 noise map that distorts the UVs to hide the texel look.

Not read (page gated or the slides were not found), so no claims:
- Far Cry 5 terrain, GDC 2018 (a members-only page, [GDC Vault](https://gdcvault.com/play/1025480/Terrain-Rendering-in-Far-Cry)). The open Far Cry 5 deck I did open is about lighting and open-world cost, with no terrain material content.
- Horizon Forbidden West, Red Dead Redemption 2 and Electric Dreams ground. Only talk titles were seen.
- Witcher 4 UE5 demo: coverage says Nanite foliage carried the leafy look ([PC Gamer](https://www.pcgamer.com/hardware/the-witcher-4s-leafy-glory-is-all-down-to-epics-nanite-foliage-and-largely-so-is-the-fact-it-can-run-ray-traced-at-60-fps-on-a-lowly-ps5)). Nothing on its ground.

## 4. The real place

Read:
- The rock is Black Hand Sandstone, medium to coarse sand with pebbles, "predominantly tan or brown", with layers of red, orange and black. Iron cement is reddish-orange, manganese is near black. Weathering gives honeycomb pockets, and cap layers sit over softer ones ([GeoFacts 38](https://dam.assets.ohio.gov/image/upload/ohiodnr.gov/documents/geology/GF38_Hostetler_2024.pdf)).
- The gorge at Old Man's Cave is cut through the full 150 ft of the sandstone by a creek, about half a mile long ([hockinghills.com](https://www.hockinghills.com/parks/p_omc.htm)).
- Gorges are hemlock-dominated with cherry birch, maple and tuliptree. The sandstone is where most moss collecting happens ([Ohio Moss and Lichen Association](https://ohiomosslichen.org/v18-hocking-county/)). A search snippet from the same site says the county holds about 73% of Ohio's liverworts and 60% of its mosses (snippet only).
- The soil on the uplands is acid sandstone soil with ferns, and leaf litter under oak ([OSU student page](https://u.osu.edu/pleopeltis/?p=70)).

Not found: leaf litter depth in centimetres, moss cover percent on the floor, and wet versus dry season look. Do not invent them. The owner's own low-flight imagery (D-022 closer layer) is the better source for these.

## 5. Recommendation for this site

1. Keep Nanite tessellation off, except gravel. UE-367789 matches our Z-scale wall bug and no fix is listed.
2. Do the cheap stack first: macro and micro tiles with a distance blend, height contrast, then 2-sample offset anti-tiling on grass and leaves.
3. Add wetness and moss as value changes inside existing weights (slope, curvature, a stream-distance mask), tan to brown base with red and black streaks on rock.
4. Put the depth in meshes: leaf and twig scatter on forest_floor, Nanite talus under cliffs, cobbles along streams, all by paint weight and slope.
5. Skip Substrate and mesh decals for now. Use RVT only if road or path splines need blending, and count the doubled landscape memory on 8 GB.

## Not verified

- No page was run. Costs are the sources' or my estimates.
- Far Cry 5 terrain, Horizon, RDR2, Electric Dreams, Valley of the Ancient: not read. Hex-tiling paper read through a search summary only.
- The decals, landscape grass output and Nanite displacement pages gave only indexes or no 5.9 status. No 5.9 release note on tessellation was found.
- Leaf litter depth, moss cover and seasons at Hocking Hills: no source found.
- Per-technique GPU cost on an 8 GB card: unmeasured.
