---
updated: 2026-11-27
type: research
source: a research agent on 2026-11-27, from the UE 5.9.0 source on disk and Epic's documentation pages. Neither sample project is on this PC. Nothing was run.
---
# PCG in dense sample projects

> **Review, 2026-11-27**
> - Asked for by the owner (D-024). Not checked by the orchestrator: no page and no source line here was reopened.
> - The finding that matters most: the newer City Sample PCG level is the closest shipped example to this project. It is built with the PCG framework, ends in an outer forest graph, and can swap its trees to Megaplants. Its graphs were not read, because the sample is not on the dev PC and a download is the owner's call.
> - Electric Dreams gave method (assemblies, tags, splines) and no numbers. Several of its pages would not load for the agent.
> - **Corrected on 2026-11-27 (D-026):** the note says neither sample is on the dev PC. The Electric Dreams sample is there, 54 GB in the launcher's download cache, in its version for engine 5.5. Its graphs are still unread. Reading them needs a project made from that copy and the Unreal slot.

## Answer in three lines
1. Epic's own pages give few hard numbers. Electric Dreams states no grid size, instance count or frame figure. City Sample PCG states one: a 128 m partition grid, about 2,600 actors, one ISM component per asset per actor.
2. The old City Sample is Houdini plus a custom Rule Processor, not PCG. The new City Sample PCG level (5.8 and later) is PCG, built as 18 ordered graphs and baked in the editor.
3. Both samples bake in the editor and ship streaming off by default. Runtime generation and hierarchical generation are documented features, but no Epic sample page shows them at forest scale.

## 1. Electric Dreams Environment
Read: the sample page and the PCG page below. The glossary page loaded empty, so it is not read.

- Version and size. The demo was shown at GDC 2023 on UE 5.2. The sample has a 4 km x 4 km World Partition level with streaming disabled, in two forms: `ElectricDreams_Env` (hand made plus procedural) and `ElectricDreams_PCG` (procedural only). `ElectricDreams_PCGCloseRange` is a smaller, "resource friendly" cut. Four breakdown levels cover the large cliff assembly, the ditch on a spline, a parametrised forest on a small landscape patch, and one assembly on a procedural path.
- Hardware Epic states. Recommended: 12-core 3.4 GHz CPU, 64 GB RAM, RTX 3080, at least 10 GB VRAM. Minimum: 8-core, 32 GB, RTX 2080, at least 8 GB VRAM. Epic says Nanite and Virtual Textures need a fast SSD, and suggests 1080p at `r.ScreenPercentage 50` on weaker PCs. No frame time is given.
- Assemblies. A "Level to PCG Asset" utility turns a level into a PCG settings asset. It stores static meshes, HISM and ISM as one point cloud. Each point holds its transform, mesh and material soft paths, actor tags and hierarchy. Assets live in `/PCG/Assets/PCGAssemblies`, named with a `_PCG` suffix.
- How the graph uses them. The asset is an instanced node feeding Copy Points, then a Static Mesh Spawner with `PCGMeshSelectorByAttribute` reading the attribute "Mesh". Epic advises Attribute Inheritance "Source Only" for speed. Tags drive filters: `NoCol` (no collision), `Clutter` (noise and density), `Helper` (never spawns).
- Hierarchy. Each point carries ActorIndex, ParentActorIndex, HierarchyDepth and RelativeTransform. `SG_CopyPointsWithHierarchy` copies an assembly many times. `ApplyHierarchy` resolves transforms by depth and drops points whose parent was dropped. This is a parent and child point hierarchy inside the data. It is not the same thing as PCG hierarchical generation (grid sizes).
- What drives it. Graphs named on the page: `PCGDemo_DitchBP`, `PCGDemo_GroundBP`, `BP_PCG_LargeAssembly`, `ElectricDreams_PCGSplineExample`. Splines place assemblies and orient river-bed points. Landscape data and world ray hits feed a custom Flat Area Detector, used for clover patches on rock and flat stone patches in the forest. Hand-placed anchors are not described.
- Not stated by Epic on the pages read: baked or runtime, partition grid size, HiGen use, mesh component types beyond ISM and HISM inputs, Nanite settings, culling, collision beyond the tag, instance counts, memory. Streaming off and a 4 km level imply the whole PCG output is loaded at once, on an 8 to 10 GB card. That is my reading, not Epic's claim.

## 2. City Sample
### The original (Matrix Awakens city)
- What generates it: Houdini with custom tools, then a point cloud, then the Rule Processor, "an Unreal Engine tool developed for this project" that "converts the point clouds into thousands of instances". It is not the PCG framework. Houdini 18.5.532 and Houdini Engine 3.5.2 were used. A SideFX licence is needed for the city building generator.
- Density tools. Each building is "hundreds of instances". Nanite is on all static meshes and "none make use of traditional" LODs. Custom geometry is limited to collision, the freeway deck, road decals and custom roofs. Epic says this keeps memory in budget. Page claim: "billions of polygons from tens of thousands of objects".
- Streaming. World Partition, One File Per Actor, Data Layers. Big City is about 4 km x 4 km and starts with no cells loaded. The audio data streams across a "16 square-kilometer" city.
- Mass. MassEntity runs crowds and traffic through four spawners (crowds, intersections, traffic, parked cars). Spawn points come from ZoneGraph and Houdini point clouds. Near crowd members are rigged MetaHumans, far ones are vertex-animated static meshes.
- Figures stated: native 4K 57.50 ms, and 1080p upscaled to 4K 33.37 ms, with TSR. No hardware is named for those captions. Recommended hardware: RTX 2080 or better, at least 8 GB VRAM, 64 GB RAM.
- HLOD: the main page does not mention it. A search summary says the quick start has an HLOD step. That page was not opened, so it is not verified.

### City Sample PCG (5.8 and later)
- Epic rebuilt the city inside Unreal with PCG, the PCG Primitives plugin and the Unreal MCP server. It adds two PCG levels, a full city and a simplified one, beside the Houdini level.
- Structure: 18 graphs run in a fixed order (`PCG_1_1_Terrain` to `PCG_5_2_OuterForest`: terrain, landmark footprints, districts, roads, highways, lots, ground, parking, buildings, rooftops, landmark visuals, city edge, outer forest). Changing a low-numbered graph rebuilds all later ones. A `CitySample_generator_steps` level splits it so each stage can be iterated alone.
- Terrain is a 3 km x 3 km mesh terrain, not a landscape. Roads level it.
- Partitioning. Off by default. Without it, each PCG volume makes one ISM component per asset. With it, actors sit on a grid, "Partition Grid Size" default 128 m. Buildings are the exception: one actor per building. Fully partitioned, the city has about 2,600 actors.
- Trees. Default is Quixel black alder. A switch swaps to five Megaplants species, which use Nanite foliage (needs the project setting on).
- Not stated: baked or runtime (the page describes editor generation only), HLOD, instance counts, memory, frame times.

### What carries over to a natural site
- Carries over: Nanite on every mesh with no LOD chain, one ISM component per asset per cell, a modest partition grid, ordered graphs with each stage cached, a step level to iterate one stage, Megaplants as the tree route.
- Does not carry over: shape grammar buildings, Mass crowds and traffic, Houdini, mesh terrain, lots and roads. The site is a landscape and a table of 47,870 trees, not a city layout.

## 3. Two more
- Witcher 4 tech demo (State of Unreal, UE 5.6). Shown with Nanite foliage, Mass crowds, MetaHuman. Press reports say Nanite foliage ships experimental in 5.7. Only press coverage was read. Epic's own pages for it did not load, so treat the detail as unverified.
- Megaplants and the Procedural Vegetation Editor (UE 5.7, experimental). Trees are PVE graphs, rendered as Nanite foliage, spawned by PCG. An 80.lv article says PCG is "production-ready" in 5.7. A community tutorial on dev.epicgames.com covers dense forests (not opened). This is the same family as `PVE and Wind.md`. Epic has no sample project page with instance counts for it that I could find.

## 4. What it means for Site2Sim
| Practice | Evidence | Applies to | Small thing to try |
|---|---|---|---|
| Partition grid sized to the content | City Sample PCG default 128 m (Epic page). Our plan uses 256 m (`PCGWorldActor.h:59`, default 25600 cm) | trees, understory, rocks | Bake 47,870 trees at 256 m and at 128 m. Compare actor count, cell time and load time. Epic gives no forest figure |
| HiGen with real grid sizes | Docs: smaller, more numerous meshes go on smaller grids, cascade runs large to small only. Epic forum answer (Epic-tagged, unconfirmed role): cell at least 2x the element size, examples 512 m, 128 m, 32 or 64 m | rocks on 256 m or 512 m, understory 64 m, ground cover 32 m | Skip for trees (table is fixed points). Try a rocks-at-512 m, ground-cover-at-64 m graph. Put the layer reads on Unbounded once |
| Runtime generation against baking | Docs: runtime is "most effective" with HiGen. Source: generation radius = 2 x grid, cleanup 1.1 x (`PCGCommon.h:628-629`). Neither sample states it ships runtime | ground cover, understory | Keep baking trees. Test runtime for dense ground cover only if the baked count hurts |
| Assemblies against single meshes | ED: level to point asset, Copy Points, mesh by attribute, tags drive filters | rocks (clusters), logs and stump groups | Build one rock-cluster level, convert it, scatter it. Rocks only, not trees |
| One ISM component per asset per cell | City Sample PCG page. Skinned route: `PCGSkinnedMeshSpawner.h` makes skinned instance components | all | Count components per cell after a bake. Fewer meshes and 256 m cells keep the count low |
| Nanite on everything, no LOD chain | City Sample (Epic page) | rocks, ground meshes | Use Nanite meshes for rocks and ground cover. Trees are already Nanite foliage in the PVE route |
| Staying in video memory | Samples do not discuss it. They give a minimum: ED 8 GB (10 GB recommended), City Sample 8 GB. Epic's route is Nanite plus streaming | all | Measure on the real card with `stat gpu` and `stat streaming`. No sample gives a budget to copy |
| Ordered graphs, one stage per graph | City Sample PCG: 18 numbered graphs, a steps level | all | Split ground, rocks, trees into three graphs so one can be rerun alone |
| Profile first | Engine skill `PCG/Skills/performance/SKILL.md`: `pcg.LogProfilingData` | all | Log it on the first bake and keep the table |

## 5. Against the current plan (`UE 5.9 PCG Scatter.md`)
- One hand-made graph, Python triggers it: open. No sample page shows scripted triggering. City Sample PCG shows many graphs, not one. Splitting may be better.
- Bake offline, partitioned, not runtime: confirmed as what both samples show. Neither page states a runtime-generated shipping setup.
- 256 m cells, about 64 cells: open. Epic's one stated size is 128 m (about 256 cells for 2 km). The engine default is 256 m.
- Hierarchical generation "not needed here": partly contradicted. Epic advises it for mixed-size content. Our plan has trees, understory and rocks at very different densities, so it may help the ground layers.
- Trees through Static Mesh Spawner: contradicted by the plan's own PVE note. Wind only moves skinned instances, so trees should use the Skinned Mesh Spawner. City Sample PCG uses Megaplants (Nanite foliage) for trees, which fits that.
- Frame budget: the plan's note says `pcg.FrameTime` 5 ms and editor 15 ms. The source agrees (`PCGGraphExecutor.cpp:82-84, 123-125`). Epic's docs page says 16.667 and 50. The docs and source disagree. The source is the one to trust.
- Roughly 1 million instances on 8 GB, unmeasured: left open. No sample gives a count or a memory figure.
- Surface Sampler seed stable across cells: not touched by any sample page.
- Assemblies and data assets: the plan skipped Load PCG Data Asset for v1. ED's assemblies are that route, so it is worth a rocks-only test.

## Sources read
- Electric Dreams Environment in Unreal Engine: https://dev.epicgames.com/documentation/unreal-engine/electric-dreams-environment-in-unreal-engine
- Procedural Content Generation in Electric Dreams: https://dev.epicgames.com/documentation/unreal-engine/procedural-content-generation-in-electric-dreams
- City Sample Project: https://dev.epicgames.com/documentation/unreal-engine/city-sample-project-unreal-engine-demonstration
- City Sample PCG for Unreal Engine: https://dev.epicgames.com/documentation/unreal-engine/city-sample-pcg-for-unreal-engine
- City Sample PCG and MCP Server Interaction: https://dev.epicgames.com/documentation/unreal-engine/city-sample-pcg-and-mcp-server-interaction-in-unreal-engine
- Using PCG Generation Modes: https://dev.epicgames.com/documentation/unreal-engine/using-pcg-generation-modes-in-unreal-engine
- Hierarchical Generation and Runtime Hierarchical Generation pages (thin, only a short description): https://dev.epicgames.com/documentation/unreal-engine/hierarchical-generation
- Forum thread "Cross-partition coherent generation in PCG with hierarchical runtime generation" (answer tagged Epic-Pro-Support): https://forums.unrealengine.com/t/cross-partition-coherent-generation-in-pcg-with-hierarchical-runtime-generation/2728364
- 80.lv, "Create lush Nanite foliage-ready forests with this free Quixel asset pack" (third party): https://80.lv/articles/create-lush-nanite-foliage-ready-forests-with-this-free-quixel-asset-pack
- UE 5.9.0 source: `Engine/Plugins/PCG/Source/PCG/Public/Elements/PCGSkinnedMeshSpawner.h`, `Public/PCGCommon.h:525-545, 600-640`, `Public/PCGGraph.h:754-761`, `Public/PCGWorldActor.h:59`, `Private/Graph/PCGGraphExecutor.cpp:82-125`, `Private/RuntimeGen/PCGRuntimeGenScheduler.cpp:73-101`, `Engine/Plugins/PCG/Skills/performance/SKILL.md`. Plugin lists of `Engine/Plugins/Experimental/PCGBiomeSample` (235 content files) and `PCGPrimitives` were listed, not opened.

## Not verified
- Neither sample project is on this PC and neither was opened. No sample graph was read.
- Electric Dreams: grid sizes, baked or runtime, HiGen use, component types, Nanite and collision settings, instance counts, memory and frame figures. None are on the pages that loaded. The glossary page, the Unreal Fest 2023 talk page and the PCG sample page (403) gave nothing.
- City Sample PCG: whether output ships baked or runtime, HLOD, instance counts. The Unreal learning page about the update returned 403, so its text is known only from a search summary.
- HLOD in the original City Sample: from a search summary only.
- The Witcher 4 and Megaplants paragraphs rest on press and a third-party article, not on Epic pages. The Nanite foliage docs page loaded empty.
- The Epic-tagged forum answer is one post. Its numbers are advice, not a measured result.
- Whether Nanite foliage trees can be scattered by the Skinned Mesh Spawner at 47,870 on an 8 GB card. Nothing here was run.
