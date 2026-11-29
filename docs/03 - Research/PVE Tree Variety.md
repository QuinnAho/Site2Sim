---
updated: 2026-11-28
type: research
source: a research agent on 2026-11-28, from the UE 5.9.0 source on disk and the web. Nothing was run, no Unreal process was started
---
# PVE tree variety: seed, height, girth, species

> [!note] Update, 2026-11-29
> Lane v1 ran the recipe: the setter works, and the Megaplants oak graph holds a Grower that sits off the export path until it is rewired ([[v1 pve variety]]). Settings for natural form: [[PVE Craft]].

Engine paths are `Engine/Plugins/...`. Builds on [[PVE and Wind]] and [[x4 pve trees and wind]].

## Recipe (try first)
1. Do not use Python's `get_editor_property("grower_params")`. Use the JSON setter instead: `unreal.ToolsetLibrary.set_object_properties(obj, json)`. It writes through reflection, so Python's struct visibility does not matter.
2. Get the Grower node's settings object (`UPVGrowerSettings`, a `BlueprintType` class) from the graph via `node.get_settings()`.
3. Call it with dotted keys: `{"GrowerParams.RandomSeed": 11, "GrowerParams.GrowthCycles": 30, "GrowerParams.TrunkGrowth.PlantTargetLength": 22.0, "GrowerParams.TrunkGrowth.IncrementalRadius": 0.006}`.
4. Same call over MCP: PCGToolset `UpdateNode(Node, JsonParams)` or ObjectToolset `SetProperties(Instance, Values)`.
5. Smallest proof (needs the Unreal slot): open one PVE graph that has a Grower node, set seed 7023 then 11, execute, export both, compare bone count and bounds. Pass: they differ. Then `PlantTargetLength` 8 vs 22 and compare heights. Read the field names back first with ObjectToolset `GetProperties`.
6. Open risk: the Megaplants oak graphs may not contain a Grower node (they may import a mesh). If so, copy the sample graph `PVE_Sample_Deciduous_Tree_01` and vary that, or use the Scale node route from x4.

## 1. Script route to seed, height, cycles
- **1a, yes (read, not run).** `UPCGToolset::UpdateNode` (`Plugins/Experimental/Toolsets/PCGToolset/Source/PCGToolset/Public/PCGToolset.h:247`) calls `UPCGEditorSubsystem::UpdateNode` (`Plugins/PCG/Source/PCGEditor/Private/PCGEditorSubsystem.cpp:890`). For a non-subgraph node that calls `UToolsetLibrary::SetObjectProperties(Node->GetSettings(), JsonParams, ...)`. That function turns dotted keys into nested JSON (`Plugins/Experimental/ToolsetRegistry/Source/ToolsetRegistryEditor/Private/ToolsetRegistry/ToolsetLibrary.cpp:625-640`) and writes nested struct fields. ObjectToolset's header says keys "may be names or dotted paths" (`Toolsets/EditorToolset/Source/EditorToolset/Private/ObjectToolset.h:~97`). The fields are `EditAnywhere`: `GrowerParams` (`Source/ProceduralVegetation/Private/Nodes/PVGrowerSettings.h:56-57`), `RandomSeed` and `GrowthCycles` (`Private/DataTypes/PVGrowerParams.h:585-588`), `TrunkGrowth` (h:606), `PlantTargetLength` and `IncrementalRadius` (h:320-323). `PCG_NotOverridable` on RandomSeed only affects PCG overrides. A block list exists in `UToolsetRegistrySettings`; its default content was not read.
- **1b, yes.** `UToolsetLibrary::SetObjectProperties` is `UFUNCTION(BlueprintCallable)` (`ToolsetRegistry/Source/ToolsetRegistryEditor/Public/ToolsetRegistry/ToolsetLibrary.h:130-133`), so it should show in Python as `unreal.ToolsetLibrary.set_object_properties`. Not run. It also works on a `UProceduralVegetationGrowerPreset` asset (`BlueprintType`, field `GrowthParams`, `Private/DataAssets/ProceduralVegetationGrowerPreset.h:9-17`). Needs the ToolsetRegistry plugin on (experimental).
- **1c, no.** No text export and import of a node's settings was found. The JSON read is `GetNodeInfo` (`PCGToolset.h:~266`) or ObjectToolset `GetProperties :87`, then write back with the setter. That is the same route, so it adds nothing.
- **1d.** Gravity (`Private/Nodes/PVGravitySettings.h:32`, `Gravity` 0-10, `AngleCorrection`), Carve (`PVCarveSettings.h:35`) and Seed Generator (`PVSeedGeneratorSettings.h:38`) hold plain `USTRUCT()` params, so Python cannot see them but the JSON setter can. Foliage Distributor has `RandomSeed` int32 (`PVFoliageDistributorSettings.h:63-64`), which changes leaf layout only, not tree shape. The Grower itself has the real shape controls: `Phyllotaxy`, `Bifurcation`, `Phototropism`, `GravityParams`, `AgeSenescence`. The Scale node is Python-visible (x4). Point Scatter was not opened.
- **1e, yes, but not needed first.** A shim is an editor-only function library taking (graph path, seed, cycles, height) and doing an `FProperty` write. The project is Blueprint-only (no `ue/Source`; `ue/Plugins/Site2SimBuild` is Python content only). It needs a C++ module and plugin, and VS 2022 17.14 with the C++ game workload and Windows SDK 26100 (D-009). VS Community and Build Tools 2022 are both installed; their versions were not checked. Skip it unless step 5 fails.

## 2. Engine-shipped PVE samples
Folder `Engine/Plugins/Experimental/ProceduralVegetationEditor/Content/SampleAssets/` (560 MB for all plugin content):
- `StarterContent/ConiferTree_01` 159 MB (graph `PVE_Sample_Conifer_Tree_01`, mesh `PVE_Conifer_01`), `DeciduousTree_01` 218 MB, `Deciduous_Shrub_01` 4 MB, `Plant_01` 6 MB.
- 10 grower presets in `StarterContent/Presets/`, 5-8 KB each: `Leaf_Tree_01..04`, `Pine_01`, `Spruce_01`, `Spruce_02`, `Sapling_01`, `Shrub_01`, `Tropical_01`. Values are binary and unread.
- Four species folders hold only `.json` files, no asset: `Tree_Norway_Maple_01` (4 files, 25 MB), `Tree_European_Beech_01` (4, 52 MB), `Tree_European_QuakingAspen_01` (4, 34 MB), `Tree_Common_Hazel_01` (5, 36 MB). Not opened. They may be the data the Megaplants import.
- Wind: `WindSettings/Default{Tree,Sapling,GroundScatter}WindSettings`.
- Licence for shipping engine content: not verified. The UE EULA page returned 403. The plugin is Experimental, and a Fab listing says "not recommended for shipping projects".

## 3. Fab species (web)
- Free ($0.00), seller "Quixel Megaplants". The listing's licence field shows a dash. The seller page says only "Quixel assets are offered to you by Epic Games". A trade article says Fab Standard License applies (commercial use yes, no redistribution on their own). Needs UE 5.7+, the PVE plugin and `r.Nanite.Foliage`.
- Seen: Black Alder, Norway Maple Forest (Acer platanoides), Common Hazel, European Aspen, European Beech (80.lv article); Norway Spruce (Picea abies, listing fetched); Dead Pine (Pinus sylvestris), European Hornbeam, Rowan Saplings, Ginkgo (search snippets only). Third party: Greenleaf Vision conifer presets (forum post, not opened).
- Match to the site: maple (Norway maple, a stand-in for sugar and red), beech (European, a stand-in for American), pine (Scots dead pine, weak), spruce or the conifer presets as a hemlock stand-in (nothing named hemlock). Oak only the installed English Oak. No hickory, tulip poplar, ash, elm or sycamore found.
- Not fetched: the Fab category page and most listing pages (only one returned content), so the catalogue may be longer.

## 4. Girth
- Source: `IncrementalRadius` is "how much each branch thickens per cycle (in meters)", default 0.0033, UIMin 0.0005, UIMax 0.01, ClampMin 0.0001, no max (`PVGrowerParams.h:319-320`). Radius is then about cycles x IncrementalRadius, if the model is that simple (use sites `PVGrower.cpp:269, 2080, 3222` not read).
- At the default, 45 cycles (the `GrowthCycles` UIMax) gives radius about 0.15 m, so a 30 cm trunk. A 36 cm trunk needs `IncrementalRadius` about 0.0055 at 33 cycles. Raising it is the cheap way to thicken.
- Allometry: Forest Vegetation Simulator Northeast variant, Wykoff form `HT = 4.5 + exp(B1 + B2/(DBH+1))`, ft and in (FVS Staff 2008, rev. 2026, "Northeast (NE) Variant Overview", eq 4.1.2 and table 4.1.1, https://www.fs.usda.gov/fmsc/ftp/fvs/docs/overviews/FVSne_Overview.pdf). With B1 4.5084 and B2 -6.0116, which sit on the hemlock and sugar maple rows (the PDF table text was garbled, so the species mapping is a guess): a 10 m tree has DBH 11 cm, a 20 m tree 36 cm. The curve tops out at 29 m, so a 30 m tree has no value. Use a species row from the PDF for tall oak and tulip poplar.

## Not verified
Everything was read, none run. The setter on a PVE Grower node, and whether `unreal.ToolsetLibrary` exists in Python. Whether the Megaplants graphs hold a Grower node. The sample JSON contents. Engine-content licence. The FVS table species mapping. The radius model in `PVGrower.cpp`. The Point Scatter node. VS update state.
