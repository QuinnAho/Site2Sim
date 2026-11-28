---
updated: 2026-11-27
type: research
source: experiment x10 on 2026-11-27. The sample's PCG folder and two of its levels were loaded and read in engine 5.9.0 through a scratch project. Nothing was saved and nothing was generated.
---
# Electric Dreams PCG graphs, read in 5.9

> **What was run, what was only read**
> - **Run:** 163 assets under `/Game/PCG/` loaded in 5.9.0 (headless, no renderer) and dumped to JSON: 18 graphs, 46 custom node settings, 22 blueprints, 50 assembly and sample levels (listed, not opened), plus structs and a few meshes and textures. 0 failed to load. Two levels were opened: the forest breakdown level and the full PCG level.
> - **Only read:** the dump files, as text. Nothing was generated, so every number here is a stored setting or a stored result in the level, not a measurement of a run. A second pass, with no Unreal, traced the forest, ground and ditch graphs edge by edge from the dump JSON, using `tools/site2sim-ue/x10/x10_trace.py`. It read the dump only.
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
3. **Sampling.** 6 `Surface Sampler`, 2 `Spline Sampler` and 2 `Create Points Grid` nodes (traced below). Surface points carry a point extent (their footprint) and a looseness (jitter).
4. **Shaping.** `Density Filter` (41), `Attribute Noise` (29), `Normal To Density` (9, slope), `Difference` (15, cut clearings, splines and assemblies out), `Self Pruning` and `Distance` for spacing, `Discard Points in Bumpy Areas` (sub graph, 2 uses).
5. **Variation.** `Transform Points` (34): random yaw, scale range, offset, and tilt per class. `Point Match And Set` (6) assigns a mesh per point by weight.
6. **Placement.** `Static Mesh Spawner` (25). 21 use a weighted mesh list. 4 pick the mesh from the `Mesh` attribute, which comes from assembly points copied onto sampled points. `Import Data Table` (3 nodes) makes cluster points for the weighted ones. `Copy Points` (11) copies one point set onto another.
7. **Output.** Instances in hierarchical instanced mesh components, one per mesh.

The ground graph does the same for spline-driven dressing: `Spline Sampler` (5) at 50 cm and 500 cm spacing, `Self Pruning` (7) so rocks do not overlap, `Spawn Actor` (5) for a few actors.

## Numbers found

Every value is labelled. **node** is the constant stored on the node. **B** and **C** are the blueprint's stored variants. **not in dump** means the dump cannot give it. The live forest actor's `CurrentSettings` shows only `clutter_density` 0.3, and the settings struct's defaults are not dumped, so the value a run really uses is not known.

### Forest graph samplers (traced through the edges)

Density is points per m2 before the filters. "pin" means an input pin is fed from the actor's `CurrentSettings` struct (Get Actor Property, reroutes, Delete Attributes keeping one name). The node constant is then overridden when the graph runs. No rename or maths node sits on those paths.

| Sampler | Density | Extent (cm) | Looseness | Seed |
|---|---|---|---|---|
| `SurfaceSampler_0` trees | pin `TreesPerSquaredMeter`. node 0.125. B 0.1, C 0.5 | pin `TreesPointExtents`. node 50x50x500. C 80x80x500 | pin `TreesSpacing`. B 2.0, C 2.25 | pin `TreesSeed` |
| `SurfaceSampler_5` hero trees | pin `HeroTreesPerSquaredMeter`. node 0.007. B 0.1, C 0.3 | pin `HeroTreesPointExtents`. node 80x80x500. C 95x105x500 | pin `HeroTreesSpacing`. node 5.0. B 7, C 6 | pin `HeroTreesSeed` |
| `SurfaceSampler_51` clearings | node 0.0005, no pin | pin `ClearingsPointExtents`. node 800x800x800. C 900x450x800 | pin `ClearingsSpacing`. node 4.0. C 5.2 | pin `ClearingsSeed` |
| `SurfaceSampler_1` rocks | pin `RocksPerSquaredMeter`. node 0.01. B, C not stored | node 150x150x150, no pin | pin `RocksSpacing`. node 0.2. B 0.3 | pin `RocksSeed` |
| `SurfaceSampler_2` hero rocks | pin `HeroRocksPerSquaredMeter`. node 0.00025 | node 1000x1000x1000, no pin | pin `HeroRocksSpacing`. node 4.0 | pin `HeroRocksSeed` |
| `Surface Sampler_0` mist cards | node 0.0005, no pin | node 750x750x500, no pin | node default | node default |
| `CreatePointsGrid_109` cliff grid | cell 250x250, z 9,999,999 | extents pin = `GlobalLargeCliffsAreaScale` x 750. node 2000x2000x250 | n/a | node -889858170 |
| `CreatePointsGrid_111` boulder grid | cell 250x250x250 | node 400x400x400, no pin | n/a | node -889858170 |
| `SplineSampler_5` closed splines | interior spacing 400 cm, splines tagged `PCG_ClosedSpline` | n/a | n/a | n/a |
| `Spline Sampler_14` ditch spline | interior spacing 400 cm, ditch actor spline tagged `Active_Spline` | n/a | n/a | n/a |

- **Name mismatch.** The graph reads `TreesPerSquaredMeter` and `HeroTreesPerSquaredMeter`. The blueprint's variant fields are `trees_density` and `hero_trees_density`. The dump shows no node that turns one into the other. The path is Get Actor Property, reroutes, Delete Attributes (keep one name), then the pin. So it is probably one struct field under two names, which the dump cannot prove.
- **Clearing reach.** `Distance_0` (max distance 5000 on the node) takes its maximum from pin `ClearingsSearchDistance`. B 5500, C 2000.
- **Spline samplers** make the cutout points: a bounds modifier, `Merge Points`, the named reroute "Cutout Splines", then the cut input of `Difference` nodes.
- **Clutter cut.** `DensityFilter_52` lower bound is a node constant 0.8, overridden by 1 minus pin `ClutterDensity`. The actor value is 0.3, so 0.7.

### Shaping chains (stored numbers, in flow order)

- **Trees.** The `Forest to Mountains Switch` sub graph splits by slope (`Normal To Density`, filter below 0.75) and a 4500 threshold filter, and passes the forest points. `Difference_12` cuts out the cutout splines and the rock points. `Distance_0` sets density from the distance to the clearing points. `Attribute Noise_58` adds -0.25 to 0.5. The shifted density then splits the points into bands.
  - Above 0.91: tested against hero tree points (`Distance_35`, max 500), then tree and boulder spawners.
  - 0.85 to 0.91: yaw 180, scale from 0.7, `Point Match And Set` (sets a soft object path attribute), the tree spawner.
  - 0 to 0.6: scale 0.9 to 1.2, slope, `StaticMeshSpawner_6` saplings and Elderberry.
  - 0 to 0.2 within that: offset 200 cm each way, slope filter 0.8, `Density Remap`, then the assembly copy (see below).
- **Hero trees.** Same switch, `Difference_10`, density filter from 0.33, slope, density filter from 0.8, `Transform Points_12` (roll and pitch 3, yaw 180, z -10). These points are copied onto by root clusters, and they cut the tree bands.
- **Rocks.** Switch, `Difference_9`, slope, filter from 0.8, noise, a 0.5 filter, z offset -50 to -100, roll and pitch 20.

### Forest spawners

- **Collision.** All 66 weighted entries in the forest graph are `NoCollision`. 4 spawners pick by attribute and have no entries to read. `BlockAllDynamic` is on other graphs, entries per profile: Forest Cliffs 9 (8 `NoCollision`), Mountain Trees 4 (2), `_Cliff_01c` 4 (2), Ground 12 (2 `NoCollision`, 1 `Custom`). The earlier line saying every spawner read used it was wrong.
- **Weights**, for example `StaticMeshSpawner_41` (total 36): Elderberry_03 10, Elderberry_02 8, Seedling_03 5, four Seedling_01 entries 10 together, Elderberry_08 1, Fern 2. `StaticMeshSpawner_2`: DeadLeaves_01 5, DeadLeaves_12 1.

- **Scale and spacing set in the forest blueprint** (variant C): trees spacing 2.25, scale 0.8 to 1.0, point extent 80 x 80 x 500. Hero trees: spacing 6, scale 1.2 to 1.5, extent 95 x 105 x 500. Clearings: spacing 5.2, search distance 2000, extent 900 x 450 x 800. Clutter density 0.3. Variant B: trees spacing 2.0, scale max 1.4, hero spacing 7. Variants A, B and C are three stored settings on the blueprint. A holds only `clutter_density` 0.3, the same as the stored `CurrentSettings`, so the dump does not show the live density, extents or seeds.
- **Ground scale ranges** (transform nodes): rocks 0.7 to 1.5, mossy boulders up to 1.5, logs 0.75 to 1, ground cover 0.3 to 0.66.
- **Cull distances** (spawner mesh entries, cm): trees and cliffs 0 (never culled by distance). Boulders and roots 20,000 start and 40,000 end. Saplings 15,000 and 30,000. Ferns 10,000 and 20,000, or 12,800 and 25,600. Seedlings 12,800 and 25,600. Dead leaves 6,400 and 12,800.
- **Stored results** (instances counted on the loaded level): forest breakdown level 572,150 instances of 164 meshes. Top four: MoneyPlant_05 86,362, DeadLeaves_01 82,977, MoneyPlant_04 68,908, Elderberry_03 40,766. Full PCG level 2,132,053 instances of 331 meshes.
- **Grid sizes:** no node or graph in the dump sets a generation grid or hierarchical generation radius (graph radii empty, `override_generation_radii` false on all 39 components). The level partitions with 16 partition actors named by cell, for example `PCGPartitionActor_0_-2_0`: 6 run the forest graph, 10 the cliffs graph. The cell edge was not read.

## How the forest floor gets dense

The dense cover has no sampler of its own. It is **points copied around other points**, then thinned.

- **Elderberry, seedlings, ferns** (Elderberry_03 40,766). `Import Data Table` (scale 500, stored) makes cluster points, filtered at density 0.4. `Copy Points_39` copies that cluster onto every point of a merge of the tree bands, hero trees and dead trees. Then noise, a density filter at 1 minus `ClutterDensity` (0.7 at 0.3), roll and pitch 3, scale up to 1.2, projection onto the landscape, and `StaticMeshSpawner_41` picks by weight.
- **Dead leaves** (DeadLeaves_01 82,977). The same stream, one more filter (from 0.8), then `StaticMeshSpawner_2`. Weights 5 to 1 against DeadLeaves_12 (16,160): 82,977 over 16,160 is 5.1.
- **Check by weight.** If Elderberry_03 (weight 10 of 36) is 40,766, then the spawner got about 146,800 points. Elderberry_02 (8 of 36) should be 32,600. The level holds 32,464.
- **MoneyPlant_05 and _04** (86,362 and 68,908). No weighted spawner and no dump file names them. They are picked by attribute, so they come from assembly points. The likely path is `PL_MediumGround_02` copied by `Copy Points_3` onto the 0 to 0.2 tree band points, then `StaticMeshSpawner_11`. That is a reading of the edges, not a proof: the assembly's mesh list is not in the dump.
- **Sub graphs** do not make cover. `Forest to Mountains Switch` and `Discard Points in Bumpy Areas` only filter.

**Per square metre.** The forest breakdown actor's bounds half extent is 25,600 cm, so 512 m by 512 m, 262,144 m2, if the graph generates over the whole actor bounds. The landscape size is not in the dump. Stored counts over that area:

| Mesh | Instances | Per m2 |
|---|---|---|
| MoneyPlant_05 | 86,362 | 0.33 |
| DeadLeaves_01 | 82,977 | 0.32 |
| MoneyPlant_04 | 68,908 | 0.26 |
| Elderberry_03 | 40,766 | 0.16 |
| whole level, 164 meshes | 572,150 | 2.18 |

## Ground and ditch samplers

**Ground** (`PCGDemo_Ground`): 5 spline samplers, no density pin. Density is the stored spacing.

| Sampler | Tag, spacing | Nearest spawners |
|---|---|---|
| `SplineSampler_0` | `Active_Spline`, interior, spacing default | decal and rock actors (`Spawn Actor`), fallen tree |
| `SplineSampler_12` | `Active_Spline`, every 50 cm, interior 50 | decal actor, fallen tree, clover |
| `SplineSampler_3` | `MainSpline`, interior 50 | joins the merges, no spawner on its data pins |
| `SplineSampler_37` | `MainSpline`, every 50 cm, interior 50 | decal and rock actors, clover |
| `Spline Sampler_13` | `Active_Spline`, interior 500 | `SM_WaterPlane_01` |

Ground has 14 mesh spawners and 5 `Spawn Actor` nodes (a leakage decal, `Rock_A_BP`, `Rock_B_BP`, `Rock_D_BP`). The spline data runs a long shared chain, so the nearest spawners are listed, not every one.

**Ditch** (`PCGDemo_Ditch`): 5 spline samplers, 6 spawners, all by attribute. Most work is in 21 sub graphs and 33 assembly and table nodes, not traced here.

| Sampler | Tag, spacing | Nearest spawner |
|---|---|---|
| `SplineSampler_0` | `Active_Spline`, every 510 cm | `StaticMeshSpawner_0`, `_1` |
| `Spline Sampler_74` | `Active_Spline`, every 115 cm | `StaticMeshSpawner_53` |
| `Spline Sampler_86` | `Active_Spline`, every 500 cm | `StaticMeshSpawner_6` |
| `Spline Sampler_1` | `Active_Spline`, interior | `Spawn Actor_16` (dirt) |
| `Spline Sampler_2` | `Active_Spline`, every 50 cm, interior 50 | `Spawn Actor_16` (dirt) |

## Exposed parameters

The only parameters are actor variables. Names are the variable names the graph reads. The graph parameter schema is an empty string on all 18 graphs, so "no graph parameters" holds. The 14 names on the large assembly graph are `Get Actor Property` reads of that actor's variables, not graph parameters, and their defaults are in the blueprint dump.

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
| Large assembly graph, read from actor `BP_PCG_LargeAssembly` (14 variables): `TreesRadius`, `TreesSeed`, `PlantsMinScale`, `PlantsMaxScale`, `EnableCliff`, `EnableFallenTrees`, `EnableLandslide`, `FallenTreesFarReachDistance`, `...NearReachDistance`, `...Probability`, `...Seed`, `...Spacing`, `EmbankmentsSeed1`, `EmbankmentsSeed2` | actor variables | 150, 50, 1.0, 2.5, true, true, true, -500, -390, 0.4, 2, 500, 55405, 45 | assembly builder knobs |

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
- The `Import Data Table` contents (the cluster point tables), and the mesh lists inside the assemblies.
- The live forest actor's `CurrentSettings` and the settings struct's defaults. They are not in the dump. Getting them needs one more Unreal read.
- Which mesh the attribute spawners place. `MoneyPlant` is in no dump file.
- The sample's content license for reuse of its meshes. Nothing was copied.
- Whether the package's layers map onto the tags above: a design check for the approaches note.
