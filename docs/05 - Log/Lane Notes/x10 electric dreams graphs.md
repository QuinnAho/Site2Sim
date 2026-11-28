---
updated: 2026-11-27
lane: x10
branch: x10, merged
worktree: none
status: merged on 2026-11-27 at 35a0eab. 18 graphs read in 5.9, none failed, and the note is traced through the dump
---
# Experiment x10: read the Electric Dreams PCG graphs

**The ask:** build the scatter on what Electric Dreams already does, fed from the site package, with a few named parameters (D-032). Go given by the owner (D-033).

**The question:** how do the sample's graphs place a dense forest floor, what feeds them, and which parameters do they expose?

## What exists

Checked on 2026-11-27 by listing files. Nothing was opened in an engine.

- **The sample** is whole in the folder `UnrealSamples` at the top of the data drive: `ElectricDreamsSample_5.5/data/ElectricDreamsSample.uproject`, 54.2 GB, 23,517 files. Its project file names engine 5.5, one C++ module (audio only) and three C++ plugins (a camera, a hover drone, interpolators), with binaries built for 5.5.
- **Its PCG content** is under `Content/PCG/`: `Graphs/` with the folders `Ditch`, `Forest`, `FX` and `Ground` (17 assets with PCG in the name, among them `PCGDemo_Forest`, `PCGDemo_ForestSettings`, `PCGDemo_Ground`, `PCGDemo_Background` and three sub graphs), `Assets/PCGAssemblies/` with 47 assemblies in eight folders, `Assets/PCGCustomNodes/` and `Script/`.
- **Its PCG levels** are under `Content/Levels/PCG/`: the full level, a close range cut, and four breakdown levels. `Breakdown_Levels/ElectricDreams_PCGForest` is the forest on a small landscape patch ([[PCG in Dense Sample Projects]]).
- **Engines on the dev PC,** by the launcher's record: 5.5.4, 5.6.1, 5.8.4 and 5.9.0. So the sample's own engine is installed.
- **The kit knows one project.** `tools/ue-kit/uekit.py:50` reads `uproject` from `tools/ue-kit.json`, and `:58` finds the engine from that project's engine association.
- **Epic's own PCG tools in 5.9:** agent skills under `Engine/Plugins/PCG/Skills/` (one is `debug-inspection`) and a PCG toolset for MCP ([[MCP Toolset Catalogue]]). Neither has been tried on a graph here.
- **Room on the data drive** was proven on 2026-11-27 before this lane: a real 1 GB write, read back equal, then deleted.

## The route

Read the graphs in engine 5.9, through a scratch project that holds no content of its own.

- A scratch project `.runs/x10/proj/` with a 5.9 project file, no C++ module, the PCG plugin on, and a `Content` folder that is a directory junction to the sample's `Content`. The sample's `/Game/...` paths stay the same, so its graphs find their sub graphs.
- Why 5.9: the scatter is built in 5.9, so what 5.9 loads is what can be reused. The kit's pass rule needs 5.9's result file. Every file the engine writes lands in the scratch project, not in the sample.
- The other ways: open the sample in place with 5.5 (it writes its own folders into the sample, and the kit's pass rule cannot hold there), or convert a copy (another 54 GB). The 5.5 route is the fallback, and it is the orchestrator's call, not the builder's.
- **The junction trap.** Deleting the scratch project with a recursive delete can follow the junction and delete the sample's content. The junction is removed first, with `cmd /c rmdir <junction>`, which removes only the link. Nothing else may delete under `.runs/x10/proj/` while the junction exists.
- Nothing is saved from the scratch project. The scripts load and read only.

## Steps

1. **The kit takes a second project.** `uekit.py run` and `info` accept `--project <path to a .uproject>`, which replaces the configured project for that call. Offline tests in the kit's own tests: the flag wins, a missing file is refused with a plain reason, and with no flag nothing changes.
2. **Prove the walker on a fixture first.** A script makes a small graph in the worktree's own project: 3 nodes, 2 edges and one graph parameter with a known default. The walker dumps it and the dump must match exactly. One true FAIL: an asset path that does not exist fails the run.
3. **Make the scratch project,** by a script outside the engine that takes the sample's path as an argument. Count the sample's files and bytes before anything opens it.
4. **Dump every PCG asset under `/Game/PCG/`** to JSON in `.runs/x10/dump/`, one file per asset:
   - a graph: its nodes (class, title, and each setting that differs from the class default), its pins and edges, the sub graphs it calls, its graph parameters with type and default, and its generation settings (hierarchical generation, grid sizes, anything about runtime generation).
   - a spawner node: its mesh entries with their weights, and its collision and cull settings.
   - a settings or data asset, a custom node or an assembly: its class, its properties, and for an assembly its point count and its attribute names.
   - every asset that failed to load, with the engine's reason.
5. **Where the graphs are used.** For the forest breakdown level first, then the full PCG level: which actors hold a PCG component, which graph each runs, the parameter values each overrides, and what each is fed (landscape, splines, volumes, tags). Read the actors' own packages if that avoids loading a 4 km level. Time box 30 minutes, then skip it and say so.
6. **Write the research note** `docs/03 - Research/Electric Dreams PCG Graphs.md`, at most 200 lines, saying what was run:
   - how the forest floor and the ground are built, stage by stage, from inputs to spawners.
   - one table of the exposed parameters: name, type, default, what it changes.
   - the numbers found: densities, spacings, scale ranges, cull distances, grid sizes, instance counts where the data gives them.
   - what feeds each graph, and for each input what the site package could give in its place (the seven paint layers, the tree table, the terrain).
   - how assemblies are used, and whether the output is baked or made at runtime.
   - what 5.9 changed on load: nodes it upgraded, deprecated or could not load.
7. **Take the scratch project down:** remove the junction the safe way, then count the sample's files and bytes again.

## Decided by

Fixed before the run.

- The fixture's dump matches the graph that was made, node for node.
- Every graph under `/Game/PCG/Graphs/` is dumped with no load failure, or the note names each failure and its reason.
- The sample has the same number of files and bytes after as before.

## Not in this lane

Building any graph in the project. Copying any sample asset into the repo or the project. Running a generation in the sample. Frames. The scatter's design: that is an approaches note for the owner, written from this lane's result.

## Reuse check

Read Epic's `debug-inspection` skill and the PCG toolset's tool list before writing a walker. If one of them already dumps a graph's nodes and edges, use it and write only the glue.

## What it changes in the owner's project

Nothing. It runs in its worktree and in a scratch project. Nothing is written into the sample.

## Stop clause

Stop and report after 120 minutes, or if more than 3 graphs fail to load in 5.9, if the sample's file count changes, if a write to the data drive fails, or if an Unreal process appears that the builder did not start.

## Result

The sample's graphs read clean in 5.9. Full findings are in [[Electric Dreams PCG Graphs]].

- **Route held.** A scratch project with a 5.9 project file and a `Content` junction to the sample's `Content`. Run through the kit with the new `--project` flag (step 1, 4 offline tests, kit gate 34 passed, five runs of the new file all green). Headless, no renderer.
- **Fixture (step 2).** PASS: `PASS uekit run (13.6s) - fixture dump matches: 3 nodes, 2 edges, param Density=0.25 (engine 5.9.0)`. FAIL: `FAIL uekit run (13.1s) - exit -1 (failed), result reason exit_request: LogPython: RuntimeError: asset does not exist: /Game/PCG/Nope.Nope`.
- **Dump (step 4).** 163 assets under `/Game/PCG/`, 18 graphs, 0 failed. Last run: `PASS uekit run (47.9s) - dumped 163 of 163 assets, 18 graphs, 0 failed (0 graphs)`. The first cold start took about 90 seconds, not the 30 minutes feared. Dump in `.runs/x10/dump/` (ignored by git).
- **Usage (step 5).** Both levels opened and read, 3 to 13 seconds each after load. Forest breakdown level: 1 PCG actor, 572,150 instances. Full level: 39 PCG components on 32 actors, 2,132,053 instances. Files in `.runs/x10/usage/`.
- **Sample untouched (step 7).** Before: 23516 files, 58203560524 bytes. After the last teardown: 23516 files, 58203560524 bytes. Equal. The earlier note said 23,517 files, the kit's own count (links not followed) is 23,516. The junction was removed with `rmdir`, checked gone, then the scratch folder was deleted. The scratch project was made and torn down three times, and the teardown refused to delete while the link existed (tested on a fake sample first).
- **Folders the editor made (found after the run).** The 5.9 editor made three empty folders in the sample's `Content` through the junction: `Collections`, and `Developers/<user>/Collections`. The orchestrator found them after the run and removed them with a non-recursive rmdir. Files and bytes were equal before and after, so the lane's own count did not catch it. `x10_scratch.py count` now counts and prints folders too.
- **The file count.** The builder's 23,516 is of the project folder. The sample folder holds one more file beside it, a manifest, which gives 23,517.
- **Reuse check.** Epic's `GetGraphStructure` and `GetGraphSchema` do the node and edge list. They have no Python wrapper, so the walker calls them with `call_method`. The skill `debug-inspection` is for runtime data of a generation, not for reading a graph, so it was not used.
- **Surprises.** The graphs have no parameters of their own: all of them sit on actor blueprints and are read by name. A walker that recurses into struct constants (`Vector.UP`) spins forever, so structs list only their own fields. A mesh entry's descriptor is not visible to Python, only through the struct's text form.
- **Not verified.** A generation, grid sizes, assembly point data, default values of the large assembly graph, the sample's content license.
- **Needed from outside the brief's list.** None.

## After the merge

By the orchestrator on 2026-11-27.

- **Checked before the merge:** the gate on the branch's committed head, `PASS gate all (77.1s) - 380 tests, 8 skipped, lint clean` (the worktree has no downloaded data, so 8 skip). No Unreal process and no scratch project left. The sample folder counted again: 23,517 files and the same bytes.
- **The note was sent back once.** Its first sampler table carried labels that were not traced. A second pass traced the dump and corrected it.
- **Merged** with no conflict. On main, with the data present: `PASS gate all (81.7s) - 388 tests, lint clean`.
- **The dump was kept:** copied to `.runs/x10/` in the main checkout before the worktree was removed.
- **Two empty files** the builder left at the top of the main checkout were removed.
- **What it leads to:** [[Scatter Step - Approaches]], four picks for the owner.
