---
updated: 2026-11-27
lane: x3
branch: probe
worktree: .wt/probe
status: done, merged on 2026-11-27
---
# Experiment x3: the landscape probe

**The ask:** part of lane 0b's go (D-010) and the night loop (D-011): which headless form keeps a landscape edit, decided by reading the saved level's heights back.

**Why it matters most:** the whole Unreal plan rests on one recipe that has only been read in source, never run: create a landscape from a script, import a heightmap and weight masks, save, and have the terrain still be there. This proves it or breaks it on a tiny fixture before anything is built on it.

## What exists

- The kit: `python tools/ue-kit/uekit.py run <script.py>` gives PASS or FAIL from the exit code, the engine's result file and the script's sentinel. A warm run takes about 13 s.
- The recipe as read from source: [[UE 5.9 Landscape Import]]. The calls are on `LandscapeEditorSubsystem`: create a landscape, add target layers and layer infos, import a heightmap and weightmaps from PNG files, and read height and weight data back.
- The research says edit layers only merge with a real renderer, that a commandlet may not get one, and that Epic recommends the commandlet form. The two claims pull in different directions, which is why this is an experiment.
- The frame maths: `pipeline/src/site2sim/frames/` encodes heights to 16-bit and gives the grid.

## Steps

1. A fixture made outside Unreal with the pipeline: a 127 x 127 height PNG (16-bit) that slopes up to the north with a bump in the east half, so orientation can be read off it, and two weight masks that split the square west and east.
2. A probe script that makes a new World Partition level, creates a 127-vertex landscape, adds two target layers with layer infos, imports the height and the two masks, saves, and writes what it read back to the sentinel.
3. A second script, run in a fresh process, that loads the saved level and reads it again: the stored heights, the merged heights if they can be read, and the collision height at 5 points by a trace.
4. Run both under three forms: the commandlet as the kit does it now, the commandlet with rendering allowed, and the editor form.
5. Two small kit flags to make that possible: extra engine switches, and values passed to the script.

## Decided by

For each form: does the reloaded level hold the fixture's heights within half an encoding step, are the masks there, and does a trace hit the ground at the right height. Plus which way is north: whether the image needs flipping.

## Files the builder may touch

`tools/ue-kit/uekit.py` (the two flags only), `tools/ue-kit/probes/`, and nothing else. Levels and assets the probe makes stay under `ue/Content/Sites/`, which git ignores.

## Not in this experiment

A real site, materials, PCG, anything C++.

## Stop clause

Stop and report if the landscape calls are not reachable from Python at all, if no form keeps the terrain after a reload, or if an Unreal process is left running.

## Result

Run 2026-11-27 on UE 5.9.0, real GPU, never `-nullrhi`. Fixture: 127 x 127 vertices (2 components of 1 x 63 quads), 1 m per quad, Z scale 5 (step 0.039 cm), centre height 110.06 m, made by `tools/ue-kit/probes/make_landscape_fixture.py`. Build then verify in a fresh process, one level per form under `/Game/Sites/_probe/`.

| Form | Stored heights after reload | Both masks after reload | Merged read | Collision within 0.5 m | Seconds (build / verify) |
|---|---|---|---|---|---|
| (a) commandlet | PASS (error 0.000 cm) | PASS | FAIL | FAIL (flat at 110.06 m, error 10.06 m) | 13.0 / 13.2 |
| (b) commandlet + `-AllowCommandletRendering` | PASS (0.000 cm) | PASS | PASS (0.000 cm) | PASS (1.6 cm) | 18.2 / 19.3 warm; first build 307.6 |
| (c) `--form editor` | PASS (0.000 cm) | PASS | PASS (0.000 cm) | PASS (1.6 cm) | 49.3 / 28.2 |

The 1.6 cm collision error is the probe's own 10 cm step in from the edge on a 16 % slope, not an engine error.

**North:** no flip. Image row 0 lands on the landscape's min Y row, which is north since engine Y points south. The stored data matched as-is with 0.000 cm error and the flipped order was off by 20 m. Traces at engine Y = -north hit 120 m on the north corners and 100 m on the south corners. Import with `bFlipY = False`.

**What failed:**
- (a) merged read: `LandscapeEditorSubsystem: landscape 'Landscape' has no merged result without rendering (commandlet or -NullRHI). Read an edit layer by name.` Collision was never rebuilt, so every trace hit the flat landscape at the actor's Z. The edit layer and masks do save and reload exactly, so this form keeps the data but not usable terrain.
- (b) first builds: two runs were killed by the kit's no-progress watchdog (`exit 125 (no progress) ... watchdog: no_progress after 352.8 s`). The game thread sat inside `create_landscape` waiting on landscape material shaders, which compile in one blocking go here, with no log lines for over 300 s. The third run got through in 286 s for that one call. After that the shader cache was warm and a new build took 18.2 s. A verify that hit a cold cache spent 161 s in `load_actors` for the same reason.
- (c) nothing failed. It is slower per run because the full editor starts.

**Use form (b), the commandlet with `-AllowCommandletRendering`.** It keeps everything, it is the fastest form that does, and it is the commandlet form the research says Epic recommends. One catch: the first build on a cold shader cache can run past the 300 s no-progress limit, so warm the cache once (one build or one editor start) or give that first run a longer limit. Form (c) is the fallback. Never use form (a) for terrain.

**Other findings:**
- The landscape calls are all reachable from Python under the plain commandlet. The research note was wrong to say `-run=pythonscript` does not get the subsystem reliably.
- After `load_level` on a World Partition level the streaming proxy is not loaded, and every data read raises `has unloaded streaming proxies`. Load all actors first: `WorldPartitionBlueprintLibrary.load_actors` with the guids from `get_actor_descs`.
- With no material, `create_landscape` makes no target layers, so `add_target_layer` is needed before `set_target_layer_info`.
- `HitResult` fields cannot be read with `get_editor_property`, and `GameplayStatics.break_hit_result` is not exposed. Use `hit.to_tuple()`, which follows `BreakHitResult`'s order.
- World Partition puts the level's actors under `ue/Content/__ExternalActors__/Sites/...`, not under `ue/Content/Sites/`. Git ignores them only because the `sites/` rule matches without regard to case. They would be safer with an explicit ignore line.
- In Git Bash, pass `MSYS_NO_PATHCONV=1` or `/Game/...` values are rewritten into a Windows path before the kit sees them.

Python names on `LandscapeEditorSubsystem`, as found: `add_target_layer, create_edit_layer, create_landscape, create_target_layer_info, delete_edit_layer, delete_landscape, export_heightmap_to_file, export_weightmap_to_file, get_active_edit_layer, get_edit_layer_heightmap_alpha, get_edit_layer_index, get_edit_layer_names, get_edit_layer_type, get_edit_layer_weightmap_alpha, get_heightmap_data, get_landscape_component_count, get_landscape_resolution, get_landscapes, get_target_layer_info, get_target_layer_info_default_folder, get_target_layer_names, get_weightmap_data, import_heightmap_from_file, import_weightmap_from_file, is_edit_layer_locked, is_edit_layer_visible, move_edit_layer, remove_target_layer, rename_edit_layer, retrieve_target_layer_names_from_material, set_active_edit_layer, set_edit_layer_heightmap_alpha, set_edit_layer_locked, set_edit_layer_visible, set_edit_layer_weightmap_alpha, set_heightmap_data, set_target_layer_info, set_weightmap_data, supports_edit_layer_heightmap_alpha, supports_edit_layer_weightmap_alpha`.

Not verified: Nanite, a real-size landscape, and how long a cold shader cache takes on another machine. Whether a level built under (a) repairs itself when opened later is answered under "Frames" below: it does not.

## Checked by the orchestrator

Rerun on main after the merge, 2026-11-27, with a fresh fixture and two new levels:

| Run | Verdict line |
|---|---|
| build, plain commandlet | `PASS uekit run (12.6s) - built /Game/Sites/_probe/x3_a, stored heights as_is` |
| verify, plain commandlet | `FAIL uekit run (13.5s) - ... heights ok, masks ok, merged FAIL, collision FAIL (checks failed: merged, collision)` |
| build, with rendering | `PASS uekit run (16.9s) - built /Game/Sites/_probe/x3_b, stored heights as_is` |
| verify, with rendering | `PASS uekit run (22.7s) - heights ok, masks ok, merged ok, collision ok` |

The numbers match the builder's: stored and merged heights exact at the 9 named vertices, the flipped order off by 20 m, traces within 1.6 cm with rendering, and every trace at 110.06 m without it. The editor form was not rerun. The shader cache was already warm on the main checkout, so the slow first build was not seen again.

Three changes made in review:

- The verify probe now fails its run when a check fails. Before, the run passed and only the note said FAIL. The plain commandlet is its true FAIL and the rendering form is its true PASS.
- `run` takes `--no-progress-sec`, so a first build on a cold shader cache can be given a longer limit than the config's 300 s.
- The ignore rules name `ue/Content/__ExternalActors__/Sites/` and `ue/Content/__ExternalObjects__/Sites/`, so generated levels stay out of git on a case-sensitive file system too.

To see it: `python tools/ue-kit/uekit.py editor`, then open `/Game/Sites/_probe/x3_b`. It is a 127 m square that rises 20 m to the north, with a 10 m bump in its east half.

## Frames

Taken by the orchestrator through the editor's MCP capture tool, from the south-west, in the collision view. Both levels came from the same fixture.

Built by the commandlet with rendering allowed:

![[x3 collision with rendering.png]]

Built by the plain commandlet:

![[x3 collision plain commandlet.png]]

This closes one open point. A level built under the plain commandlet is not repaired by opening it in the editor: a minute after loading it was still flat, drawn and for collision. Its edit layer holds the right heights, but nothing ever merged them into the terrain that is drawn.
