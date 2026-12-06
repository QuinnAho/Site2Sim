---
updated: 2026-12-05
type: lane
---
# Lane gg: the geometry ground

The ground as real geometry, region by region, from the cover maps. Go: D-065.

## The ask

The owner picked every recommended route in [[Ground Cover Technique - Approaches]] on 2026-12-05 (D-065), and added four steers:

1. Use the engine's own features first, experimental ones included. Try them before anything custom.
2. Everything on Nanite.
3. Good parallax is still needed.
4. Use what 5.8 and 5.9 added.

## Branch

`geometry-ground`, worktree `.wt/gg`, cut from `ground-plants` at `0a7727f`. That branch holds `ground-cover` and most of `ground-surface`. None of the three is on main yet: they wait for the owner's look.

## What exists (checked 2026-12-05 on `0a7727f`)

- The grass step: `ue/Plugins/Site2SimBuild/Content/Python/site2sim_build/step_grass.py`. `run` at line 86, one grass type per group at line 37. Switches in `tuning.py`: `SCATTER_GRASS` (240), `GRASS_GROUPS` (246), `GRASS_LEAF_LITTER` (249), `GRASS_DYNAMIC_SHADOW` (251). All off.
- A fixture that proved a map drives the grass, 6 of 6: `tools/site2sim-ue/probes/cover_fixture_make.py` and `cover_fixture_mcp.py`, judged by `tools/site2sim-ue/cover_judge.py` (`bright_mask` 165, `blob_centres` 186, `pixels_to_world` 209).
- Mesh facts for the grass scans: `tools/site2sim-ue/probes/grass_mesh_facts.py`. The grass clump scans are not Nanite: masked two-sided cards on LOD 0 and 1, a billboard on LOD 2.
- The working recipe for grass in an editor: [[gp ground plants]], "Run 2". In short: the kit's windowed editor, `grass.FlushCache` after a changed map, frames through the `view_state` route.
- A worktree builds in the main checkout's project: `UEKIT_UPROJECT` (`tools/ue-kit/uekit.py:52`) and `s2sue.py --project` (`tools/site2sim-ue/s2sue.py:377`).
- The memory script: `tools/site2sim-ue/x4/x4_8_memory.py` (on main since `76d10c2`).
- The recipe and the budget, read and not run: [[Geometry Ground in UE 5.9]].

## Scope

### Block 1: the patch fixture

Proves the recommended route and the check that tells geometry from a flat material. No site level.

1. **Mesh facts.** For every installed leaf, litter, twig, stone and grass scan in the catalogue: triangles, bounds, height of relief, blend mode, Nanite on or off. A table here. Pick the patch with the most real relief.
2. **A Nanite copy.** Duplicate the picked mesh into `/Game/Sites/_probe/gg_patch/` and turn Nanite on for the copy. A Fab asset is never saved.
3. **The fixture.** One 126 m landscape (127 x 127 vertices, 1 m quads), not Nanite, one grass type, one variety, 2 per m2 (the engine's 200 per 100 m2), end cull 60 m. Under `/Game/Sites/_probe/gg_fixture/`.
4. **The geometry judge**, pure Python with tests in the gate:
   - Check A, Nanite cover: the green share of ground pixels in the Nanite mask view at 20 degrees pitch.
   - Check B, depth fit: fit a plane to each 64 x 64 tile of a float depth frame, RMS in cm, and the share of tiles over 1 cm.
   - Each with one true pass (grass on) and one true fail (`grass.Enable 0`).
5. **The half map.** West half 0, east half 1. Both checks follow the map, half by half.
6. **The frame cost** at end cull 30, 60 and 100 m: GPU Scene MiB, visible Nanite clusters, frame and GPU time, the card's peak. Against 48 bytes per instance.
7. **Frames:** eye height (1.7 m), 10 m back at 20 degrees, 60 m up. Before and after, as sheets.

### Block 2: experimental routes on the same fixture

After the research is in ([[Engine Features for the Ground, 5.8 and 5.9]]). Each route is one probe file behind its own switch, judged by block 1's checks and cost table. Candidates so far: a Nanite assembly litter tile, the PCG GPU spawner on the same map, a displaced tile. The list is set by the research, not by this note.

### Block 3: the site

The forest floor and the lawn on the site level through the winning route, then colour from a runtime virtual texture tuned to the aerial ratios, then the far field in parallax ([[Parallax for the Far Field]]).

### Block 4: displacement

On a fixture with an even scale. The real landscape's scale is not touched.

## Checks

- `python tools/gate.py`, bare, in this worktree.
- The judge's test file runs five times before it counts.
- Every Unreal proof names its frames and its numbers here.

## Not in this lane

- The real landscape's scale and the height encoding.
- Ferns, branches and rocks as accents (later, D-065).
- Trees, light, the pipeline's cover maps.
- Any change to the owner's project files or config. A plugin or a read-only setting a trial needs is passed on the editor's command line.

## Reuse

The landscape grass system, Nanite, the scene capture toolset and the kit's frames are all the engine's or already ours. The only new code is the judge and the probes.

## What the owner flies

Block 1: `/Game/Sites/_probe/gg_fixture/gg_fixture`, and the sheets under `.wt/gg/.runs/gg/sheets/`. Block 3: a site level in its own folder.

## Seams

- A route is one probe file, later one step file. Its switch is one name in `tuning.py`.
- The judge is pure and knows nothing of the route.
- A patch is a row in the rule file: mesh, density, cull.

## Stop

- The same proof fails three times.
- The card passes 7,800 MiB.
- An Unreal process the lane did not start is still there after 15 minutes of waiting.
- No installed scan has real relief. That is a finding: report it.
