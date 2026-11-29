---
updated: 2026-11-29
lane: v1
branch: pve-variety
worktree: .wt/v1
status: dispatched 2026-11-29. the only Unreal lane running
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
