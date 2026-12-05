---
updated: 2026-12-05
type: research
source: a research agent (sonnet) on 2026-12-05, from web pages opened in full or in part (Epic docs and forum threads, artist breakdowns, the MSFS 2024 SDK docs, a GDC talk transcript) and web search summaries. Nothing was run. Search was thin for AAA games.
---
# Landscape level ground cover, what people ship (research note)

Why: the ground reads flat (D-061). The owner wants full landscape level cover, not random spread, and named "parallax leaves". Builds on [[Ground Blending State of the Art]], [[Ground Surface Realism]], [[Dynamic Grass and Ground Cover]], [[Electric Dreams PCG Graphs]], [[Landscape Look]], [[Nanite Displacement and Tessellation]]. Not repeated here.

Tags: PRIMARY (doc or talk), STAFF (Epic staff on a forum), ARTIST, FORUM, SUMMARY (search summary only).

## Answer first

No public breakdown I could open shows a shipped game doing a whole forest floor with one trick. What is documented is a stack: a height-blended ground material (scan height maps), a thin layer of real small meshes on top, and decals or paint for extras. Parallax on the ground material is a known add-on, cheap to try, but it breaks at grazing angles and in layer blends. For a drone at 2 to 300 m, parallax only matters in the first 10 to 20 m (my inference, no source gives a distance).

## Q1. Parallax leaves and parallax ground

| What | Finding | Source, confidence |
|---|---|---|
| Epic's own use | Paragon foliage and ground used POM plus pixel depth offset (PDO). POM traces "1 to about 5" steps per pixel. Bump offset and PDO-only are cheaper. | [Epic forum, Live from Epic HQ thread](https://forums.unrealengine.com/t/foliage-parallax-occlusion-mapping-techniques-used-in-paragon-live-from-epic-hq/51596?page=2), STAFF (Epic artist, UE4 era) |
| Intersection softening | A temporal-AA dither feeding PDO, mixed with the height map, hides the hard line where a mesh meets the ground. Needs TAA. | same thread, STAFF |
| Self shadow | With dynamic lights, PDO makes things self shadow wrongly. Lightmass ignores PDO. | same thread, STAFF (UE4 era, check on Lumen and virtual shadow maps) |
| Grazing angle | Epic's old UDK doc: at oblique angles the trace is "often not precise enough". Fix in Paragon: divide the result by dot(camera vector, normal). | [UDK POM gem](https://docs.unrealengine.com/udk/Three/DevelopmentKitGemsParallaxOccludedMapping.html), PRIMARY but UE3 era |
| Layer blends | POM across landscape layers floats or tears because heights do not meet at the blend. Trilinear height sampling multiplies hidden samples. | [forum thread](https://forums.unrealengine.com/t/what-is-better-for-performance-parallax-mapping-or-nanite-mesh-with-a-lot-of-polys/789211?page=3), FORUM (one poster, no numbers) |
| Cheaper variant | "Get Relief!" bakes a relaxed cone step map so fewer samples are needed. Free, listed for 5.0 to 5.3 only. | [Fab](https://www.fab.com/listings/5f5db94e-852a-4bbb-9bb0-c3757834c3a0), vendor claim |
| RDR2 | The one shipped use I could confirm: a 2048 by 2048 trail displacement map used with POM when drawing terrain, for footprints and wheel ruts. Not for leaf cover. | [RDR2 graphics study](https://imgeself.github.io/posts/2020-06-19-graphics-study-rdr2), ARTIST (frame capture by an outside author) |

Tutorials (not read, page text did not load): [Epic, POM in detail](https://dev.epicgames.com/community/learning/tutorials/kyXK/unreal-engine-creation-of-parallax-occlusion-mapping-pom-in-details), [YouTube, POM, PDO and SPOM in UE5](https://www.youtube.com/watch?v=20r6UkmsoBE). No tutorial titled "parallax leaves" found. Likely meaning: POM on leaf litter, as in the [Forest Ground Materials pack](https://www.unrealengine.com/marketplace/en-US/product/ground-materials-forest) (SUMMARY).

## Q2. Forest floors in shipped work and samples

| Work | What carries the floor | Source, confidence |
|---|---|---|
| Quixel Megascans Trees | Leaves are individual meshes scattered on the ground. "Search Bridge for scattered leaves." | ArtStation magazine, SUMMARY (page blocked for me) |
| Electric Dreams | Page says only: a parametrised PCG forest on a small landscape patch, a 4 km by 4 km World Partition level. One artist's portfolio says a separate PCG "microscatter" layer placed pebbles and leaves. Far field not described. | [Epic doc](https://dev.epicgames.com/documentation/en-us/unreal-engine/electric-dreams-environment-in-unreal-engine), PRIMARY, little detail. [Portfolio](https://jackm.artstation.com/projects/DvmwAO), SUMMARY |
| Horizon Zero Dawn | Placement is a GPU density map from slope, water and road proximity. Grass is made of crossed planes, about 1.5 m patches, scaled down at range to blend with terrain, tilted toward camera to hide gaps. Grass takes colour per pixel. Placement ~10% of an 11.5 ms frame. | [talk transcript](https://www.cnblogs.com/cainiao001/p/10635721.html), caption transcript, garbled in places, PRIMARY talk via a third party copy |
| Indie UE5 breakdown | Vertex-painted 3-material blend, foliage tool meshes, dead-leaf and moss decals. | [80.lv ruins](https://80.lv/articles/creating-ruins-in-the-forest-in-unreal-engine-5), ARTIST |
| Witcher 4 UE 5.6 demo | Only "Nanite Foliage, memory efficient high density foliage, slated for 5.7". Nothing on the floor. | [Epic forum](https://forums.unrealengine.com/t/the-witcher-4-ue-5-6-tech-demo-state-of-unreal-2025/2610425), PRIMARY, no ground detail |
| Alan Wake 2, Dark Ruins, KCD2, Hellblade 2, Tsushima, TLOU2, Horizon FW | No floor breakdown found. | none |

Pattern: every opened source puts small meshes over a material floor. None shows parallax alone carrying one.

## Q3. Lawns and meadows

- Landscape Grass density is stored per 10 m2, not per m2. FORUM reports a cap of 1000 per 10 m2 (about 100 per m2), fine at about 100 with a 1 m low poly mesh, 30+ fps lost at 1000. [forum](https://forums.unrealengine.com/t/landscape-grass-type-max-density-limit/126532), SUMMARY of a thread. No quoted per-m2 lawn number exists in anything I read.
- Colour match: grass reads the terrain through a runtime virtual texture (RVT). Epic staff-level advice in the thread: share shading model, base colour and normal with the ground, blend blade normals toward terrain normals. Known failures: stretching near landscape edge, banding from RVT compression, RVT range limit. [forum](https://forums.unrealengine.com/t/why-doesnt-the-grass-color-match-the-virtual-texture/2670046), FORUM.
- Modelled blades (1 to 8 triangles) beat plane cards in one UE4 test: 47% more draw calls, 81% faster overall, no hardware named. [80.lv](https://80.lv/articles/creating-next-gen-grass-in-ue4), ARTIST.
- Ghost of Tsushima has a GDC talk on grass ([Vault](https://gdcvault.com/play/1027214/contactUs)). Slides not read, ground colour method not verified.

## Q4. Blending between ground types

- Height blending of scan height maps is the standard landscape technique (already in [[Ground Blending State of the Art]]). Hand-painted 3-material vertex blends with adjustable falloff are the common artist version ([80.lv ruins](https://80.lv/articles/creating-ruins-in-the-forest-in-unreal-engine-5), ARTIST).
- Meshes into terrain: PDO with a TAA dither (Paragon, above), or RVT colour sampling for the mesh base.
- Transition bands and distance field blending: no source found.

## Q5. Moss and wet ground

- Common and cheap: one master material that reads surface height and facing. Moss on up-facing surfaces and gaps, puddles in low ground, wet surfaces darker with lower roughness. One Fab-style pack quotes about 430 pixel instructions with all effects off, 550 with one, 1000 with three, four shared samplers. [Mythforge thread](https://forums.unrealengine.com/t/mythforge-games-weather-snow-moss-puddles/2876134), vendor claim.
- Shell texturing ([Lengyel 2001](https://people.csail.mit.edu/ericchan/bib/pdf/p227-lengyel.pdf)) works only near head-on, layers show at silhouettes. No shipped moss use found. Skip for a drone.

## Q6. Physically based, data driven

- MSFS 2024 SDK: vegetation is chosen by species and biome XML files keyed to WWF ecoregions and "potential natural vegetation" types. A biome rule sets instances per hectare, with a scale factor for artificial surfaces. A scenery polygon has VegetationDensity 0 to 62 (31 is 100%, 62 is 200%) and VegetationScale 0 to 255. [SDK biome docs](https://docs.flightsimulator.com/msfs2024/retail/content-configuration/environment/vegetation/biomes-and-vegetation/index.md), [scenery objects](https://docs.flightsimulator.com/html/Content_Configuration/Environment/Scenery_Objects/Scenery_Object_Definitions.htm), PRIMARY (the biome property page itself did not load, so these numbers come from search summaries of it).
- Real data: LANDFIRE gives canopy cover per 30 m cell, 0 to 100%, by life form ([EVC](https://landfire.gov/evc.php)). Queensland's ground cover product subtracts the tree canopy from fractional cover ([method](https://qld.gov.au/environment/land/management/mapping/statewide-monitoring/groundcover/methodology)). Both SUMMARY. Nothing found for Unigine or Cesium.

## Q7. Cost

- Nanite tessellation: Epic staff say cost scales with vertex count and displacement magnitude, nothing is cached (except the landscape displacement RVT), and enabling Displacement Fade is "the most important step". [forum, Epic staff](https://forums.unrealengine.com/t/nanite-tessellation-performance-considerations/2688900), STAFF, no ms given. Users report about 5 ms and `r.Nanite.DicingRate` 3 or 4 as a lever (SUMMARY). Epic's landscape doc: Nanite landscape streams twice the data and keeps both copies in memory, so watch the 8 GB card. [Epic doc](https://dev.epicgames.com/documentation/unreal-engine/using-nanite-with-landscapes-in-unreal-engine?lang=en-US), PRIMARY.
- POM: "varies greatly", a tuned one was said to be near Nanite cost (no numbers, FORUM). No measured POM or RVT ms on a mid-range card found.

## Ranked recommendation for this project

1. Forest floor: height-blended scan ground (done) plus a dense layer of real leaf and twig meshes by mask (Megascans Trees practice), plus a short-range POM or bump offset trial on the leaf material only. Best source: [Paragon thread](https://forums.unrealengine.com/t/foliage-parallax-occlusion-mapping-techniques-used-in-paragon-live-from-epic-hq/51596?page=2). Risk: POM tearing at layer blends and at grazing angles (untested here).
2. Lawn: landscape grass with blade colour read from the RVT, blade normals blended toward terrain, ground colour matched to blade colour. Best source: [RVT colour thread](https://forums.unrealengine.com/t/why-doesnt-the-grass-color-match-the-virtual-texture/2670046). Risk: RVT stretching and budget at 8 GB.
3. Moss and wet: one height and facing driven master with moss on up faces and a wetness darken and roughness drop. Best source: Q5 Mythforge link.
4. Edges: height blend with noise-broken masks, painted or data driven, PDO dither for meshes. Best source: Paragon thread. Risk: no source for transition-band materials.
5. Data: map canopy cover and land class to per-hectare density, MSFS style, with a per-class scale. Best source: the MSFS SDK link in Q6. Riskiest unknown overall: whether parallax alone gives enough depth at 2 to 20 m on this card. Prove on one fixture frame before building.

## Not verified

- Every row tagged SUMMARY, incl. the Quixel Trees leaf claim, Electric Dreams microscatter and the 5 ms Nanite figure.
- The Epic POM tutorial, the YouTube video, the GDC Ghost of Tsushima talk and the MSFS biome property pages were not read in full. The MSFS numbers (0 to 62, 31 equals 100%, 0 to 255) came from a search summary.
- Grass caps and fps drops are UE4 era forum reports.
- The Paragon thread is UE4 era, so self shadow and TAA remarks may differ in 5.9.
- No source found for: POM measured cost on large terrain, RVT cost on mid-range cards, Kingdom Come 2, Hellblade 2, Dark Ruins, Last of Us 2, Horizon Forbidden West ground, Ghost of Tsushima ground colour, Cesium or Unigine land cover density.
- "Parallax only matters to 10 to 20 m" is my inference.
