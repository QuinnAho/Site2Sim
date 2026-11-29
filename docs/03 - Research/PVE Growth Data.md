---
updated: 2026-11-29
type: research
source: a research agent read the 5.9.0 source on 2026-11-29. It ran one offline script over the engine's sample growth JSON files (the baseline table in Q1). No Unreal process was started
---
# PVE growth data: reading a tree's branches, and why grown oaks droop

> [!note] Orchestrator review, 2026-11-29
> - Asked for by D-045. Rechecked by the orchestrator: the sample files' `globalAttributes` give gravity 2.48 (hazel), 4.29 (beech), 3.61 (aspen), 3.60 (maple), with 15 to 40 cycles. The Grower's default is 9.8. That makes gravity droop the first thing to test.
> - Follow-up, 2026-11-29: the load in Q6 is cubed (`PVGrower.cpp:2364`), so 9.8 against 3.6 bends about 20 times more, and Quixel's settings per species are mapped to Grower fields in [[PVE Craft]].
> - Python cannot read a growth data asset, so the installed packs are measured through their exported trees' bones, and radius checks run on the sample JSON only, until a route to a grown tree's radii is found.

Paths: `P` = `Engine/Plugins/Experimental/ProceduralVegetationEditor/Source/ProceduralVegetation/Private`, `E` = `.../Source/ProceduralVegetationEditor`. Builds on [[PVE Tree Variety]] and [[PVE and Wind]].

Short answer: a growth data asset is a Houdini-style skeleton (points plus branches). Python cannot read it directly. The one route that is proven by source is the sample `.json` files, which are plain JSON. For a tree our graph grew, the only reachable route is the exported skeletal mesh bones, and that call is not verified.

## Recipe (try first)
1. Reference tree, no editor needed: read a sample file with plain Python (`python -I`), for example `Content/SampleAssets/Tree_European_Beech_01/Instances/Beech_01.json`. Keys: `points.positions` (list of [x,y,z]), `points.attributes.pscale.values` (radius), `primitives.points` (point indices per branch), `primitives.attributes.branchGeneration.values`, `branchParentNumber`, `branchSourceBudNumber`.
2. Convert like the importer does: UE = (x, z, y) * 100. JSON is metres and Y-up. UE is cm and Z-up. Radius in cm = `pscale` * 100.
3. Point list with parent: walk each branch's `primitives.points[b]`. Point i's parent is the previous point in the same branch. A branch's first point is a copy of a point on the parent branch: the one whose `budNumber` equals this branch's `branchSourceBudNumber`. Parent branch = `branchParentNumber` (1-based `branchNumber`, so index minus 1; 0 means the ground).
4. Measure: per segment, elevation = asin(dz / length). Group by `branchGeneration`. Compare to the baseline table in Q1.
5. For our own grown oak: export it, then read the skeletal mesh bones (names `Bone_<n>`, parent, reference pose, in cm). The exact Python call is not verified (see Q2).
6. Do not rely on PCG `GetNodeDataView` for PVE nodes. Reading: it returns no points, because `UPVData::ToPointData` builds an empty point data (`P/DataTypes/PVData.cpp:103-110`).

## Q1. What a growth data asset holds
- Asset: `UProceduralVegetationGrowthDataAsset` has `TMap<FString, FManagedArrayCollection> Variants` and a `GrowthVariations` list of names (`P/DataAssets/ProceduralVegetationGrowthDataAsset.h:25,28`). One collection per named variation. Each variation is "a complete grown skeleton" (tooltip, `P/Nodes/PVGrowthDataLoader.h:37`).
- The `Variants` property is a bare `UPROPERTY()`, and `FManagedArrayCollection` is not a script type. Reading: Python cannot get at it.
- Collection groups: `Points`, `Primitives` (branches), `Details`, `Foliage`, `Bones`, `Vertices` (`P/Utils/PVAttributesNames.h:9-16` via `PVAttributes.h`).
- Per point (JSON names from `Beech`/`NorwayMaple` samples): `P` position, `pscale` radius in metres, `generation`, `budNumber`, `budDirection` (apical, axillary and light vectors, 3 floats each), `budHormoneLevels`, `budLateralMeristem` (index 0 equals `pscale`), `budLightDetected`, `budStatus`, `budDevelopment` (age fields), `lengthFromRoot`, `lengthFromSeed`, `LOD_*` gradients, `uv_*`, `njord_pixelIdx`.
- Per branch: `points` (index list), `parents` (ancestor chain), `children`, `branchNumber`, `branchParentNumber`, `branchSourceBudNumber`, `branchGeneration`, `branchHierarchyNumber`, foliage `instancer_*` (name, pivot, UP, N, scale), `shop_materialpath`.
- Units and axes: the JSON importer swaps Y and Z and multiplies by 100 (`P/Helpers/PVJSONHelper.cpp:623`). Same swap for 3-float and 3-int attributes (`:158`, `:167`, `:49` of the attribute block). It does not negate any axis. It makes (x, z, y), so up in the file (Y) becomes up in Unreal (Z). Point `Scale` = `budLateralMeristem[0]` * 100 (`:652-661`). Bud numbers are always recomputed on import (`:666`).
- Inside the grower, units are metres. `FillPointsFromCollection` multiplies position and scale by 0.01 on the way in (`P/Implementations/PVGrower.cpp:402,405`). `ConvertPointsToCentimeters` multiplies by 100 on the way out (`:609-615`).
- Baseline from the shipped samples (my own script over the JSON, mean segment elevation above horizontal and the share pointing down):

| Tree | Gen 1 (trunk) | Gen 2 | Gen 3 | Gen 4 |
|---|---|---|---|---|
| Beech_01, 23.5 m | 77 deg, 0% down | 31 deg, 18% down | 21 deg, 23% down | 41 deg, 9% down |
| NorwayMaple_04, 3.4 m | 84 deg, 0% | 48 deg, 0% | 17 deg, 8% | none |
| Hazel_01, 4.7 m | 58 deg, 0% | 56 deg, 2% | 53 deg, 1% | none |

  A natural broadleaf has main limbs that rise 30 to 50 degrees and no more than about a fifth of segments dipping below horizontal.

## Q2. Reading the attributes
- Growth data asset: not readable from Python or MCP (see Q1). Not BlueprintCallable.
- Node output after a graph runs: `ProceduralVegetationEditorSubsystem.ExecuteGraph(graph_or_asset)` runs it and keeps the outputs, with inspection on (`E/Private/ProceduralVegetationEditorSubsystem.cpp:792`). The result struct holds only `bSucceeded`, `bIsOutOfDate` and messages (`E/Public/ProceduralVegetationEditorTypes.h:154-168`). The execution source stays private in `GraphExecutions` (`E/Public/ProceduralVegetationEditorSubsystem.h:377`), so no PVE call returns it.
- PCG side: `UPCGEditorSubsystem.GetNodeDataView(execution_source, node, pin, attribute, start, end)` is Python and AI callable (`Engine/Plugins/PCG/Source/PCGEditor/Internal/PCGEditorSubsystem.h:405`) and `GetExecutionSources()` lists registered sources (`:371`). Reading: PVE's source may not be listed, and its data would come back empty (see recipe step 6). Not verified.
- `UPVData` has no UFUNCTIONs (`Source/ProceduralVegetation/Public/DataTypes/PVData.h`, class at line 195). `GetCollection()` is C++ only.
- Exported skeletal mesh bones: bones are named `Bone_<index>` (`P/Facades/PVBoneFacade.cpp:188,384`). Names, parents and reference pose live in the mesh's reference skeleton. The Python accessor is not verified in this pass.
- Export API (Python and AI callable): `Export`, `ExportWithSettings`, `GetExportSettings`, `GetExportState` (`E/Public/ProceduralVegetationEditorSubsystem.h:321,335,279,345`). Others: `CreateGraph`, `GetGraph`, `ListNodeTypes`, `DescribeNode`, `ListDataAssets`, `ListAssets`, `AddNode`, `GetNodeSchema`, `SuggestPinConnections`, `ExecuteGraph`, `CancelExecution`, `GetExecutionState`, `GetExportSupport`, `CancelExport`.
- There is no export to JSON. The only JSON path is import (`PVGrowthDataJsonImporter` node, development only).

## Q3. Growth data JSON format
Top-level keys: `globalAttributes`, `points`, `primitives`.
- `globalAttributes.<name>` has `isArray`, `size`, `type`, `value`. Names seen in `NorwayMaple_01.json`: `abscissionSenescense`, `axialElongation(Child)`, `branchingCondition(Child)`, `compoundMaxBranchGeneration`, `cycle` (32), `cycleTime`, `gravitationalForce` (3.6), `guide`, `lateralElongation(Child)` (includes 7000 and 10000, the same as the default cell density range), `leafGrowth`, `lightDetection`, `maxBranchNumber`, `maxBudNumber`, `maxGeneration` (4), `maxPscale`, `minPscale`, `phototropism(Child)`, `phyllotaxy(Child, Leaf)`, `randomAngle(Child)`, `randomSeed`, `trunkGrowth`.
- `points.positions` is a list of [x,y,z] (4,495 points in `NorwayMaple_01`). `points.attributes.<name>` has `isArray`, `size`, `type`, `values`, one entry per point.
- `primitives.points` is a list of point-index lists. `primitives.attributes.<name>` has the same shape, one entry per branch (76 in `NorwayMaple_01`).
- Required by the importer (`P/Helpers/PVJSONHelper.cpp:593-600`): `points.positions`, `points.attributes.budDirection.values`, `primitives.points`, `primitives.attributes.{parents,children,branchNumber}.values`.
- The main loader at `:577` ignores `globalAttributes`. A second loader at `:446-484` reads a few (for example `phyllotaxyLeaf`).
- Files: 4 to 5 variants per species under `Content/SampleAssets/<Species>/Instances/` (Maple, Beech, Hazel, Aspen). They are 1 to 12 MB each.

## Q4. Grower presets
- `UProceduralVegetationGrowerPreset` is a `UDataAsset` holding one `FPVGrowerParams GrowthParams` and nothing else (`P/DataAssets/ProceduralVegetationGrowerPreset.h:52`). `PostLoad` only migrates the old `Auxin.MinGravitationalDot` field (`.cpp`).
- The Grower node has `TObjectPtr<UProceduralVegetationGrowerPreset> Preset` (`P/Nodes/PVGrowerSettings.h:51`). Applying it is in `PostEditChangeProperty`: it copies `GrowerParams = Preset->GrowthParams`, then rebuilds the leaf geometry cache (`P/Nodes/PVGrowerSettings.cpp:108-126`). The comment there says that without the rebuild "the simulation produces no leaves and no leaf light occlusion, bending growth upwards".
- Reading: a script that sets `Preset` through `set_object_properties` may skip `PostEditChangeProperty`, so the params would not copy and the cache would not build. Not verified. Safer: set each field by dotted key as in [[PVE Tree Variety]].
- There is no PVE function that applies a preset. `ListDataAssets(ClassName="ProceduralVegetationGrowerPreset")` finds them (`E/Public/ProceduralVegetationEditorSubsystem.h:168`). The 10 shipped presets are binary `.uasset` under `Content/SampleAssets/StarterContent/Presets/` (Leaf_Tree_01 to 04, Pine_01, Sapling_01, Shrub_01, Spruce_01, 02, Tropical_01). Their values were not read.

## Q5. Can the Grower grow on existing growth data?
Yes. Input pins (`P/Nodes/PVGrowerSettings.cpp:331-379`):
- `In`: growth data, one connection, one data (the skeleton).
- Eleven optional side pins for override nodes: Phyllotaxy, TrunkGrowth, Phototropism, LightSenescence, Gravity, AgeSenescence, Bifurcation, Directional, Foliage, Auxin.
- With a skeleton on `In`, `FPVGrower::Grow(collection, ...)` continues from it (`PVGrowerSettings.cpp:556-570`, `PVGrower.cpp:113`). Input points are marked `bInput`, get `IgnoreGravityBreak = 1`, and gravity stiffness `InputReinforcement` (default 0.5) (`PVGrower.cpp:410-412`, gravity override block near `:2190`). Ages reset when `AgeSenescence.bResetOnResumeGrowth` (default true).
- With nothing on `In`, it grows from a default seed point: position origin, apical direction `FVector::UpVector` (+Z), axillary `ForwardVector` (`P/Implementations/PVSeedGenerator.h:11-22`, `PVGrowerSettings.cpp:580`). Tooltip: "When no seed is provided a default is automatically produced internally."
- Outputs: `Out` (growth data) and a params pin.

## Q6. Direction controls, defaults, and what could point branches down
Defaults from `P/DataTypes/PVGrowerParams.h`:
- Cycles and seed: `GrowthCycles` 1, `RandomSeed` 7023 (`:585,588`).
- Gravity (`FPVGrowerGravityParams`): `GravitationalForce` 9.8, `CellWeight` 0.05, `FoliageWeight` 0.05, `BranchWeightBreakThreshold` 0.33, `HitGroundBehaviour` Kill, `MinGravitationalDot` 0, `TrunkReinforcement` 0.5, `InputReinforcement` 0.5, `CellDensity` 7000 to 10000, `CellDevelopmentTime` 5 (`:43-73`).
- Phototropism: `Apical` 0.25, `ApicalBias` 0.1, `Axillary` 0.1, `AxillaryBias` 0.75, `LightRequirement` 0 (`:278-290`).
- Phyllotaxy: `Type` Spiral, `Formation` Octasticious, `AxilAngle` 35, `AdditionalAngle` 0, `Offset` 0, `Flatten` 0, `Stagger` 0 (`:206-239`).
- Bifurcation: off, `SplitAngle` 60, `SplitThreshold` 0.33 (`:248-269`).
- Directional jitter: all 0 (`:299-305`).
- Auxin (apical dominance): `ApicalDominance` 0, `AuxinFalloff` 0, `RadicalAuxin` 0 (`:17-23`).
- Trunk growth: `MaxGeneration` 25, `IncrementalRadius` 0.0033 m per cycle, `PlantTargetLength` 5 m, `SegmentLength` 0.25 m, `BranchScale` 1 (`:317-332`).
- Pack values for comparison (`NorwayMaple_01.json` `globalAttributes`): `cycle` 32, `gravitationalForce` 3.6, `maxGeneration` 4. Reading: the JSON arrays follow the sim's own order, so I did not map the phototropism and phyllotaxy arrays to fields.
- Light: up is +Z. Light rays come from a 64-ray set on the GPU. The best direction must have a positive Z. When no ray escapes, the shader falls back to (0,0,1) (`Shaders/PVLightVectorCalculationCS.usf:80-142`). Light detection needs the leaf mesh cache and a GPU.
- Gravity: always toward -Z. Each cycle `ApplyGravity` runs after growth (`PVGrower.cpp:1104`). `CreateGravityMatrix` rotates a point's children about `direction x (0,0,-1)` by up to 0.5 rad per point (`:2349-2385`). Rotated positions are kept (`UpdatePositions`), so droop builds over cycles.
- Seed apical is +Z, so the first trunk goes up. The sprout filter `MinGravitationalDot` is -1 at the default 0, so downward axillary buds are allowed (`:1306-1312`).

Readings only, none run:
1. Gravity droop (most likely). A fresh Grower at defaults uses 9.8 against the pack's 3.6, and applies it every cycle with no leaf-driven counter. Many cycles in a row would sag side limbs below horizontal. A thicker trunk raises stiffness (radius to the 4th power), so it fixes the trunk but not the limbs, which would match "thicker trunks and still bad".
2. Nothing steering limbs up. The pack's authored limbs rise 30 to 50 degrees (table in Q1). The defaults give 35 deg axil angle, apical phototropism 0.25 and axillary 0.1. Axillary phototropism is weak, so limb direction is mostly the phyllotaxy angle plus sag.
3. Unit or frame mismatch is unlikely: importer and grower both end Z-up in cm, and the importer only swaps Y and Z.
4. The pack graph's three `ProceduralVegetationScale` nodes sit between the stored data and export. If the rewire skipped them, or one scales Z by a negative number, the shape would change. Their settings were not read.
5. If a preset was assigned by script without `PostEditChangeProperty`, params and leaf cache would be at defaults (see Q4).

Better path to try, as a reading: feed the authored oak skeleton into the Grower `In` pin and grow a few cycles. That keeps the authored limb angles and adds only new growth.

## Q7. Two development nodes
- `PVRecomputeGrowthDataAttributes`: takes growth data, runs `PV::AttributesHelper::RecomputeAllGrowthDataAttributes` on a copy from the plant skeleton, and outputs it (`P/Nodes/Development/PVRecomputeGrowthDataAttributesSettings.cpp`, node tooltip "Recomputes all growth data attributes using the plant skeleton").
- `PVGrowthDataDiff`: takes two growth data inputs and outputs the per-attribute difference (A minus B) for each matching attribute (`P/Nodes/Development/PVGrowthDataDiffSettings.cpp:14-268`). Reading: useful to compare a grown tree against an authored one. I did not read its pins.
- Both are hidden unless debug mode is on (`bOnlyExposeInDebugMode`, `bExposeToLibrary = false`).

## How the packs are built (inferred from the JSON and graph, not from Epic or Quixel docs)
- Each species has several variants (4 to 5 files). The sim was run in Houdini: file names such as `Quixel_Apix_Trunk_Material1` and `Quixel_Apix_Post_Deformation1` sit in `shop_materialpath` and `streamName`, and the global attributes carry the sim's settings (32 cycles, gravity 3.6).
- Growth is skeleton plus hormones (auxin, light, ethylene), the same model the in-engine Grower ports. Bud hormones and light are stored per point.
- Leaves are not part of the skeleton. Branches carry instance records (`instancer_name` like `Maple_Live01`, pivot, up, normal, scale) for photogrammetry foliage meshes.
- In Unreal, a pack graph loads stored growth data (Growth Data Loader, `P/Nodes/PVGrowthDataLoader.cpp`), scales, and exports. Its Grower node is not on the path.

## Not verified
- No Unreal call was made. Every API signature is from headers.
- Python access to a grown tree's branch data: no route found by source. The bone read-back call is not checked.
- Whether a PCG data view returns anything for PVE data, and whether `GetExecutionSources` lists PVE's source.
- Whether `set_object_properties` triggers `PostEditChangeProperty` for `Preset`.
- Preset `.uasset` values, the three Scale nodes' settings, and the Grower's output in practice. The upside-down causes are readings only.
- Mapping of the `phototropism`, `phyllotaxy` and `trunkGrowth` arrays in `globalAttributes` to grower fields.
- The elevation table is from my own script over three sample files, not a full survey.
