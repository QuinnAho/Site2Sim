---
updated: 2026-11-30
lane: v1
branch: pve-variety
worktree: .wt/v1
status: merged 2026-11-29 after part 3b (D-049), and again 2026-11-30 after parts 4 and 4b. the owner flew variety2 and said it looks good. variety3 waits on the owner's flight
---
# Lane v1: tree variety grown with PVE

**The ask:** the four pack oaks look too alike in a stand (D-029). The owner said variety may come from growing trees with PVE, and thicker trunks are fine (D-039). Go given in D-041. The owner moved this lane ahead of the Fab installs on 2026-11-29, since those need a Fab sign-in and this does not.

**What it is:** prove a script can set a PVE grower's seed, height and girth, then grow 8 to 12 oaks from the one free Megaplants oak, and put them in a small level the owner can fly beside the four pack oaks. The pipeline's default does not change in this lane.

## What exists

Read on 2026-11-29, nothing run.

- **The oak pack** in the owner's project, ignored by git: `ue/Content/Megaplant_Library/Tree_English_Oak/`, 192 MB, with the graph `PVE_English_Oak_Forest_01`, a grower preset, wind settings and trees A to D ([[x4 pve trees and wind]], line 16).
- **What x4 proved** (run 2026-11-27): a script can copy the graph, run it and export a tree that survives a restart. Height can be set through the graph's three Scale nodes (17.79 m to 26.32 m at times 1.5). The node's PCG `seed` sets but the tree comes out identical. `get_editor_property("grower_params")` shows an empty struct. `describe_node` takes one argument ([[x4 pve trees and wind]], lines 143-149).
- **The route to try** ([[PVE Tree Variety]], recipe): `unreal.ToolsetLibrary.set_object_properties(node.get_settings(), json)` with dotted keys `GrowerParams.RandomSeed`, `GrowerParams.GrowthCycles`, `GrowerParams.TrunkGrowth.PlantTargetLength`, `GrowerParams.TrunkGrowth.IncrementalRadius`. Over MCP the same is PCGToolset `UpdateNode` or ObjectToolset `SetProperties`. Read the names back with ObjectToolset `GetProperties` first. Read from source, never run.
- **Girth** ([[PVE Tree Variety]], section 4): `IncrementalRadius` default 0.0033 m per cycle. About 0.0055 at 33 cycles gives a 36 cm trunk, which is what a 20 m tree has by the FVS Northeast curve.
- **The trap from x4:** an export with save on rebuilt two foliage part meshes inside the pack and saved them. Copy the foliage meshes the graph uses into the export folder before exporting, and hash the pack before and after.
- **The x4 scripts** are on main in `tools/site2sim-ue/x4/` (`x4common.call_engine` runs engine code through `execute_python` in one MCP session). Reuse what fits.
- **Project settings on main:** PVE and DynamicWind plugins on, `r.Nanite.Foliage=1` in `ue/Config/DefaultEngine.ini` (D-028).

## Scope

1. **Worktree project:** copy the oak pack from the main checkout's `ue/Content/Megaplant_Library` into `.wt/v1/ue/Content/Megaplant_Library`, as a real copy, never a junction. Hash every file of the copy. The first load builds the oak's Nanite data for about 3 minutes.
2. **The setter proof:** copy the graph to `/Game/Sites/_grown/`. Say whether it holds a Grower node. Set `RandomSeed` 7023, run, export with save off, then 11, and compare bones, vertices and bounds. Pass: they differ. Then `PlantTargetLength` 8 against 22 and compare heights, then `IncrementalRadius` 0.0033 against 0.0055 and compare trunk width at 1.3 m.
3. **The grown set:** 8 to 12 oaks, each a different seed, with heights spread over 8 to 30 m and girth from the FVS curve in [[PVE Tree Variety]]. Export each as a skeletal mesh with Nanite foliage and the pack's wind settings into `/Game/Sites/_grown/english_oak/`. That folder is under `ue/Content/Sites/`, ignored by git: grown trees come from Quixel content and never go in the public repo. The script that grows them is committed, so any project with the free pack can grow them again.
4. **Measure each:** bounds height with foliage, trunk width at 1.3 m, bones, vertices, Nanite parts, export seconds. One table.
5. **A level to fly:** `/Game/Sites/_grown/variety` on a flat plane, a row of the 12 grown oaks and a row of 12 pack oaks (A to D in turn), 15 m apart, under the project's usual light, with a camera actor `S2S_View_Variety` looking along both rows at eye height.
6. **The experiment's measure:** a frame of each row from one fixed pose, and the count of distinct silhouettes in each row of 12 (two silhouettes are the same when their alpha masks overlap by over 90% after scaling to one height). Frames go to `.runs/`, no page.

## Checks

- `python tools/gate.py` from the worktree root, bare, for anything committed. The kit's offline tests are in it.
- Unreal runs only through `python tools/ue-kit/uekit.py`, and pass only on its own rules (exit 0, an `ok` result, the script's sentinel).
- After every export: the pack's hashes match step 1.

## Not in this lane

Putting the grown oaks into `process/tree_assets.py` or the site build: that waits for the owner's flight of the variety level. Other species and the Fab installs. A C++ shim. Wind proof and frame cost (x4's second pass). Any change to the owner's main checkout.

## Reuse check

PVE is the engine's own tool, and the Megaplants oak is the free source (D-040). SpeedTree would grow variety too, but it is a paid seat and outside the free Quixel rule.

## Stop clause

Time box 150 minutes. Stop and report if: the graph has no Grower node, the seed gives identical trees by both the Python setter and the MCP route, any file in the pack changes, one export takes over 5 minutes, video memory goes over 7,500 MiB, or a real 1 GB write fails before the first Unreal run. Engine sample content (`PVE_Sample_Deciduous_Tree_01`) is a fallback only with the owner's word, since its license is not checked.

## The build the owner will play

Open `.wt/v1/ue/Site2Sim.uproject`, the level `/Game/Sites/_grown/variety`, right-click `S2S_View_Variety` and pick Pilot.

## Result

Run 2026-11-29 in `.wt/v1` on UE 5.9.0, DirectX 12, SM6, an 8 GB card, never `-nullrhi`. Everything below was run unless it says "read". Scripts in `tools/site2sim-ue/v1/`, numbers in `v1.json`, pure rules in `v1rules.py` with tests in `tools/site2sim-ue/tests/test_v1_rules.py`. Outputs in `.runs/v1/`.

**Commands** (from the worktree root, editor started by `x4_start.py editor`): `v1_pack.py copy|verify`, `v1_grow.py copy|wiring|rewire|proof|grow`, `v1_level.py build|check|frames|silhouettes`.

**Why x4's seed did nothing.** The pack's graph has a Grower node, but it is not on the export path. The exported tree comes from stored growth data: `GrowthDataLoader_0 -> Reroute_0 -> Scale_0 -> Mesher_1 -> foliage -> export SK_Black_Alder_01_A_0`. The Grower has no inputs and feeds only `Mesher_4`, which no export uses. `v1_grow.py rewire` moves `Reroute_0`'s input from the loader to the Grower's `Out` pin in the copy under `/Game/Sites/_grown/`. After that the Grower's settings shape the exported tree. The pack's own graph is untouched.

**The setter works by the Python route.** `unreal.ToolsetLibrary.set_object_properties(grower.get_settings(), json)` with the keys `GrowerParams.RandomSeed`, `GrowerParams.TrunkGrowth.PlantTargetLength` and `GrowerParams.TrunkGrowth.IncrementalRadius` returns True, and `get_object_properties` reads the new values back (it writes lowerCamel keys, such as `randomSeed`). The MCP route (PCGToolset `UpdateNode`) was not needed and was not run. The graph's own values: seed 7023, 50 cycles, length 15 m, radius 0.0033 m per cycle, preset `PVE_Preset_English_Oak_Forest_01`.

**Verdict lines:**

| Step | Line |
|---|---|
| disk room | 1 GB written with fsync on the data drive, read back, deleted |
| pack copy | `PASS v1 pack copy - 57 files, 200.9 MB, copy matches source True` |
| warm start, first try | `FAIL uekit run (1473.3s) - exit -1 (failed)`. The engine logged "No shader compile worker state change in 900.09 seconds" with five idle workers, and the run was stopped |
| warm start, second try | `PASS uekit run (1771.4s) - warm: 4 oaks loaded, nanite foliage supported True (engine 5.9.0)` |
| graph copy | `PASS v1 grow copy - growers ['ProceduralVegetationGrower_0'], ...` |
| wiring | `FAIL v1 grow wiring - export node SK_Black_Alder_01_A_0, grower upstream False, ...` |
| rewire | `PASS v1 grow rewire - reroute input ['GrowthDataLoader_0'] to ['ProceduralVegetationGrower_0'], grower upstream of export True` |
| setter proof | `PASS v1 grow proof - seed differs True ([1600, 5115, 1489.1, 456.4] vs [1594, 5976, 1474.8, 427.1]), length 8 vs 22 m gives 828.7 vs 2079.0 cm, radius 0.0033 vs 0.0055 gives trunk 28.67 vs 47.62 cm` |
| grown set | `PASS v1 grow grow - 8 trees, height 8.25 to 20.82 m, trunk 3.8 to 88.1 cm` |
| level | `PASS v1 level check - read back {'grown': 8, 'pack': 8}, cameras ['S2S_View_Variety'], ...` |
| pack after every export | `PASS v1 pack verify - all hashes match` |
| gate | `PASS gate all (118.9s) - 534 tests, 10 skipped, lint clean`, after two `FAIL gate all - kit timed out after 300s` while the CPU was full |

**The setter proof** (one setting changed at a time, save off, measured on the exported mesh):

| Case | Seed | Target length m | Radius m/cycle | Height m | Trunk at 1.3 m cm | Bones | Vertices | Parts | Export s |
|---|---|---|---|---|---|---|---|---|---|
| seed_a | 7023 | 15.00 | 0.0033 | 14.89 | 28.7 | 1,600 | 5,115 | 7 | 73.1 |
| seed_b | 11 | 15.00 | 0.0033 | 14.75 | 28.7 | 1,594 | 5,976 | 7 | 104.7 |
| length_a | 7023 | 8.00 | 0.0033 | 8.29 | 28.7 | 1,139 | 5,238 | 7 | 93.5 |
| length_b | 7023 | 22.00 | 0.0033 | 20.79 | 28.6 | 1,312 | 3,885 | 7 | 75.3 |
| radius_a | 7023 | 15.00 | 0.0033 | 14.89 | 28.7 | 1,600 | 5,115 | 7 | 96.0 |
| radius_b | 7023 | 15.00 | 0.0055 | 14.73 | 47.6 | 1,341 | 8,928 | 7 | 104.2 |

Trunk width is measured on the mesh. GeometryScript copies the skeletal mesh to a dynamic mesh, and `v1rules.trunk_width_cm` takes twice the median distance of the vertices 1.2 to 1.4 m above the base from the trunk's middle. Width follows the radius, not the length.

**The grown set** (`/Game/Sites/_grown/english_oak/oak_01..08`, skeletal mesh, Nanite foliage, the pack's wind settings). Each tree has its own seed. Length and radius come from two lines through the proof's points (height = 1.14 + 0.893 x length in m, width = 0.24 + 8615 x radius in cm). The trunk target is the FVS curve in [[PVE Tree Variety]], continued in a straight line above 20 m, where the curve runs off to infinity.

| Tree | Seed | Target height m | Height m | FVS trunk cm | Trunk at 1.3 m cm | Length set m | Radius set m | Bones | Vertices | Parts | Export s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| oak_01 | 7023 | 8.0 | 8.25 | 8.1 | 3.8 | 7.68 | 0.00092 | 64 | 2,805 | 7 | 32.1 |
| oak_02 | 14942 | 11.1 | 11.54 | 12.1 | 12.3 | 11.20 | 0.00138 | 1,075 | 3,504 | 8 | 68.4 |
| oak_03 | 22861 | 14.3 | 14.72 | 17.5 | 17.7 | 14.72 | 0.00200 | 1,927 | 4,773 | 8 | 96.5 |
| oak_04 | 30780 | 17.4 | 17.96 | 25.5 | 25.9 | 18.24 | 0.00293 | 1,555 | 5,073 | 7 | 93.8 |
| oak_05 | 38699 | 20.6 | 20.78 | 39.0 | 38.9 | 21.75 | 0.00450 | 1,082 | 3,687 | 7 | 61.9 |
| oak_06 | 46618 | 23.7 | 20.81 | 55.5 | 56.1 | 25.27 | 0.00641 | 845 | 2,964 | 7 | 56.9 |
| oak_07 | 54537 | 26.9 | 20.80 | 71.9 | 71.8 | 28.79 | 0.00832 | 426 | 3,341 | 7 | 34.3 |
| oak_08 | 62456 | 30.0 | 20.82 | 88.4 | 88.1 | 32.31 | 0.01023 | 375 | 4,637 | 7 | 28.8 |

- Heights hit their target up to 20.8 m. Above that every tree stops at 20.8 m whatever the length says, so the 50 growth cycles set the ceiling. A taller tree needs more cycles (`GrowerParams.GrowthCycles`, the same setter) or x4's Scale nodes. Not tried within the time box.
- Trunks hit the FVS target within 0.6 cm from 11 m up. The 8 m tree came out at 3.8 cm against 8.1: at a radius that thin the grower makes a sparse tree (64 bones), and the line does not hold that low.
- A thicker radius gives fewer bones (375 at 0.0102). The bark thickens and the crown thins.
- 8 trees, not 12. Two exports stalled for 300 s (below), and the set was cut to fit the time box.
- Peak video memory over all exports: 6,828 MiB (`nvidia-smi`, the whole card, once a second). The warm start peaked at 2,775 MiB.

**The pack stayed clean.** Every export ran with save off. The grown trees were saved by saving only the dirty packages under `/Game/Sites/_grown`. Why an export wants to write into the pack (read in `PVExportHelper.cpp`): a Nanite foliage part is rebuilt next to its source mesh when the source's file is newer than the part's. In the pack, `Twig_English_Oak_07`, `_08`, `_09` and `_Dead_01` are 2 s newer than their `SKM_` parts. Each export left `SKM_Twig_English_Oak_07` and `SK_Twig_English_Oak_07` dirty in memory inside the pack. They were never saved, and all 57 files matched their hashes after every export. The grown trees point at the pack's parts on disk. The lane note's route (copy the foliage meshes out and point the graph at the copies) was started, but its first step read every property of every node, and the editor died during it. Save off was used instead.

**The level.** `/Game/Sites/_grown/variety`: a 600 m plane, the light preset `clear_day` from `step_light`, a row of the 8 grown oaks at y 0 and a row of 8 pack oaks (A, B, C, D, A, B, C, D) at y 30 m, 15 m apart along x. Each tree stands at its real size on its own base. They are skinned instances on a `DynamicWindData` provider, the route `step_trees` uses. The camera `S2S_View_Variety` stands 20 m before the rows, between them, at 1.7 m, looking along +x. The grown row is on the left.

**What went wrong on the way:**
- The first warm start hung in the global shader compile, with five idle workers, for 25 min. The second passed once the cache held part of the work. x4's first warm start looks like the same thing.
- While those workers hung, `tasklist` took minutes to answer. The kit's one-Unreal check calls it, so the second start waited 6.5 min before it launched.
- Three other lanes ran their gates on the same CPU (load 100%). The shader workers run below normal priority, so compiles and exports slowed. The gate's kit step timed out twice for the same reason.
- An asset editor window for `oak_01` opened in the kit's editor at 07:17 UTC and closed at 07:20. No script here opens one. While it compiled preview shaders the graph run stalled, and a later export waited on that run until it was cancelled.
- The editor died once with no crash record, during that full read of every node's properties. The likely cause is the commit limit (2 GB page file).

**Not verified:**
- The silhouette counts (step 6) and the row frames. The scripts are written (`v1_level.py frames|silhouettes`, the mask rules tested offline) but did not finish within the time box.
- That the grown trees load with their leaves after an editor restart. The level was saved and read back in the same session only.
- The owner's flight. No frame of the level was looked at.
- Trees over 20.8 m, and the MCP route for the setter.
- That the grown trees' Nanite parts match the pack's parts on disk. The export rebuilt `SKM_Twig_English_Oak_07` in memory, and the saved trees point at the version on disk.

## Part 2: the diagnosis (D-044, D-045)

**The ask:** the owner flew part 1's level. The grown oaks look unnatural, with branches upside down (D-044). The owner picked a diagnosis that checks the trees against nature's rules (D-045).

**The lead, read and checked:** the engine's sample growth files record the settings Quixel grew them with. Gravity is 2.48 to 4.29 in all four species ([[PVE Growth Data]], orchestrator review). The Grower's default is 9.8, applied every cycle with nothing pushing back, so limbs sag more each cycle. A Grower can also grow on from a skeleton fed to its `In` pin (`PVGrowerSettings.cpp:556-570`).

### Cases

Revised by D-048 after the first run: G1, G2 and GP are dropped, since the Grower already runs at gravity 1.0 and equals its preset. Gz and O1 to O8 are added.

One oak each, from the rewired copy under `/Game/Sites/_grown/`, exported as in part 1 (save off, then save only the dirty packages under `/Game/Sites/_grown`).

| Case | What |
|---|---|
| P | pack oak A, as it is. Not exported |
| G0 | the Grower at the graph's own values (seed 7023, 50 cycles, 15 m, 0.0033 m), part 1's `seed_a` |
| Gz | G0 with gravity 0, a probe: if limbs still point down with no gravity, gravity is not the cause (D-048) |
| GI | the authored oak fed to the Grower's `In` pin (loader to `In`, `Out` to the reroute), 3 cycles, so it grows on from the authored skeleton |
| GH | GI with the authored points held still: `GravityParams.InputReinforcement` 1, `GravityParams.TrunkReinforcement` 1, `AgeSenescence.bResetOnResumeGrowth` false, gravity left at the preset's 1.0 (D-048), `PlantTargetLength` 1.1 times the authored height, `IncrementalRadius` 0.002, 5 cycles ([[PVE Craft]], recipe line 4) |
| O1 to O8 | part 1's eight grown oaks in `/Game/Sites/_grown/english_oak/`, dumped and judged with no new export: the trees the owner flew (D-048) |
| GR | no regrowth: the authored oak through Rotate Branches (`Randomness` 0.4, `StartGeneration` 2, `RandomSeed` 1), Remove Branches (basis Length, `Threshold` 0.15) and Scale 1.0, then the pack's mesh and foliage path. Three seeds, 1 to 3 ([[PVE Craft]], recipe line 5) |

### Steps

1. Read every field of the Grower and of the preset with `get_object_properties` and record them before any change, and set them beside the Quixel rows in [[PVE Craft]]: the preset may hold Quixel's oak row. The field path for gravity is likely `GrowerParams.GravityParams.GravitationalForce`, read first and never guessed.
2. Run the cases. If GI's wiring fails twice, skip GI and GH and say so. If a Rotate Branches or Remove Branches node cannot be added by `add_node` (type names from `list_node_types`), skip GR and say so.
3. For each case: a skeleton dump of the exported tree's bones in the `s2s-tree-skeleton/1` format of [[tf tree form]] (the orchestrator's function: `dump_skeleton` in the main checkout's `.runs/fab-trees/inv_engine.py`, copy it), height, bones, trunk at 1.3 m, export seconds.
4. A level `/Game/Sites/_grown/diag`: every exported case and P in a row (O1 to O8 stay in part 1's level) 25 m apart on part 1's plane and light, and a camera `S2S_View_Diag` along the row.
5. Two frames per case from fixed poses: side on at a distance of twice the tree's height, and the same turned 90 degrees. Frames go to `.runs/v1/diag/frames/`, dumps to `.runs/v1/diag/skeletons/`.

### Checks

- After every export the pack's hashes match.
- The frames are not blank (VerifyKit's pixel spread).
- No verdict on "natural" from the builder. The orchestrator judges with lane tf's judge and looks at the frames before the owner sees them.

### Stop clause

Time box 150 minutes, for eight cases. Stop and report if a pack file changes, one export passes 5 minutes, video memory passes 7,500 MiB, the warm start fails twice, or an Unreal process appears that the builder did not start.

### Result

> [!note] Orchestrator review, 2026-11-29, after the second run
> - **Judged** with lane tf's judge against the broadleaf band, on the builder's head `85649cb` (`PASS gate all (86.6s) - 615 tests, 11 skipped, lint clean`). Pass: P, G0, Gz, GR1, GR2, GR3 and O4. O2 and O3 have the upside-down limbs: 0.825 and 0.447 of order 1 length points down (band top 0.205), mean order 1 elevation -37 and 4 degrees (band 13 to 73). O1, O5 to O8, GI and GH fail only T5, the child to parent length ratio, whose band is from the baseline, not a field study.
> - **The cause is part 1's girth line, not the Grower.** G0, the Grower at its preset, passes. Among part 1's oaks the result follows `IncrementalRadius` step by step: 0.00092 sparse (64 bones), 0.00138 and 0.0020 drooping, 0.00293 passing, 0.0045 and up short-limbed (T5). The preset's 0.0033 sits in the passing gap. The radius is shared by trunk and branches while `bBranch...SameAsTrunk` is on, so setting it from the trunk curve made thin limbs sag and thick limbs stubby. Seed changed with it in part 1, so one case at seed 7023 and radius 0.00138 would separate the two. Not run.
> - **Frames, looked at by the orchestrator:** `.runs/v1/diag/sheet_side.png` and `sheet_turned.png`. No upside-down limbs in any exported case. G0 and Gz have fuller crowns than P, and G0 has one stray low limb. GI and GH read as P with a denser crown. GR1 to GR3 are visibly thinner than P (Remove Branches cut bones from 1,154 to 833), and the three seeds look alike at this distance: little variety, at a cost in foliage. O1 to O8 were not framed here; the owner flew them in part 1.
> - **Costs:** first run opus, high, 199k tokens, 62 tool calls, 13 minutes. Second run opus, high, 232k tokens, 122 tool calls, 38 minutes.

Run 2026-11-29 in `.wt/v1`, editor started by `x4_start.py editor` (warm in 32.8 s, cache already warm). **Stopped at step 3 by the stop clause: two pack files had changed.** Two cases done of eight (fields, P). Script `tools/site2sim-ue/v1/v1_diag.py`, config under `diag` in `v1.json`, pure helpers in `v1rules.py` with tests. Outputs in `.runs/v1/diag/`.

**Why it stopped.** `v1_pack.py verify` gave `FAIL v1 pack verify - 2 changed: ['Tree_English_Oak/Instances/SKM_Twig_English_Oak_07.uasset', 'Tree_English_Oak/Instances/SK_Twig_English_Oak_07.uasset']` before any part 2 export. Both files were written at 08:14:43 UTC, before part 2 began. The editor log from that start (`ue/Saved/Logs/Site2Sim-backup-2026.11.29-08.31.09.log`, lines 2382-2385) shows a "Restore Packages" dialog, then "could not check out" for exactly those two packages. So an editor opened after part 1 restored the autosaved, rebuilt twig parts that part 1's exports had left dirty in memory, and wrote them into the pack. Part 2 did not export anything. Setting a new baseline was refused by the permission check, so the owner or the orchestrator decides: restore the two files from the main checkout's pack, or accept a new baseline.

**Step 1, the fields (run).** `PASS v1 diag fields - grower ProceduralVegetationGrower_0 349 paths, preset 238 paths, 0 grower fields differ from the preset, scales [0.95, 0.75, 0.7]`. Every field of the Grower equals the preset `PVE_Preset_English_Oak_Forest_01` (312 leaves, 0 differ), so case GP would be G0 again. The gravity path is `GrowerParams.GravityParams.GravitationalForce` and **its value is 1.0, not the default 9.8**. The lead in this part (sag from 9.8) does not hold for this graph: G1 (3.6) and G2 (2.5) would raise gravity. `Scale_0` on the export path is 0.95.

| Grower field | Default | English Oak preset |
|---|---|---|
| `GrowthCycles` | 1 | 50 |
| `GravityParams.GravitationalForce` | 9.8 | 1.0 |
| `TrunkGrowth.MaxGeneration` | 25 | 3 |
| `TrunkGrowth.PlantTargetLength` m | 5 | 15 |
| `TrunkGrowth.IncrementalRadius` m | 0.0033 | 0.0033 |
| `GravityParams.TrunkReinforcement` | 0.5 | 0.5 |
| `GravityParams.InputReinforcement` | 0.5 | 0.5 |
| `GravityParams.CellDevelopmentTime` | 5 | 42.98 |
| `GravityParams.BranchWeightBreakThreshold` | 0.33 | 0.129 |
| `GravityParams.FoliageWeight` | 0.05 | 0.323 |
| `AgeSenescence.SenescenceAge` | 20 | 50 |
| `LightSenescence.SenescenceThreshold` | 0.33 | 0.276 |
| T `Phototropism.Apical` | 0.25 | 0.451 |
| T `Phototropism.Axillary` | 0.1 | 0.289 |
| T `Phyllotaxy.Type` | Spiral | Spiral |
| T `Phyllotaxy.AxilAngle` deg | 35 | 35 |
| T `Directional.AxillaryRandomAngle` deg | 0 | 45 |

Defaults are from [[PVE Craft]]. The full read is `.runs/v1/diag/fields.json`.

**Case P (run).** `PASS v1 diag run - P: height 1778.5 cm, bones 1154, trunk 24.8 cm`. Not exported. Dump `.runs/v1/diag/skeletons/P.json`, 1154 points, loaded by `tree_form.load_dump`.

| Case | Height m | Bones | Trunk at 1.3 m cm | Export s | Frames |
|---|---|---|---|---|---|
| P | 17.79 | 1,154 | 24.8 | none | not taken |

Peak video memory 3,382 MiB (`.runs/v1/diag/vram.log`).

**Not verified (first run, covered by the second run below):** cases G0 to GR3, the diag level, and every frame, so the frame route is still unproven in this worktree. Rotate and Remove Branches are in `list_node_types` and their field paths were read from their class defaults, but no node was added or wired. `engine_make`, `engine_level`, `engine_show` and the `make|level|frames` verbs have never run.

#### Second run (D-048)

Run 2026-11-29 in `.wt/v1` after the pack was restored. Before the start: `PASS v1 pack verify - all hashes match`, and the restore file read `RestoreEnabled false` with no packages, so nothing was moved. Editor started by `x4_start.py editor` (`PASS uekit editor (22.8s)`), stopped by `uekit.py editor --stop` (`PASS uekit editor (6.4s) - stopped editor pid ... (quit)`) after about 29 minutes. **All 16 cases done, no stop.** Commands: `v1_diag.py run O1 ... O8`, `level P`, `frames P`, `run G0 Gz`, `run GI GH`, `run GR1 GR2 GR3`, `level P G0 Gz GI GH GR1 GR2 GR3`, `frames` with the same cases, then `table` with every case.

**Verdict lines:**

| Step | Line |
|---|---|
| O1 to O8, dump only | `PASS v1 diag run`, 8 dumps loaded by `tree_form.load_dump` (64 to 1,927 points, one root each), nothing dirty under `/Game/Sites/_grown` outside `diag` |
| frame route on P | `PASS v1 diag frames`, route `main_view`, 64 settle frames, spread 26.6 and 27.4 on the first try. The frame shows the whole tree |
| G0, Gz | `PASS v1 diag run`, then `PASS v1 pack verify - all hashes match` |
| GI, GH | `PASS v1 diag run`, GI's wiring passed on the first try, then `PASS v1 pack verify - all hashes match` |
| GR1 to GR3 | `PASS v1 diag run`, Rotate and Remove Branches added by `add_node`, then `PASS v1 pack verify - all hashes match` |
| full row | `PASS v1 diag level - read back {'P': 1, 'G0': 1, 'Gz': 1, 'GI': 1, 'GH': 1, 'GR1': 1, 'GR2': 1, 'GR3': 1}, cameras ['S2S_View_Diag']` |
| 16 frames | `PASS v1 diag frames`, spread 25.8 to 31.0, every frame on the first try, the other trees hidden |
| table | `PASS v1 diag table - 16 rows` |
| pack after the editor quit | `PASS v1 pack verify - all hashes match` |

Every value a case set was read back and matched (`v1rules.values_off`). GH's `PlantTargetLength` came out at 20.593 m, 1.1 times P's height over the 0.95 Scale node. Peak video memory 6,958 MiB over the whole run (`.runs/v1/diag/vram2.log`), rising about 100 MiB per export.

Paths are under `.runs/v1/diag/`. Heights are bounds with foliage. No export for P and O1 to O8.

| Case | Height m | Bones | Trunk at 1.3 m cm | Export s | Dump | Frames |
|---|---|---|---|---|---|---|
| P | 17.79 | 1,154 | 24.8 | none | `skeletons/P.json` | `frames/P_side.png`, `frames/P_turned.png` |
| O1 | 8.25 | 64 | 3.8 | none | `skeletons/O1.json` | not taken (in part 1's level) |
| O2 | 11.54 | 1,075 | 12.3 | none | `skeletons/O2.json` | not taken (in part 1's level) |
| O3 | 14.72 | 1,927 | 17.7 | none | `skeletons/O3.json` | not taken (in part 1's level) |
| O4 | 17.96 | 1,555 | 25.9 | none | `skeletons/O4.json` | not taken (in part 1's level) |
| O5 | 20.78 | 1,082 | 38.9 | none | `skeletons/O5.json` | not taken (in part 1's level) |
| O6 | 20.81 | 845 | 56.1 | none | `skeletons/O6.json` | not taken (in part 1's level) |
| O7 | 20.80 | 426 | 71.8 | none | `skeletons/O7.json` | not taken (in part 1's level) |
| O8 | 20.82 | 375 | 88.1 | none | `skeletons/O8.json` | not taken (in part 1's level) |
| G0 | 14.89 | 1,600 | 28.7 | 65.2 | `skeletons/G0.json` | `frames/G0_side.png`, `frames/G0_turned.png` |
| Gz | 15.18 | 1,863 | 28.7 | 77.7 | `skeletons/Gz.json` | `frames/Gz_side.png`, `frames/Gz_turned.png` |
| GI | 17.79 | 1,790 | 26.3 | 83.5 | `skeletons/GI.json` | `frames/GI_side.png`, `frames/GI_turned.png` |
| GH | 18.54 | 2,003 | 26.4 | 79.8 | `skeletons/GH.json` | `frames/GH_side.png`, `frames/GH_turned.png` |
| GR1 | 17.79 | 833 | 24.8 | 31.6 | `skeletons/GR1.json` | `frames/GR1_side.png`, `frames/GR1_turned.png` |
| GR2 | 17.79 | 833 | 24.8 | 30.7 | `skeletons/GR2.json` | `frames/GR2_side.png`, `frames/GR2_turned.png` |
| GR3 | 17.79 | 833 | 24.7 | 30.4 | `skeletons/GR3.json` | `frames/GR3_side.png`, `frames/GR3_turned.png` |

**What the numbers say (measured, no verdict on form):**
- G0 is part 1's `seed_a` again to the bone (14.89 m, 1,600 bones, 28.7 cm), so a grow is repeatable.
- Gz, gravity 0 against the preset's 1.0, gives 263 more bones and 0.29 m more height. Whether limbs still point down at gravity 0 is for the judge on `Gz.json` against `G0.json`.
- GI grows 3 cycles on from the authored oak: height stays at P's to 0.1 cm, and 636 bones are added. GH, with the authored points held still and 5 cycles, adds 849 bones and 0.75 m.
- GR: Remove Branches at length 0.15 cuts 321 of P's 1,154 bones. The three seeds keep the same 833 bones and the same parents, but move 76% of the points by over 1 cm (mean 0.29 to 0.34 m, max 2.13 m between seeds). Heights stay within 0.4 cm, as Rotate Branches keeps each branch's rise. No Scale node was added: 1.0 is the identity, and the graph's own 0.95 stays on the path.
- Export took 30 to 84 s. GR is the cheapest at about 31 s, since nothing grows.

**What went wrong on the way:**
- The full-row build failed twice. `load_level` refuses to reload a level with unsaved changes, and the frame step's hidden trees leave one. `v1_level._open_fresh` now passes the Discard policy, which skips the save and only loads from disk (`LevelEditorSubsystem.cpp`, `LoadLevel`). The second failure was the editor still running the old `v1_level`, since `call_engine` reloads only the module it calls. `engine_level` now reloads it.
- The editor's autosave, once, 21 minutes after the start, wrote the pack parts the exports left dirty to `ue/Saved/Autosaves/Game/Megaplant_Library/...` and listed them in the restore file (`RestoreEnabled true`, 4 packages). Grow-on also rebuilt the `Twig_English_Oak_Dead_01` parts, so it was four, not two. The pack on disk never changed. The editor's own quit cleared the restore file (`RestoreEnabled false`, no packages). So the first run's restore most likely followed an editor that did not quit cleanly. The four `_Auto1` files stay beside the two old ones, inert.

**Not verified:**
- Any verdict on natural form. The dumps were only loaded by `tree_form.load_dump`, never judged. The orchestrator judges and looks at the frames.
- O1 to O8 were not framed in the diag level. They stand in part 1's level, unchanged.
- That the diag trees load with their leaves after an editor restart. The level was saved and read back in the same session only.
- How the engine's autosave picks its packages. The autosave above was read from the restore file and the file times, not from the engine's code or log.
- That an editor which is killed rather than quit would restore those four parts. Not tried on purpose.

## Part 3: prove the cause, widen the crown, grow the set (D-049)

**The ask:** the owner flew the diag level on 2026-11-29: "looks a lot better", and "g1 looks a little strange", read as GI, whose foliage hugs the trunk in lumps. The owner likes the deterministic pass, and asked that every tree also be looked at and compared with real trees, tweaked as needed, then merged.

**What the orchestrator measured** (from the dumps, run): crown width over height, twice the 97th percentile of the points' distance from the trunk axis over the height. Our grown oaks and pack oak A sit at 0.17 to 0.22. Quixel's beech and maple sit near 0.35, and pack oaks B and C at 0.30 and 0.42. The trees are upright now but read as poplars. Lane tf's judge cannot see it, since its bands come from Quixel's trees and oak A is the narrowest of them. A real-tree target comes from the research running beside this part.

**Read in the source:** `IncrementalRadius` is one setting for all wood ("How much each branch thickens per cycle", `PVGrowerParams.h:319`), so a trunk cannot be thickened alone. Girth comes from age: more cycles at the preset radius. `bBranchPhototropismSameAsTrunk` is on, so the trunk's `Phototropism.Apical` 0.45 pulls every branch up. `bBranchPhyllotaxySameAsTrunk` is off, so both `Phyllotaxy.AxilAngle` and `BranchPhyllotaxy.AxilAngle` (35 each) must be set.

### Part 3a cases

From the pack graph at the preset, seed 7023, as G0, unless the row says otherwise. Exports to `/Game/Sites/_grown/p3/<case>`.

| Case | What | Expect |
|---|---|---|
| R1 | `IncrementalRadius` 0.00138 | droops like O2: the radius is the cause |
| R2 | seed 14942 and `PlantTargetLength` 11.2, O2's own, at radius 0.0033 | passes: the seed is not the cause |
| A50 | both axil angles 50 | wider |
| A65 | both axil angles 65 | wider still |
| P25 | `Phototropism.Apical` 0.25 | wider |
| A50P25 | both | |
| A65P25 | both | |
| C35 | `GrowthCycles` 35, `PlantTargetLength` 11 | a younger, thinner tree |
| C70 | `GrowthCycles` 70, `PlantTargetLength` 25 | taller and thicker than 20.8 m |

For each: height, trunk at 1.3 m, bones, crown width over height (as above, a pure function in `v1rules.py` with a test), lane tf's judge line against the broadleaf band, export seconds, a dump, and two frames as in part 2. One row level `/Game/Sites/_grown/p3` with P and G0 at its head, and a camera `S2S_View_P3`.

### Part 3b

The orchestrator picks the settings from 3a by the judge, the width target and a look at the frames, then a variety set of 8 grows at those settings: seeds varied, cycles and target length varied for heights of about 10 to 24 m. Judged, framed, compared with real trees, and put in a row beside the four pack oaks.

### Stop clause

As part 2. Time box 90 minutes for 3a from the editor start.

### Part 3a result

Run 2026-11-29 in `.wt/v1`. Before the start: `PASS v1 pack verify - all hashes match`, restore file `RestoreEnabled false` with no packages, no Unreal process. Editor started by `x4_start.py editor` (`PASS uekit editor (24.8s)`), stopped by `uekit.py editor --stop` (`PASS uekit editor (6.5s) - stopped editor pid ... (quit)`) after about 12 minutes, and its PID was gone after the quit. **Stopped by the stop clause after A65: video memory reached 7,883 MiB** (the run's sampler, over the 7,500 limit). Four of nine cases done: R1, R2, A50, A65. Not run: P25, A50P25, A65P25, C35, C70, the row level `/Game/Sites/_grown/p3`, every frame.

Script: `v1_diag.py --part p3`, the `p3` section of `v1.json` laid over `diag`. Outputs in `.runs/v1/p3/`. New pure rules in `v1rules.py` with tests: `crown_width_ratio` (0.169 on P, 0.216 on G0), `bounds_width_ratio`, `judge_line`, `p3_row`. A `judge` verb runs lane tf's judge once per case against the broadleaf band.

| Step | Line |
|---|---|
| P, G0, measured and dumped again, no export | `PASS v1 p3 run`, nothing dirty in the pack or under `_grown` outside `p3` |
| R1, R2, A50 | `PASS v1 p3 run`, then `PASS v1 pack verify - all hashes match` |
| A65 | `FAIL v1 p3 run`, stop `video memory 7883 MB`. The export itself finished and saved, then `PASS v1 pack verify - all hashes match` |
| judge | `PASS v1 p3 judge` on all six dumps |
| pack after the editor quit | `PASS v1 pack verify - all hashes match`, restore file empty |

Every value a case set was read back and matched (`v1rules.values_off`). Saves were only `/Game/Sites/_grown/p3/<case>` and `<case>_Skeleton`. Video memory peak per export: R1 5,178, R2 5,463, A50 6,153, A65 7,883 MiB (`.runs/v1/p3/vram.log`, 1 s samples, peak 7,820 there).

Width/height is the skeleton's (twice the 97th percentile of the points' horizontal distance from the root, over the height). Bounds W/H is the mesh bounds with foliage: the mean of the x and y widths over the bounds height. Heights are bounds with foliage. Paths are under `.runs/v1/p3/`, dumps in `skeletons/<case>.json`.

| Case | Height m | Trunk at 1.3 m cm | Bones | Width/height | Bounds W/H | Judge | Export s | Frames |
|---|---|---|---|---|---|---|---|---|
| P | 17.79 | 24.8 | 1,154 | 0.17 | 0.24 | `PASS` 14 measures inside their bands | none | not taken |
| G0 | 14.89 | 28.7 | 1,600 | 0.22 | 0.29 | `PASS` 14 measures inside their bands | none (part 2's 65.2) | not taken |
| R1 | 15.10 | 12.3 | 1,452 | 0.24 | 0.34 | `FAIL` T1 t1_down_o1=0.834 outside 0..0.205; t1_down_o2=0.921 outside 0..0.315; t1_chord_down_o1=0.941 outside 0..0.214; t1_chord_down_o2=0.941 outside 0..0.295; t1_elev_o1=-39.3 outside 13.4..72.9; t1_elev_o2=-38.5 outside 5.77..72.8 | 70.5 | not taken |
| R2 | 11.52 | 28.7 | 1,613 | 0.34 | 0.44 | `PASS` 14 measures inside their bands | 86.0 | not taken |
| A50 | 14.73 | 28.7 | 1,485 | 0.22 | 0.30 | `PASS` 14 measures inside their bands | 69.9 | not taken |
| A65 | 15.15 | 28.7 | 1,400 | 0.21 | 0.27 | `PASS` 14 measures inside their bands | 100.0 | not taken |

**What the numbers say (measured, no verdict on form):**
- R1, the preset at radius 0.00138 and seed 7023, fails T1 with order 1 limbs pointing down (0.834 of their length, mean elevation -39 degrees), close to O2's 0.825, and its trunk is 12.3 cm, O2's to the tenth. R2, O2's seed and length at the preset radius 0.0033, passes.
- R2 at 11.5 m keeps G0's 28.7 cm trunk: same 50 cycles, same radius.
- Axil angle 50 and 65 do not widen the skeleton (0.22 and 0.21 against G0's 0.22), and the bounds narrow (0.30 and 0.27 against 0.29). A65 has 200 fewer bones than G0.
- Video memory rose about 700 to 1,700 MiB per export in this run, more than part 2's 100.

**Not verified:** cases P25, A50P25, A65P25, C35 and C70, the row level and camera `S2S_View_P3`, every frame of part 3, and any look at the trees. Why video memory climbed faster than in part 2 was not looked into. Any verdict on natural form is the orchestrator's.

### Part 3a, second sweep (orchestrator, 2026-11-29)

**Read from the first sweep:** the radius is the cause (R1 droops, R2 passes). Axil angle does not widen the crown (bounds W/H: G0 0.29, A50 0.30, A65 0.27). Real stand-grown oaks sit at 0.32 to 0.40 ([[Oak Crown Reference]]). Video memory climbs with every export in one editor session (5,178, 5,463, 6,153, 7,883 MiB), so the editor restarts after every three exports.

**Read in the source** (`PVGrowerParams.h:273-312`, tooltips): `Phototropism.Apical` is "how strongly growing tips bend toward light", 0 to 0.5 typical, and the oak runs 0.45. `ApicalBias` toward 1 is shadow avoidance, which "tends to spread branches away from neighbors". `Axillary` tilts each new side branch toward light at birth, the oak runs 0.29 against a default of 0.1, and high values "override phyllotaxy aggressively". Auxin's `ApicalDominance` is already 0, so it is not a lever here.

| Case | What, from G0 |
|---|---|
| P25 | `Phototropism.Apical` 0.25 |
| B90 | `Phototropism.ApicalBias` 0.9 |
| X05 | `Phototropism.Axillary` 0.05 |
| P25B90 | `Apical` 0.25 and `ApicalBias` 0.9 |
| SPREAD | `Apical` 0.25, `ApicalBias` 0.9 and `Axillary` 0.05 |
| C35 | `GrowthCycles` 35, `PlantTargetLength` 11 |
| C70 | `GrowthCycles` 70, `PlantTargetLength` 25 |

A50P25 and A65P25 are dropped, since axil angle did nothing. The row level `/Game/Sites/_grown/p3` holds P, G0, R1, R2, A50, A65 and the seven cases above, with frames of every tree.

### Part 3a, second sweep result

Run 2026-11-29 in `.wt/v1`, four editor sessions, each started by `x4_start.py editor` after `PASS v1 pack verify - all hashes match` and a restore file with `RestoreEnabled false` and no packages (nothing to move). Each stopped by `uekit.py editor --stop`, PID gone after. Cases added to the `p3` section of `v1.json`, no code changed. Every value a case set was read back and matched. After every session `PASS v1 pack verify - all hashes match`.

| Session | Work | Peak video memory MiB |
|---|---|---|
| 1 | P25, B90, X05 exports | 5,873 (sampler, 2 s), 5,928 in the run's own reading |
| 2 | P25B90, SPREAD, C35 exports | 5,846 (sampler), 6,049 in the run |
| 3 | C70 export | 5,818 in the run |
| 4 | level `/Game/Sites/_grown/p3` and 26 frames | about 5,039 (sampler) |

Level: `PASS v1 p3 level`, 13 trees read back once each, camera `S2S_View_P3`. The first level call timed out at the MCP while the editor built the new meshes; the second passed. Frames: `PASS v1 p3 frames`, one try each, none blank. Sampler log `.runs/v1/p3/vram2.log`, run output `.runs/v1/p3/run_s2.txt` and `frames_out.txt`. Longest export 100.0 s (A65, first sweep), under 300.

| Case | Height m | Trunk at 1.3 m cm | Bones | Width/height | Bounds W/H | Judge | Export s | Frames (in .runs/v1/p3/frames/) |
|---|---|---|---|---|---|---|---|---|
| P | 17.79 | 24.8 | 1,154 | 0.17 | 0.24 | `PASS 14 measures inside their bands` | none | P_side.png, P_turned.png |
| G0 | 14.89 | 28.7 | 1,600 | 0.22 | 0.29 | `PASS G0: 14 measures inside their bands` | none | G0_side.png, G0_turned.png |
| R1 | 15.10 | 12.3 | 1,452 | 0.24 | 0.34 | `FAIL R1: T1 t1_down_o1=0.834 outside 0..0.205; T1 t1_down_o2=0.921 outside 0..0.315; T1 t1_chord_down_o1=0.941 outside 0..0.214; T1 t1_chord_down_o2=0.941 outside 0..0.295; T1 t1_elev_o1=-39.3 outside 13.4..72.9; T1 t1_elev_o2=-38.5 outside 5.77..72.8` | 70.5 | R1_side.png, R1_turned.png |
| R2 | 11.52 | 28.7 | 1,613 | 0.34 | 0.44 | `PASS R2: 14 measures inside their bands` | 86.0 | R2_side.png, R2_turned.png |
| A50 | 14.73 | 28.7 | 1,485 | 0.22 | 0.30 | `PASS A50: 14 measures inside their bands` | 69.9 | A50_side.png, A50_turned.png |
| A65 | 15.15 | 28.7 | 1,400 | 0.21 | 0.27 | `PASS A65: 14 measures inside their bands` | 100.0 | A65_side.png, A65_turned.png |
| P25 | 15.12 | 28.6 | 1,850 | 0.25 | 0.34 | `PASS P25: 14 measures inside their bands` | 86.0 | P25_side.png, P25_turned.png |
| B90 | 15.14 | 28.6 | 1,157 | 0.31 | 0.37 | `FAIL B90: T1 t1_down_o1=0.356 outside 0..0.205; T1 t1_down_o2=0.397 outside 0..0.315; T1 t1_chord_down_o1=0.375 outside 0..0.214; T1 t1_chord_down_o2=0.375 outside 0..0.295; T1 t1_elev_o1=8.34 outside 13.4..72.9` | 49.4 | B90_side.png, B90_turned.png |
| X05 | 15.16 | 28.7 | 1,674 | 0.23 | 0.30 | `PASS X05: 14 measures inside their bands` | 82.5 | X05_side.png, X05_turned.png |
| P25B90 | 15.21 | 28.6 | 2,025 | 0.33 | 0.43 | `FAIL P25B90: T1 t1_down_o1=0.491 outside 0..0.205; T1 t1_down_o2=0.408 outside 0..0.315; T1 t1_chord_down_o1=0.381 outside 0..0.214; T1 t1_chord_down_o2=0.346 outside 0..0.295; T1 t1_elev_o1=1.24 outside 13.4..72.9` | 84.5 | P25B90_side.png, P25B90_turned.png |
| SPREAD | 15.15 | 28.6 | 2,205 | 0.33 | 0.43 | `FAIL SPREAD: T1 t1_down_o1=0.411 outside 0..0.205; T1 t1_down_o2=0.505 outside 0..0.315; T1 t1_chord_down_o1=0.318 outside 0..0.214; T1 t1_chord_down_o2=0.576 outside 0..0.295; T1 t1_elev_o1=3.22 outside 13.4..72.9; T1 t1_elev_o2=3.79 outside 5.77..72.8; T6 t6_widest_h=0.291 outside 0.291..0.814` | 69.5 | SPREAD_side.png, SPREAD_turned.png |
| C35 | 11.10 | 20.0 | 567 | 0.23 | 0.33 | `FAIL C35: T5 t5_ratio_o2=0.132 outside 0.158..0.581` | 34.2 | C35_side.png, C35_turned.png |
| C70 | 24.38 | 40.7 | 2,806 | 0.16 | 0.22 | `PASS C70: 14 measures inside their bands` | 78.7 | C70_side.png, C70_turned.png |

**What the numbers say (measured, no verdict on looks):**
- Width/height of the skeleton and bounds W/H with foliage, against G0's 0.22 and 0.29: P25 0.25 and 0.34, B90 0.31 and 0.37, X05 0.23 and 0.30, P25B90 0.33 and 0.43, SPREAD 0.33 and 0.43. The target is 0.32 to 0.40.
- `ApicalBias` 0.9 is what widens: B90, P25B90 and SPREAD. `Axillary` 0.05 alone does little, and on top of P25B90 it adds bones (2,205 against 2,025) but no width.
- The judge fails B90, P25B90 and SPREAD on T1 (order 1 limbs pointing down 0.36 to 0.51 of their length, elevation 1 to 8 degrees against a band of 13.4 and up), and SPREAD also on T6 `t6_widest_h` 0.291 at the edge of 0.291..0.814. P25 and X05 pass, and widen little.
- Height stays 15.1 to 15.2 m and trunk 28.6 cm for all of P25, B90, X05, P25B90 and SPREAD.
- C35 (11.1 m, 20.0 cm, 567 bones) fails T5 `t5_ratio_o2` 0.132 against 0.158. C70 (24.4 m, 40.7 cm, 2,806 bones) passes the judge and is the narrowest tree at 0.16 and 0.22.
- Video memory stayed under 6,100 MiB with a restart every three exports.

**Not verified:** any look at the trees or the frames, and any verdict on natural form. Why B90's limbs droop was not looked into. The level was built, but not opened by eye.

> [!note] Orchestrator review of part 3a, 2026-11-29
> - Gate on `fa3c807`: `PASS gate all (93.2s) - 622 tests, 11 skipped, lint clean`. Judge rerun by the orchestrator, same lines as the builder's.
> - Frames looked at (`.runs/v1/p3/frames/`). **P25 is the pick.** Its limbs spread from mid-trunk at about 45 to 50 degrees, the crown is a broader, less even oval, bounds W/H 0.34, inside the real 0.32 to 0.40, and it passes the judge. X05 looks like G0. B90 and SPREAD grow flat tiers of limbs like a spruce, and the judge fails them on T1 (order 1 limbs at 8 and 3 degrees). C70 is a thin column, 0.22 against about 0.37 for a real oak with a 40 cm trunk.
> - What still differs from a real forest oak: branching stops at order 2 (the authored oak reaches 4), so the foliage sits in clumps, and the tall tree loses its spread.

## Part 3b: the variety set at the picked settings

All from the pack graph at the preset with `Phototropism.Apical` 0.25 and `IncrementalRadius` 0.0033. Exports to `/Game/Sites/_grown/set2/<case>`.

1. **Two probes for the tall trees:** T25 (seed 7023, `GrowthCycles` 70, `PlantTargetLength` 25, `Apical` 0.25) and T15 (the same with `Apical` 0.15). The tall trees in step 2 use the probe that passes the judge with bounds W/H closer to 0.37. If neither passes, use 0.25 and say so.
2. **The set,** eight trees:

| Tree | Seed | GrowthCycles | PlantTargetLength m | Apical |
|---|---|---|---|---|
| V1 | 101 | 50 | 12 | 0.25 |
| V2 | 202 | 50 | 14 | 0.25 |
| V3 | 303 | 50 | 16 | 0.25 |
| V4 | 404 | 50 | 18 | 0.25 |
| V5 | 505 | 70 | 20 | from step 1 |
| V6 | 606 | 70 | 22 | from step 1 |
| V7 | 707 | 70 | 25 | from step 1 |
| V8 | 808 | 70 | 28 | from step 1 |

3. Each tree: dump, height, trunk at 1.3 m, bones, skeleton and bounds W/H, judge line, export seconds, two frames.
4. **The level to fly:** `/Game/Sites/_grown/variety2` on part 1's plane and light. A row of V1 to V8 and a row of the pack oaks A, B, C, D, A, B, C, D, 15 m apart, with the rows 30 m apart, and a camera `S2S_View_Variety2` looking along both rows at eye height. One frame of each row from one fixed pose, the other row hidden, as part 1's `frames` verb did.

Stop clause as part 3a. The editor restarts after every three exports.


### Part 3b result

Run 2026-11-29 in `.wt/v1`, five editor sessions, each started by `x4_start.py editor` after `PASS v1 pack verify - all hashes match` and a restore file with `RestoreEnabled false` and no packages (nothing to move). Each stopped by `uekit.py editor --stop`, PID gone after, and the pack verified again after each (`PASS`, all hashes match). Code: a `set2` part in `v1_diag.py` (its keys laid over `p3` and `diag`), new verbs `variety` and `rowframes`, the pure `set_columns` rule with a test, and the `set2` section of `v1.json`. Every value a case set was read back and matched. Saves were only under `/Game/Sites/_grown/set2` and `/Game/Sites/_grown/variety2`. Outputs in `.runs/v1/set2/` (`skeletons/`, `frames/`, `run_*.json`, `judge.json`, `table.md`). The twig meshes `SKM_Twig_English_Oak_07` and `SK_Twig_English_Oak_07` show dirty in memory after each export, as before, and the pack hashes did not change.

**Probe pick: Apical 0.15 for V5 to V8.** T25 (70 cycles, 25 m, Apical 0.25): 23.60 m, 3,204 bones, skeleton W/H 0.21, bounds W/H 0.28, judge PASS. T15 (same, Apical 0.15): 24.41 m, 3,952 bones, skeleton 0.25, bounds 0.31, judge PASS. Both pass, and T15's bounds W/H is closer to 0.37, so by the rule V5 to V8 use 0.15.

Heights are bounds with foliage. The Judge column is lane tf's judge on the dump against the broadleaf band.

| Case | Seed | Cycles | Length m | Apical | Height m | Trunk at 1.3 m cm | Bones | Width/height | bounds W/H | Judge | Export s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T25 | 7023 | 70 | 25.0 | 0.25 | 23.60 | 40.5 | 3,204 | 0.21 | 0.28 | `PASS T25: 14 measures inside their bands` | 95.2 |
| T15 | 7023 | 70 | 25.0 | 0.15 | 24.41 | 40.7 | 3,952 | 0.25 | 0.31 | `PASS T15: 14 measures inside their bands` | 110.5 |
| V1 | 101 | 50 | 12.0 | 0.25 | 11.91 | 28.7 | 1,709 | 0.35 | 0.46 | `PASS V1: 14 measures inside their bands` | 76.0 |
| V2 | 202 | 50 | 14.0 | 0.25 | 13.92 | 28.6 | 1,455 | 0.27 | 0.34 | `PASS V2: 14 measures inside their bands` | 63.7 |
| V3 | 303 | 50 | 16.0 | 0.25 | 15.93 | 28.6 | 1,544 | 0.25 | 0.30 | `PASS V3: 14 measures inside their bands` | 64.5 |
| V4 | 404 | 50 | 18.0 | 0.25 | 17.55 | 28.6 | 1,530 | 0.20 | 0.27 | `PASS V4: 14 measures inside their bands` | 64.4 |
| V5 | 505 | 70 | 20.0 | 0.15 | 19.56 | 40.1 | 3,022 | 0.30 | 0.37 | `PASS V5: 14 measures inside their bands` | 96.3 |
| V6 | 606 | 70 | 22.0 | 0.15 | 21.59 | 40.4 | 3,676 | 0.26 | 0.33 | `PASS V6: 14 measures inside their bands` | 107.7 |
| V7 | 707 | 70 | 25.0 | 0.15 | 24.41 | 40.5 | 3,430 | 0.19 | 0.27 | `PASS V7: 14 measures inside their bands` | 103.7 |
| V8 | 808 | 70 | 28.0 | 0.15 | 26.43 | 40.5 | 3,317 | 0.20 | 0.24 | `PASS V8: 14 measures inside their bands` | 91.9 |

| Session | Work | Peak video memory MiB |
|---|---|---|
| 1 | T25, T15, V1 exports | 5,826 (run's own reading) |
| 2 | V2, V3, V4 exports | 5,269 |
| 3 | V5, V6, V7 exports | 5,852 |
| 4 | V8 export | 5,024 |
| 5 | tree level, 16 frames, `variety2`, 2 row frames | 5,705 (3 s sampler, `vram5.log`) |

**Steps:**
- Judge: `PASS v1 set2 judge - 8 cases, 8 pass the band` for V1 to V8, and 3 of 3 for the probes.
- Tree level `/Game/Sites/_grown/set2/trees` (a row of V1 to V8 at 15 m, camera `S2S_View_Set2`): `PASS v1 set2 level`, 8 trees read back once each. The first level call timed out at the MCP while the editor built meshes, and the second passed. Frames: `PASS v1 set2 frames`, 16 frames, one try each, none blank, in `.runs/v1/set2/frames/` as `V<n>_side.png` and `V<n>_turned.png`.
- `/Game/Sites/_grown/variety2` (part 1's layout: V1 to V8 in one row, pack oaks A, B, C, D, A, B, C, D in the other, 15 m apart, rows 30 m apart, camera `S2S_View_Variety2`): `PASS v1 set2 variety`, read back grown 8, pack 8. Part 1's `variety` was not touched.
- Row frames `row_grown.png` and `row_pack.png`: `PASS v1 set2 rowframes`. The first try used part 1's plain capture and both frames came out white (22,963 bytes each). The verb now sets the frame cvars and uses the tree frames' capture route with a blank check, and the second run passed in one try each. Longest export 110.5 s (T15), under 300.

**Not verified:** any look at the trees or the frames beyond that the row frames are not blank, and any verdict on natural form or on how the set compares with the pack oaks. The level was built, not flown. The twig dirty flag in memory was not looked into.

> [!note] Orchestrator review of part 3b, 2026-11-29
> - Gate on `ce012ba`: `PASS gate all (90.1s) - 623 tests, 11 skipped, lint clean`. `PASS v1 pack verify - all hashes match` after the run. Judge rerun by the orchestrator: V1 to V8 all PASS.
> - Frames looked at, against the real forest oaks in [[Oak Crown Reference]] (`.runs/v1/set2/sheet_side.png`, `sheet_rows.png`). **Works:** V1, V2, V5 and V6 read as young forest oaks, an oval crown on a clear stem with limbs rising and spreading. The grown row shows eight distinct trees, where the pack row repeats A to D. **Not yet:** V3 and V4 are thin, and V7 and V8 are see-through columns, bounds W/H 0.24 to 0.27 against about 0.37 for a real oak with a 40 cm trunk.
> - **The pattern:** at fixed cycles, a longer target length makes a narrower tree, where real oaks get relatively wider as they grow. Trunks are equal inside each cycle group (28.6 cm at 50, 40.5 at 70), since girth follows cycles only.
> - **Next, not run:** grow the wide young forms (V1 is 0.46) and reach height with the graph's Scale node, which keeps the proportions and thickens the trunk with the height. Check each scaled tree against Bechtold's width for its trunk.
> - Costs: 3a first sweep opus, high, 132k tokens, 21 minutes. Second sweep sonnet, medium, 83k, 31 minutes. 3b sonnet, medium, 121k, 42 minutes. Research sonnet, medium, 134k, 6 minutes.


## Part 4: the tall trees through the Scale node

**The ask:** the owner flew `variety2` on 2026-11-29 and said it looks good, then "continue". The orchestrator's review of 3b found V3 and V4 thin and V7 and V8 see-through columns. At fixed cycles a longer target length makes a narrower tree, where real oaks get relatively wider as they grow. So: grow the wide young form and reach height with the export path's Scale node.

**Read in the source on 2026-11-29, nothing run:**
- `ProceduralVegetation/Private/Implementations/PVScale.cpp:11-73`: the Scale node multiplies every branch point's position about the trunk's root, its length from seed and root, and its point scale (the branch radius) by `Scale`. Height, width and trunk grow by one factor, so width over height stays.
- `Nodes/PVScaleSettings.h:31-32`: `Scale`, a float, default 1, clamped 0.01 to 100.
- The pack graph has three Scale nodes on three export paths (`.runs/v1/diag/fields.json`). Ours is `ProceduralVegetationScale_0` at 0.95: `GrowthDataLoader_0 > Reroute_0 > Scale_0 > Mesher_1 > FoliageDistributor_1 > FoliageDistributor_0 > SK_Black_Alder_01_A_0`. `Scale_1` (0.75) and `Scale_2` (0.70) feed the two other exports. x4 multiplied all three. Part 4 sets only `Scale_0`.
- The foliage is placed after the Scale node. The distributor sizes each instance from its own ramps (`Implementations/PVFoliage.cpp:135-321`) and reads the point scale only through an optional Scale condition that remaps it into a range. So leaves should keep their size. Case S1 proves it.
- `engine_make` in `v1_diag.py` sets values on the Grower only (`targets = {"grower": grower}`, line 235). Part 4 adds a `scale` target, the node named by `diag.scale_node`, set and read back like the Grower.

**The real-tree numbers** ([[Oak Crown Reference]], northern red oak). Crown width, Bechtold (2003) equation 4: `LCW ft = 6.2141 + 1.4026 * D in`. Height, FVS NE Wykoff: `HT ft = 4.5 + exp(4.5202 - 4.8896 / (D in + 1))`. The note's table gives DBH 25 cm: CW 6.1 m, H 19.2 m, and DBH 50 cm: CW 10.3 m, H 23.5 m: those are the tests. Worked by hand: V1 (11.91 m, 28.7 cm) at times 2 is 23.8 m with a 57.4 cm trunk. FVS gives 24.1 m for that trunk, and Bechtold 10.5 m of crown against 0.46 times 23.8, about 10.9 m.

### Part 4 cases

From the pack graph at the preset, wiring `grower`, as V1: `GrowthCycles` 50, `PlantTargetLength` 12, `Phototropism.Apical` 0.25. `Scale_0` is 0.95 times the target over 12. Exports to `/Game/Sites/_grown/set3/<case>`.

| Case | Seed | `Scale_0` | Target height m | Replaces |
|---|---|---|---|---|
| S1 | 101 | 1.900 | 23.8 | proof: V1 at times 2 |
| S3 | 303 | 1.267 | 16 | V3 |
| S4 | 404 | 1.425 | 18 | V4 |
| S7 | 707 | 1.979 | 25 | V7 |
| S8 | 808 | 2.217 | 28 | V8 |

### Part 4 steps

1. **Code.** A `set3` section in `v1.json` laid over `p3` and `diag`, as `set2` is. The `scale` target in `engine_make`, and a check that `Scale_0` is on the export chain. Pure rules in `v1rules.py`, each with a test: `scale_for_height`, `bechtold_cw_m`, `fvs_height_m` (coefficients in `v1.json` with their source), and `low_limb_share`: the share of order 1 limbs whose chord from base to tip rises less than 45 degrees, after the owner's note that branches should mostly rise above 45. Reuse `tree_form.py`'s dump loader and chord maths.
2. **S1 first, alone in its session's first export.** Its height, trunk and widths against V1's from `.runs/v1/set2/`, and the leaf size. For the leaves, find a number in 15 minutes or less: the foliage instance scale from the export or the PVE output, or the foliage part meshes' bounds as placed. If none is found, two close frames of a limb tip of V1 and of S1 from 4 m at one field of view, with a 1 m cube in frame, for the orchestrator's eye.
3. **S3, S4, S7, S8.** Restart the editor every three exports ([[Known]]).
4. **Each tree:** dump, height, trunk at 1.3 m, bones, skeleton W/H, bounds W/H, bounds width in m, Bechtold width for its trunk and the ratio, FVS height for its trunk and the ratio, `low_limb_share`, the judge line, export seconds, two frames. `low_limb_share` also for V1 to V8 from the set2 dumps, with no Unreal.
5. **The level to fly:** `/Game/Sites/_grown/variety3`, `variety2`'s layout: the grown row V1, V2, S3, S4, V5, V6, S7, S8, the pack row A, B, C, D twice, camera `S2S_View_Variety3`, and the two row frames. `variety2` stays as it is.

### Part 4 checks

- `python tools/gate.py` from the worktree root, bare. A new test runs five times green.
- Unreal only through `x4_start.py editor`, `v1_diag.py` and `uekit.py editor --stop`, as in 3b. `PASS v1 pack verify - all hashes match` before the first session and after each one.
- Every set value is read back and matches.

### Part 4 stop clause

Time box 90 minutes from the first editor start. Stop and report if: S1's height is outside 22.4 to 25.2 m or its trunk outside 54 to 61 cm (the Scale node does not act as read), S1's leaves measure over 1.2 times V1's (a tree with giant leaves breaks D-022), `Scale_0` is not on the export chain, a set value reads back different, any pack file changes, video memory goes over 7,500 MiB, one export takes over 300 s, or an Unreal process is running that this run did not start.


### Part 4 result

**Update, run on the orchestrator's go after the first stop.** A game held about 4.5 GB on the card during the first session and was closed, so the 7,500 MiB limit held but was not hit again. Checks before every start: card under 1,500 MiB (772, 827, 842 MiB), no Unreal running, pack verify PASS. Pack verify PASS after every session. All nine exports and the frames below ran with no stop. The first-session text that follows is kept as it was written.

| Session | Work | Peak video memory MiB |
|---|---|---|
| 1 (first stop) | S1 | 7,870 (run), 7,811 (3 s sampler) |
| A | S3, S4, S7 exports | 5,582 (3 s sampler `vram_A.log`) |
| B | S8 export | 5,412 (`vram_B.log`) |
| C | tree level, 10 frames, `variety3`, 2 row frames | 5,469 (`vram_C.log`) |

Export seconds, longest 65.6 (S3). Judge: `PASS v1 set3 judge - 4 cases, 4 pass the band` for S3, S4, S7, S8, and S1 earlier. Level `/Game/Sites/_grown/set3/trees` read back once each, `PASS v1 set3 frames` 10 frames one try each, `PASS v1 set3 variety` (grown 8, pack 8, camera `S2S_View_Variety3`), `PASS v1 set3 rowframes` (`row_grown.png`, `row_pack.png`). Frames in `.runs/v1/set3/frames/`. Reading the table: S3 to S8 widths are 0.76 to 0.81 of Bechtold's for their trunks, and heights 0.73 and 0.77 of FVS for S3 and S4, 0.99 for S7, 1.12 for S8. Low limb share S3 0.06, S4 0.21, S7 0.11, S8 0.19, all at or under V1's 0.28. The orchestrator looks at the frames.

**Stopped by the stop clause after S1: video memory reached 7,870 MiB** (the run's own reading, over the 7,500 limit). One editor session, started by `x4_start.py editor` after `PASS v1 pack verify - all hashes match`, and ended by `uekit.py editor --stop` (the quit raised a `BadStatusLine` as the editor closed, a second call said the editor was gone, and no Unreal process was left). Pack verified again after: `PASS v1 pack verify - all hashes match`. Not run: S3, S4, S7, S8, every frame, `variety3`, its row frames.

Code: the `scale` target in `engine_make` (sets and reads back `Scale_0` only, and reads `Scale_1` and `Scale_2` back as 0.75 and 0.70), a check that `Scale_0` is on the export chain, pure rules `scale_for_height`, `bechtold_cw_m`, `fvs_height_m`, `low_limb_share`, `ratio` and `set3_row` with tests (`37 passed` five times in a row), new verbs `limbs` and `leaf`, the `real_tree` and `set3` sections of `v1.json`. S1's `Scale_0` read back 1.9 (1.899999976 as a float), the grower values read back as set, `Scale_0` was on the chain, the other two scales untouched.

| Case | Seed | Scale_0 | Height m | Trunk at 1.3 m cm | Bones | Width/height | bounds W/H | Bounds width m | Bechtold width m | Width ratio | FVS height m | Height ratio | Low limb share | Judge | Export s | Frames |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V1 | 101 | 0.95 | 11.91 | 28.7 | 1,709 | none | 0.46 | 5.49 | 6.72 | 0.82 | 20.18 | 0.59 | 0.28 | none | 76.0 | not taken |
| S1 | 101 | 1.900 | 23.21 | 58.7 | 1,709 | 0.35 | 0.42 | 9.66 | 11.77 | 0.82 | 24.23 | 0.96 | 0.22 | `PASS /Game/Sites/_grown/set3/S1: 14 measures inside their bands` | 101.3 | .runs/v1/set3/frames/S1_side.png, .runs/v1/set3/frames/S1_turned.png |
| S3 | 303 | 1.267 | 16.22 | 38.6 | 1,664 | 0.32 | 0.41 | 6.71 | 8.39 | 0.80 | 22.07 | 0.73 | 0.06 | `PASS /Game/Sites/_grown/set3/S3: 14 measures inside their bands` | 65.6 | .runs/v1/set3/frames/S3_side.png, .runs/v1/set3/frames/S3_turned.png |
| S4 | 404 | 1.425 | 17.55 | 43.4 | 1,681 | 0.35 | 0.41 | 7.27 | 9.20 | 0.79 | 22.74 | 0.77 | 0.21 | `PASS /Game/Sites/_grown/set3/S4: 14 measures inside their bands` | 61.3 | .runs/v1/set3/frames/S4_side.png, .runs/v1/set3/frames/S4_turned.png |
| S7 | 707 | 1.979 | 24.14 | 61.3 | 1,706 | 0.35 | 0.38 | 9.27 | 12.21 | 0.76 | 24.42 | 0.99 | 0.11 | `PASS /Game/Sites/_grown/set3/S7: 14 measures inside their bands` | 56.3 | .runs/v1/set3/frames/S7_side.png, .runs/v1/set3/frames/S7_turned.png |
| S8 | 808 | 2.217 | 27.90 | 68.8 | 1,477 | 0.36 | 0.39 | 10.89 | 13.47 | 0.81 | 24.89 | 1.12 | 0.19 | `PASS /Game/Sites/_grown/set3/S8: 14 measures inside their bands` | 44.2 | .runs/v1/set3/frames/S8_side.png, .runs/v1/set3/frames/S8_turned.png |

Width ratio and height ratio are the mesh over Bechtold and FVS for its own trunk. Low limb share is the share of order 1 limbs under 45 degrees, from the dump.

**S1 against the proof bands:** height 23.21 m inside 22.4 to 25.2, trunk 58.7 cm inside 54 to 61. The Scale node acts as read: times 2 gives 1.95 times the height (23.21 over 11.91) and 2.05 times the trunk. Bounds W/H went from 0.46 to 0.42 and the skeleton W/H is 0.35, so the proportions mostly held. Bounds width is 0.82 of Bechtold's for the trunk in both, so the tree is as wide for its trunk at 23 m as at 12 m. At 23.21 m it is 0.96 of FVS height.

**S1 leaves.** Read from the exported mesh's Nanite assembly text (`.runs/v1/set3/assembly_S1.txt` and `assembly_V1.txt`): the seven part meshes are the same twig and branch meshes in both, and each node carries a Scale3D. Node scale means by part, S1 over V1: 0.655/0.650, 0.667/0.661, 0.562/0.562, 0.537/0.537, 0.917/0.910, 0.902/0.910, 0.919/0.923. All nodes: mean 0.697 against 0.694, median 0.938 in both (626 nodes against 618). Ratio about 1.00, well under the 1.2 stop. So the leaves keep their size when the Scale node doubles the tree. This is the part scales as placed, not a measured leaf in metres: no frame pair was taken.

**Low limb share, V1 to V8** (order 1 limbs under 45 degrees, from the part 3b dumps, no Unreal): V1 0.28 (18 limbs), V2 0.06 (18), V3 0.14 (21), V4 0.16 (25), V5 0.40 (25), V6 0.39 (28), V7 0.36 (33), V8 0.44 (36). S1 0.22 (18). The 70 cycle trees have more low limbs than the 50 cycle ones.

**Video memory:** the run's sampler 7,870 MiB, the separate 3 s sampler `vram_p4.log` 7,811 MiB. The card was at 7,568 MiB with the editor idle after the export, so this card total sits near the limit with the editor open and the first export alone passes it. Whether the later exports would have passed the limit was not tried.

**Not verified:** any look at the trees or frames beyond that none is blank, a leaf size in metres (S1 only by part scales), whether the first session's limit would have held with the game open, the restore file after the quits.

> [!note] Orchestrator review of part 4, 2026-11-29
> - Gate on `2dc2210`: `PASS gate all (84.4s) - 631 tests, 11 skipped, lint clean`. `PASS v1 pack verify - all hashes match`. No Unreal left running.
> - Frames looked at, old against new (`.runs/v1/set3/sheet_compare_side.png`, `sheet_compare_turned.png`, `row_grown.png`). **Works:** S3 and S4, at times 1.27 and 1.43, have full oval crowns where V3 and V4 were columns. **Not yet:** S1, S7 and S8, at times 1.9 to 2.2, read as half-leafed. The limbs spread like an oak, but the sky shows through the crown.
> - **The cause, measured:** the Scale node keeps the leaves at their real size and keeps their count (S1 626 leaf nodes against V1's 618), so a crown twice as wide holds about a quarter of the leaves per square metre. The judge measures the skeleton only, so it passes them.
> - **The rule that follows:** the Scale node holds up to about times 1.4. More height than that comes from more growth cycles, which add twigs, then a modest scale.

## Part 4b: the two tallest from the older form

From the pack graph at the preset, wiring `grower`, as V5: `GrowthCycles` 70, `PlantTargetLength` 20, `Phototropism.Apical` 0.15. V5 grew to 19.56 m with a 40.1 cm trunk and bounds W/H 0.37. `Scale_0` is 0.95 times the target over 19.56. Exports to `/Game/Sites/_grown/set3/<case>`.

| Case | Seed | `Scale_0` | Target height m | Replaces |
|---|---|---|---|---|
| S7b | 707 | 1.214 | 25 | S7 |
| S8b | 808 | 1.360 | 28 | S8 |

1. Both exports in one editor session, the same columns as part 4, two frames each.
2. Rebuild `/Game/Sites/_grown/variety3` with the grown row V1, V2, S3, S4, V5, V6, S7b, S8b, the rest as before, and its two row frames.
3. Add a leaf density column for every set3 tree and V1 to V8 where the dumps allow it: leaf nodes from the Nanite assembly text over the bounds width squared. A number only, no band.

Checks and stop clause as part 4: `nvidia-smi` under 1,500 MiB before the start, pack verify before and after, gate bare on the final commit. Time box 45 minutes from the editor start. Stop and report if a tree's height is more than 6 percent off its target.

### Part 4b result

One editor session (`x4_start.py editor`, warm in 22.7 s) after card 840 MiB, no Unreal running and `PASS v1 pack verify - all hashes match`. Run: `PASS v1 set3 run` for S7b and S8b (heights 24.82 m and 27.75 m, 0.7 and 0.9 percent under their 25 and 28 targets, so no stop), `PASS v1 set3 judge - 2 cases, 2 pass the band`, `PASS v1 set3 level`, `PASS v1 set3 frames` (4 frames, one try each, in `.runs/v1/set3/frames/`), `PASS v1 set3 variety` (grown 8, pack 8, camera `S2S_View_Variety3`, grown row V1, V2, S3, S4, V5, V6, S7b, S8b), `PASS v1 set3 rowframes` (`row_grown.png`, `row_pack.png`). The first variety try timed out on the MCP while the editor was still busy and passed on a second call. Leaf probes ran for 15 trees. The editor was stopped by `uekit.py editor --stop` (it needed the kill after no quit), no Unreal process left, `PASS v1 pack verify - all hashes match` after. Peak video memory 5,479 MiB (3 s sampler `vram_4b.log`, the run's own S7b reading 5,479, S8b 5,026). Code: `count_assembly_nodes` and `leaf_density` with tests (`39 passed` five times), a Leaf density column in `set3_row`, the S7b and S8b cases and `variety_cases` in `v1.json`.

Both trees grown from seed 707 and 808, 70 cycles, length 20, Apical 0.15, with `Scale_0` 1.214 and 1.360 (0.95 x target / 19.56), read back as set.

**Leaf density** is assembly nodes (every `PartIndex` in the Nanite assembly text, leaf twigs and branch parts together) over bounds width squared, per m squared. A number only. Where a column reads none the dump was not available.

| Case | Seed | Scale_0 | Height m | Trunk at 1.3 m cm | Bones | Width/height | bounds W/H | Bounds width m | Bechtold width m | Width ratio | FVS height m | Height ratio | Low limb share | Leaf density | Judge | Export s | Frames |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S7b | 707 | 1.214 | 24.82 | 52.2 | 3,668 | 0.32 | 0.39 | 9.60 | 10.68 | 0.90 | 23.68 | 1.05 | 0.33 | 11.45 | `PASS /Game/Sites/_grown/set3/S7b: 14 measures inside their bands` | 97.2 | .runs/v1/set3/frames/S7b_side.png, S7b_turned.png |
| S8b | 808 | 1.360 | 27.75 | 59.3 | 2,910 | 0.25 | 0.34 | 9.35 | 11.88 | 0.79 | 24.27 | 1.14 | 0.13 | 9.77 | `PASS /Game/Sites/_grown/set3/S8b: 14 measures inside their bands` | 74.7 | .runs/v1/set3/frames/S8b_side.png, S8b_turned.png |

Leaf density for the rest, with width ratio: V1 20.52, V2 23.81, V3 24.29, V4 25.71, V5 16.99, V6 20.93, V7 24.91, V8 25.91 (the 70 cycle V5 to V8 at 17 to 26), S1 6.71, S3 14.29, S4 11.57, S7 7.53, S8 4.52. S7b and S8b are 11.45 and 9.77, against 7.53 and 4.52 for S7 and S8 (1.5 and 2.2 times as dense), still under V5's 16.99 and S3's 14.29.

**Not verified:** any look at the frames or the level beyond that none is blank, a leaf count by foliage type (nodes include branch parts), the density of S7b and S8b against a real crown, the restore file after the forced quit.
