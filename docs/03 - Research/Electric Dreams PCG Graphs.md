---
updated: 2026-11-27
type: research
source: experiment x10 on 2026-11-27. The sample's PCG folder and two of its levels were loaded and read in engine 5.9.0 through a scratch project. Nothing was saved and nothing was generated.
---
# Electric Dreams PCG graphs, read in 5.9

> **What was run, what was only read**
> - **Run:** 163 assets under `/Game/PCG/` loaded in 5.9.0 (headless, no renderer) and dumped to JSON: 18 graphs, 46 custom node settings, 22 blueprints, 50 assembly and sample levels (listed, not opened), plus structs and a few meshes and textures. 0 failed to load. Two levels were opened: the forest breakdown level and the full PCG level.
> - **Only read:** the dump files, as text. Nothing was generated, so every number here is a stored setting or a stored result in the level, not a measurement of a run.
> - **Proof the reader is right:** a 3 node graph with one parameter, built in memory, dumped back exactly (PASS). A missing asset path failed the run (FAIL). Both lines are in the lane note.

## How the sample is built

One actor blueprint per area (`PCGDemo_ForestBP`, `_GroundBP`, `_DitchBP`, `_BackgroundBP`) holds the parameters as plain variables. Its PCG component runs the matching graph. The graphs have **no graph parameters** (the schema is empty on all 18). They read the actor instead, with `Get Actor Property` nodes (14 in the forest graph, by variable name) and `Data From Actor` nodes (by tag or class).

| Graph | Nodes / edges (incl. in and out) | Role |
|---|---|---|
| `PCGDemo_Forest` | 412 / 514 | trees, rocks, undergrowth, dead leaves on the landscape. The forest floor |
| `PCGDemo_ForestCliffs`, `_MountainTrees` (+ `_Cliff_01c`) | 177 / 201, 48 / 51, 49 / 53 | mountain sides, cliffs |
| `PCGDemo_Ground` | 237 / 272 | rocks, logs, ground cover along splines, water planes |
| `PCGDemo_Ditch` | 413 / 477 | the road ditch: clutter, flowers, trees, embankments |
| `PCGDemo_Background` (+ placement and 2 variant sub graphs) | 74 / 89 | far hills, three bands near, mid, far |
| `LargeAssemblyGraph`, `SmallAssemblyGraph`, `SplineExampleGraph`, `PCGDemo_FogCards` | 243, 8, 22, 53 | assembly builders, an example, fog cards |
| 3 helper sub graphs | 11 to 52 | `ForestToMountainsSwitch`, `DiscardPointsInBumpyAreas`, and a point copy graph |

## The forest floor, stage by stage

From the forest graph (412 nodes), in the order the data flows.

1. **Inputs.** The landscape (`Get Landscape`, 1 node, read through a named reroute 14 times). Closed splines tagged `PCG_ClosedSpline` (clearings), assembly actors tagged `PCG_Assembly`, and the ditch actor's data. The component's input type is Landscape.
2. **Parameter pull.** `CurrentSettings` (a struct) and nine `Global*` doubles are read from the actor and turned into attribute sets (`Create Attribute Set` 23, `Metadata Maths` 24, mostly Multiply).
3. **Sampling.** 6 `Surface Sampler` nodes, each a density class (table below). Points carry a point extent (their footprint) and a looseness (jitter).
4. **Shaping.** `Density Filter` (41), `Attribute Noise` (29), `Normal To Density` (9, slope), `Difference` (15, cut clearings, splines and assemblies out), `Self Pruning` and `Distance` for spacing, `Discard Points in Bumpy Areas` (sub graph, 2 uses).
5. **Variation.** `Transform Points` (34): random yaw, scale range, offset, and tilt per class. `Point Match And Set` (6) assigns a mesh per point by weight.
6. **Placement.** `Static Mesh Spawner` (25). 21 use a weighted mesh list, 4 pick the mesh from an attribute (the table comes from `Import Data Table`, 3 custom nodes). `Copy Points` (11) puts points on assembly parts.
7. **Output.** Instances in hierarchical instanced mesh components, one per mesh.

The ground graph does the same for spline-driven dressing: `Spline Sampler` (5) at 50 cm and 500 cm spacing, `Self Pruning` (7) so rocks do not overlap, `Spawn Actor` (5) for a few actors.

## Numbers found

All stored settings. Sampler density is points per square metre before the filters. The sampler rows are named by node order, not by what they feed, which was not traced.

| Class (forest graph) | Points per m2 | About one per | Point extent (cm) | Looseness |
|---|---|---|---|---|
| sampler 1 (small ground clutter) | 0.125 | 8 m2 | 50 x 50 x 500 | default |
| sampler 2 (tree class) | 0.007 | 143 m2 | 80 x 80 x 500 | 5.0 |
| sampler 3 (big, 800 cm extent) | 0.0005 | 2,000 m2 | 800 x 800 x 800 | 4.0 |
| sampler 4 (rock class) | 0.01 | 100 m2 | 150 x 150 x 150 | 0.2 |
| sampler 5 (biggest extent) | 0.00025 | 4,000 m2 | 1000 x 1000 x 1000 | 4.0 |
| sampler 6 (feeds the mist cards) | 0.0005 | 2,000 m2 | 750 x 750 x 500 | default |

- **Scale and spacing set in the forest blueprint** (variant C): trees spacing 2.25, scale 0.8 to 1.0, point extent 80 x 80 x 500. Hero trees: spacing 6, scale 1.2 to 1.5, extent 95 x 105 x 500. Clearings: spacing 5.2, search distance 2000, extent 900 x 450 x 800. Clutter density 0.3. Variant B: trees spacing 2.0, scale max 1.4, hero spacing 7. Variants A, B and C are three stored settings; which one is live is `CurrentSettings`.
- **Ground scale ranges** (transform nodes): rocks 0.7 to 1.5, mossy boulders up to 1.5, logs 0.75 to 1, ground cover 0.3 to 0.66.
- **Cull distances** (spawner mesh entries, cm): trees and cliffs 0 (never culled by distance). Boulders and roots 20,000 start and 40,000 end. Saplings 15,000 and 30,000. Ferns 10,000 and 20,000, or 12,800 and 25,600. Seedlings 12,800 and 25,600. Dead leaves 6,400 and 12,800.
- **Mesh weights**: for example rocks 20 / 1 / 10 / 10, boulders 1 / 3 / 3 / 3, ferns 10 against saplings 8 and 8.
- **Component settings on every spawner read**: hierarchical instanced mesh component, movable, collision query and physics on profile `BlockAllDynamic`, cast shadow on.
- **Stored results** (instances counted on the loaded level): forest breakdown level 572,150 instances of 164 meshes. Top four: MoneyPlant_05 86,362, DeadLeaves_01 82,977, MoneyPlant_04 68,908, Elderberry_03 40,766. Full PCG level 2,132,053 instances of 331 meshes.
- **Grid sizes:** no node or graph in the dump sets a generation grid or hierarchical generation radius (graph radii empty, `override_generation_radii` false on all 39 components). The level partitions with 16 partition actors named by cell, for example `PCGPartitionActor_0_-2_0`: 6 run the forest graph, 10 the cliffs graph. The cell edge was not read.

## Exposed parameters

The only parameters are actor variables. Names are the variable names the graph reads.

| Name | Type | Default | What it changes |
|---|---|---|---|
| `GlobalTreesDensity` | double | 1.0 | tree count multiplier |
| `GlobalTreesScale` | double | 1.0 | tree size multiplier |
| `GlobalDeadTreesDensity` | double | 0.0 | dead tree count |
| `GlobalRocksDensity` | double | 1.0 | rock count |
| `GlobalLargeCliffsDensity`, `...AreaScale`, `...ScaleModifier`, `...ScaleModifierRatio` | double | 1.0 each | cliff count, area, size, size mix |
| `GlobalLargeCliffsSeed` | int | 0 | cliff random seed |
| `CurrentSettings` | struct `PCGDemo_ForestSettings` | variant A (clutter density 0.3) | the per class table: density, seed, spacing, point extent, scale min and max for hero trees, trees, rocks, clearings |
| Ditch `ClutterDensityA` to `E` (+ `...Seed`) | double, int | 0.65 / 0.6 / 0.85 / 0.5 / 0.7 | five clutter classes |
| Ditch `GlobalClutterDensity`, `TreeDensity`, `TreeVineDensity`, `RockTreeGlobalDensity` | double | 1.0 | global multipliers |
| Ditch `FlowerDensity`, `FlowerBushDensity`, `RockToTreeRatio` | double | 0.75, 0.5, 0.5 | flowers, bushes, rock share |
| Ditch `TreeScaleMin`, `TreeScaleMax`, `RockGlobalScale` | double | 0.8, 1.2, 1.0 | size ranges |
| Ditch `CullGroundTagsZHeight` | double, cm | 1694 | height above which ground tags are dropped |
| Background `Global_MaxRange`, `_RangeNoiseIntensity`, `_WorldScale` | double | 0.9, 0.5, 204,800 cm | far band reach, noise, world size |
| Background `CurrentSettings_Far`, `_Mid`, `_Near` | struct | 22 fields | per band density, offsets, stacking, scale |
| Large assembly graph: `TreesRadius`, `TreesSeed`, `PlantsMinScale`, `PlantsMaxScale`, `Enable*`, `FallenTrees*`, `EmbankmentsSeed1/2` | 14 names | not read | assembly builder knobs |

`Ground`, `Forest Cliffs`, the sub graphs and the small assembly graph expose none. They take what the actors and tags hand them.

## What feeds each graph, and what the site package could give

| Input in the sample | Used by | What the site package could give |
|---|---|---|
| Landscape (surface, slope, height) | every sampler | the terrain from the package, same landscape |
| Closed splines tagged `PCG_ClosedSpline`, `_Mountains` | forest clearings, cliffs | polygons from the paint layers (clearing, no-tree zone) |
| Splines tagged `PCG_ManualSpline`, `PCG_GROUNDEXCLUDE` | ground | exclusion polygons and path lines from the package |
| Ditch actor data (tag `PCGDemo_DitchBP`) | forest, ground | roads and paths from the package |
| Actors tagged `PCG_Assembly`, `SmallAssembly` | forest, ground | assembly placements, if the package carries them |
| Actor variables (above) | all | the few named parameters, set from the package's tree table and layer weights |
| 3 `Import Data Table` nodes | by attribute spawners | the package's tree and scatter tables, as a table asset or attributes |

The seven paint layers and the tree table are the owner's names for package data. This lane did not read the package, so the match is a reading of the graph's needs, not a test.

## Assemblies

- Each of the 47 assemblies is two assets: a small level (`..._SmartAsset`, a World) and a baked settings asset (`..._SmartAsset_PCG`, class `PCGBlueprintSettings`, element `PCGAsset_C`). The baked asset has two output pins, `Root` and `Points`, and sits in graphs as a node (the forest graph holds 6, named `PL_LargeBoulder_01`, `PL_LargeCliff_01b`, `_01c`, `_02d`, `_02e`, `PL_MediumGround_02`).
- The point data inside the baked asset is **not reachable from Python** (the tagged data struct shows only pin and tags). Point counts and attribute names were not read.
- 46 custom node settings and 22 blueprints sit under `PCGCustomNodes` and the assets folder. Named custom nodes: `ApplyHierarchy`, `DistanceToNeighbors`, `LookAt`, `Passthrough`, `Import Data Table`, `Distance To Density`.

## Baked or runtime

Made in the editor and stored. The full level has 39 PCG components on 32 actors. 29 are `generated` and hold stored output. The other 10 are 9 spline and marker helper actors with no graph, and 1 small assembly. Triggers are Generate On Load (14) or Generate On Demand (25), none is Generate At Runtime, and the instances are counted on the loaded level. The scatter step here is a build step, so it fits: run the graph at build time, store the result.

## What 5.9 changed on load

- Assets saved by 5.5 loaded in 5.9.0 with **0 errors and 1 warning**: one editor utility widget saved with an empty engine version. 0 graphs failed. Nothing was saved back.
- No node was reported upgraded or removed. 241 attribute filter and noise nodes log a `bHasSpatialToPointDeprecation` flag (the log names the property, it does not say the node changed).
- Epic's PCG toolset functions (`GetGraphStructure`, `GetGraphSchema`) work from Python only through `call_method` on the toolset default object. Python has no wrapper. The `debug-inspection` skill covers runtime data of a generation (`GetNodeDataView`), which this lane did not need, so it was not used.

## Not verified

- A generation. No graph was run, so no timing, instance count or look is claimed.
- Hierarchical generation grid sizes and the partition cell edge.
- Assembly point counts and attribute names.
- Default values of the large assembly graph's 14 parameters, and the `Import Data Table` contents.
- The sample's content license for reuse of its meshes. Nothing was copied.
- Whether the package's layers map onto the tags above: a design check for the approaches note.
