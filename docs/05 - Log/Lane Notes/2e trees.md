---
updated: 2026-11-28
lane: 2e
branch: trees
worktree: .wt/2e
status: both halves built on branch trees 2026-11-29. waits on the owner flying the level
---
# Lane 2e: the trees on the real terrain

**The ask:** a tree build step on the real terrain, before the scatter goes site-wide. The owner said yes (D-038). Trees come from PVE (D-016), and the pack's oaks look good and too alike (D-029).

**What it is:** the fifth step of stage 2. Every row of the package's tree table becomes a tree standing on the landscape at its real place and its real height. First on the 256 m scatter patch, then the whole site. The step also proves the editor setting from D-038 and reports peak video memory with it on.

## What exists

Checked on 2026-11-28 by reading files and the package. Nothing new was run in Unreal.

- **The tree table:** `sites/hocking_hills/unreal/trees.csv`, 47,870 rows, columns `id, origin, x_cm, y_cm, z_cm, height_cm, crown_radius_cm, species` (`pipeline/src/site2sim/process/trees.py:30`). `z_cm` is the ground under the tree. `build.json` 0.5.0 names it in a `trees` block (`package/unreal.py:107-109`). 15,963 detected, 31,907 filled.
- **Species in the table:** oak 19,442, hickory 8,341, maple 7,166, beech 4,707, tulip poplar 4,315, pine 3,285, hemlock 571, ash and elm 28, sycamore 15. Pine and hemlock are conifers, 8% of the trees.
- **Heights:** 2.6 to 32.9 m, median 20.1 m, 90th percentile 24.6 m, 99th 28.0 m.
- **One tree pack is installed:** Megaplants: English Oak, listing `83642c38-7661-4df1-8629-0422e1898d26`, at `/Game/Megaplant_Library/Tree_English_Oak/` in the owner's project, ignored by git ([[x2 fab assets]]). Four whole trees as skeletal meshes with Nanite foliage, A to D, bounds heights with foliage 17.79, 15.01, 13.09 and 8.45 m ([[x4 pve trees and wind]], step 2).
- **What the four cover:** a tree scaled by no more than a quarter either way covers 6.3 to 22.2 m. 730 rows (1.5%) are shorter and 12,188 rows (25.5%) are taller. The tallest row needs tree A at 1.85.
- **A placement route proven in x4:** one `InstancedSkinnedMeshComponent` per variant on an actor, its transform provider a `DynamicWindData` asset, filled by `add_instances` (`tools/site2sim-ue/x4/x4_3_place.py:103-128`). 47,870 placed, saved, reloaded and counted back in about 10 s, on a flat plane, in a running editor over MCP. Never in a build commandlet, never on a landscape, never in a World Partition level.
- **What x4 did not prove:** that the wind call drives the sway, and the frame cost. The kit's detached editor does not draw its viewport, so frame time cannot be read there ([[Known]]).
- **The build steps:** one file per step in `ue/Plugins/Site2SimBuild/Content/Python/site2sim_build/`, listed in `__init__.py` (`STEPS`, `DEFAULT_STEPS`). A step reads only `build.json` and tags what it makes, so a rerun clears and redoes it alone. Engine-only numbers live in `tuning.py`.
- **The patch:** `scatter_tuning.PATCHES` (`process/scatter_tuning.py:128`), x -15200 to 10400 cm, y -79200 to -53600 cm, 381 trees. `S2S_Scatter_Area` and the camera `S2S_View_Scatter` are the owner's way in ([[2d scatter]]).
- **The scatter reads tree points from the table** (`scatter_input_trees_table.py`). Its docstring names the swap: once a tree step places trees, a file that reads them takes its place.
- **The level is World Partition:** the landscape is split into 64 proxies (`tuning.WORLD_PARTITION_GRID_SIZE = 2`). Opened fresh, nothing but one landscape actor loads.
- **Video memory is sampled** with `nvidia-smi` once a second, the way lanes 2c and 2d did. 2d's peaks: build 4,524 MiB, check 1,515, scatter frames 5,171.
- **The editor setting:** `r.RDG.TransientAllocator=0` under `[SystemSettingsEditor]` in `ue/Config/DefaultEngine.ini`, held equal to the build's value by `tools/site2sim-ue/tests/test_merge_config.py` (D-038). That a fresh editor reads it is not proven.

## The picks, taken as recommended

The owner can change any of them with a word. Each is data, so a change is a row, not a rewrite.

1. **Species: every tree is drawn as the oak for now.** The species stays on each tree, and a table maps species to a tree asset. A pine pack later is one row. Other species from Fab fit lane 2f, more assets.
2. **Tall trees: the oak is scaled up to the row's height.** A tree keeps its real height (D-022), so the 25.5% over 22.2 m become tree A at up to 1.85, with a thicker trunk. Taller grown oaks through PVE's Scale nodes (proven to 26.3 m in x4) belong to the tree variety experiment.
3. **Scope: the patch first, then the whole site** in the same lane, if video memory stays under the stop line.
4. **No collision on the trees.** It matters for flight, and the flight side is parked (D-016).
5. **Wind stays at the engine's default.** Proving it is x4's second pass.

## The design

**Python decides, the engine places.** The pipeline picks each tree's variant, yaw, scale and base height, and writes them into the package. The step reads them and places, and works nothing out.

- **The asset table** in the pipeline, `process/tree_assets.py`: one row per tree asset (pack title, listing id, seller, license, date, the engine path), and per asset its variants with their bounds heights. A second table maps each species to an asset. All nine species map to `english_oak` for now.
- **The rules,** pure, in `process/tree_place.py`, seeded from the request's seed and the tree's id:
  - **Variant:** the variants whose scale would be 0.75 to 1.25 are the candidates, and one is drawn. With none, the variant whose scale is nearest 1, measured as a ratio.
  - **Scale:** uniform, the row's height over the variant's bounds height. Exact, never clamped.
  - **Yaw:** uniform, 0 to 360 degrees.
  - **Base height:** the lowest ground over the trunk's footprint, a circle of `TRUNK_RADIUS_M` (0.4 m) times the scale, read bilinearly from the height map, minus `SINK_CM` (10 cm). So no tree floats on its downhill side.
- **The package:** `trees.csv` gains four columns, `variant, yaw_deg, scale, base_z_cm`. The old columns keep their meaning, so the scatter reads it as before. `build.json` goes to 0.6.0: the `trees` block gains `assets` (per variant: the engine path and the bounds height) and `bounds` (the patch's box, or null for the whole site). `site.json` gains `tree_assets`: source, date and license per asset, the way `scatter_assets` does it (`package/manifest.py:197`). A 0.5.0 package still reads and validates.
- **A package check,** `unreal.trees`: every row names a variant in `build.json`, its scale is height over bounds height to 0.1%, its base is at or under the ground at its centre and no more than 3 m under it, and every asset has a source, date and license. A fault in `validate/faults.py` it catches: a base height raised 5 m.
- **The step,** `step_trees.py`, after the ground material and before the scatter. It reads the trees block and does nothing without one. It checks each variant's bounds height against `build.json` within 1% and fails with the listing link when a variant is missing or off. Trees go into tile actors of `TREE_TILE_M` (256 m) in `tuning.py`, spatially loaded, one skinned instance component per variant per tile, with one `DynamicWindData` asset in the step's folder beside the level. Each component carries the tag `s2s.trees.<variant>`.
- **The judge,** `tools/site2sim-ue/trees_judge.py`, pure, outside the engine, five rules on a dump the check writes:
  - **count:** the instances equal the rows inside the bounds, per variant
  - **place:** every instance within 1 cm of its row in X, Y and base Z, and 0.1 degree of its yaw
  - **height:** the variant's bounds height read in the engine, times the instance's scale, within 1% of the row's height
  - **ground:** the traced ground at the trunk's centre is at or above the base, and no more than 3 m above it
  - **repeat:** two builds give the same instances to 1 cm

## Built to be swapped

| What | How it changes |
|---|---|
| **A tree asset** (a pine pack, a grown oak) | a row in `tree_assets.py`, and the species it stands for in the map |
| **A rule** (how a variant is drawn, the sink) | one function in `tree_place.py`, tested in the gate |
| **The placement route** (skinned instances now, the PCG skinned mesh spawner or static meshes later) | `step_trees.py` alone. The package and the judge do not change |
| **The scatter's tree points** | stay on the table. The rows are the trees, so they agree by construction |

## Steps

**The pipeline half,** no Unreal, can run now:

1. The asset table, the rules and their tests. A row that needs a scale over 1.25 and one under 0.75 are in the tests, and the same seed gives the same table twice.
2. `process` writes the four columns, `build.json` 0.6.0 and `site.json`'s `tree_assets`. The golden fixture follows.
3. The check `unreal.trees` with its fault.
4. The judge with one true PASS and one true FAIL per rule in `tools/site2sim-ue/tests/test_trees_judge.py`.
5. On the real package: `process`, then `validate`, with the counts per variant and the share scaled over 1.25 in the result.
6. The gate.

**The Unreal half,** only with no other Unreal process on the dev PC:

7. **The editor setting.** A fresh editor through `uekit.py run --form editor` prints `r.RDG.TransientAllocator` and its source. True PASS: 0, from the project's config. True FAIL: the same run with `-ini:Engine:[SystemSettingsEditor]:r.RDG.TransientAllocator=1` reads 1.
8. **The fixture.** 20 trees on the x3 fixture landscape, placed by `step_trees.py` in the build process, saved, then read back by a second process: 20 of 20 within 1 cm. If the commandlet cannot fill or save skinned instances, the step runs in the editor form, the way the scatter's generate run does, and the result says why.
9. **The patch.** Build with `bounds` set to the patch. The trees line passes, with a true FAIL from a scratch build file whose base heights are raised 5 m. The scatter line and the read-back pass with 2d's numbers.
10. **The site.** Build with `bounds` null: 47,870 trees. The trees line passes. If it does and video memory stays under the line, the site is the default.
11. **Frames** in `.runs/2e/frames/`, 1280 x 720, each as `<pose>__before.png` and `<pose>__trees.png`: the scatter patch poses, `terrain_car_parks`, one pose above the forest at 120 m and one at 300 m. A verdict per frame, "Works" or "Not yet".
12. **Measured:** peak video memory in the build, the check and the frames, for the patch and the site, with the editor setting on. Seconds for the tree step alone, a full build, the check and the frames, before and after (D-036). The level's size on disk before and after. The count per variant, and the share of trees scaled over 1.25.

## Decided by

Fixed before the run.

- The gate passes with the new tests, and each new rule has one true PASS and one true FAIL.
- The editor setting reads 0 in a fresh editor, with the true FAIL.
- The trees line passes on the patch and on the site, with the true FAIL.
- The read-back and the scatter line are unchanged.
- Video memory under 7.8 GB at every peak.
- The look, by the owner flying the level.

## Not in this lane

- New tree packs, species other than the oak, PVE exports or grown variants.
- Wind tuning, the frame cost in a play session, collision.
- Small trees and the understory. They belong to the scatter (D-018).
- Grass on by default, more Fab assets. That is lane 2f.
- Any change to `ue/Config` or the project file.

## Reuse check

- x4's placement code, before any new engine calls.
- The engine's `DynamicWindData` and `InstancedSkinnedMeshComponent`, as x4 used them.
- PCG's Skinned Mesh Spawner was read in x4 and not tried. It stays the fallback if direct components fail in a partitioned level.
- The scatter's patterns: the tuning table, the manifest block, the check, the fault and the judge. Copy their shape.

## What it changes in the owner's project

One new step file in the build plugin, a few lines in `tuning.py` and `__init__.py`, and `build.json` 0.6.0. The oak pack is already installed there. Nothing is written into the pack. The level changes only when it is rebuilt after the merge.

## Eyes before merge

Trees are seen. The lane stays on its branch until the owner has flown the level. The builder works in `.wt/2e` on a fresh copy of the oak pack from the owner's project, not the one in `.wt/x4`, whose foliage meshes an export rewrote.

## Stop clause

Stop and report after 90 minutes on the pipeline half or 180 on the Unreal half, if video memory passes 7.8 GB, if the patch places a different count than its rows, if a site build takes over 15 minutes, if the editor crashes twice, if a write to the data drive fails or a 1 GB test write before the Unreal half fails, if the read-back fails and the reason is not found in 20 minutes, or if an Unreal process appears that the builder did not start.

## Result: the pipeline half

Built and run on 2026-11-28, no Unreal. Steps 1 to 6 of the lane are done. Steps 7 to 12 are not started.

**What was built.**
- `process/tree_assets.py`: the asset table (the oak, variants A to D with their bounds heights, engine paths, source, listing, license, dates) and the species map. License is "Fab Professional license, free listing", read from the listing's own details in `.runs/x2-fab`. The listing offers Personal and Professional, both free. Published 2026-11-06, installed 2026-11-27.
- `process/tree_place.py`: the pure rules. Variant, yaw, scale and base, drawn from a new stream `STREAM_PLACE = 3`. Numbers are in `tree_tuning.py`.
- `process/trees.py`: `trees.csv` gains `variant, yaw_deg, scale, base_z_cm`. `build.json` 0.6.0 gains `trees.assets` and `trees.bounds`. `site.json` 0.7.0 gains `tree_assets`. Both schemas follow.
- Check `unreal.trees` in `validate/tree_place_checks.py` (not `tree_checks.py`, which already exists), with the fault `tree_base_raised_5m`. A 0.5.0 package still validates, with that check giving no result.
- Judge `tools/site2sim-ue/trees_judge.py` with five rules: count, place, height, ground, repeat. Not wired into `s2sue check`.

**One call taken.** The first real run failed `unreal.trees`: 11 trees on cliff edges had a footprint low point more than 3 m under their centre (worst 3.63 m). The base is now held to `BASE_CLAMP_CM = 290` under the centre's ground. Those 11 stand with their downhill edge slightly in the air. The owner can change the number in `tree_tuning.py`.

**Real package** (`examples/hocking_hills.json`, `process` took 35 s, `validate` 23 s).
- Old columns of `trees.csv` are byte-identical: the sha256 of the first eight columns is `5277220862676df7...df589b0b` before and after.
- Counts per variant: A 36,819, B 6,366, C 2,853, D 1,832. Total 47,870.
- Share scaled over 1.25: 25.46%. Under 0.75: 1.52%. Max scale 1.850, min 0.310.
- Bounds in `build.json`: the 256 m patch for `hocking_hills`, null for the gorge fixture (both tested).
- Validate line: `PASS validate hocking_hills - 39 checks, 35 passed`. The trees line: `ok unreal.trees [gating]: 0 problems 47870 trees on 4 variants, 4 variants in build.json`.

**Checks run.**
- `tests/package/test_tree_place.py`: 18 passed.
- `tools/site2sim-ue/tests/test_trees_judge.py`: 13 passed, 1 skipped (real package, when not built), run five times, all green. Each of the five rules has a true PASS and a true FAIL.
- Gate, bare, with `S2S_DATA_DIR` set: `PASS gate all (79.3s) - 523 tests, lint clean`.

**Not verified:**
- Anything in Unreal: placement, the variants' bounds heights in the engine, the traced ground.
- The judge on a real engine dump. Its dump format is only fixed on paper.
- The look of a tree scaled to 1.85.
- The 11 clamped cliff trees by eye.

## Result: the Unreal half

Run 2026-11-29 in `.wt/2e`, UE 5.9.0, D3D12 on the dev PC's 8 GB card, never `-nullrhi`, one Unreal process at a time. About 60 minutes of the 180. Assets are real copies of the owner's `Content/Fab` and `Content/Megaplant_Library`. The oak pack's 57 files hash the same before and after every run.

**One owner change first.** The scale band now runs 0.75 to 1.6 (`tree_tuning.SCALE_MAX`). Whole table: A 20,847, B 15,789, C 8,733, D 2,501. Median scale 1.293. Over 1.6: 0.64%. Over 1.25: 56.0%. Under 0.75: 1.52%. The patch: A 122, B 115, C 84, D 60.

**Step 7, the editor setting.** Probe `tools/ue-kit/probes/editor_setting_probe.py`, run with `uekit.py run --form editor`. It reads the value, and the source the engine prints after a FLUSHLOG. No kit change was needed: `--ue-arg` already passes engine switches.
- True PASS: `PASS editor setting: r.RDG.TransientAllocator = 0 set by SystemSettingsIni`
- True FAIL, with `-ini:Engine:[SystemSettingsEditor]:r.RDG.TransientAllocator=1`: `FAIL editor setting: r.RDG.TransientAllocator = 1 set by SystemSettingsIni; ... reads 1, want 0`

**Step 8, the fixture.** 20 trees on the x3 fixture landscape (`make_trees_fixture.py`), placed by `step_trees.py` in the build commandlet, saved, then read back by a second process (`trees_fixture_dump.py`): 20 of 20 within 1 cm (worst 0.000 cm), all bases 9.9 to 10.0 cm under the traced ground. The commandlet can fill and save skinned instances, so the step stays in the build. Two engine facts that cost a round:
- A level loaded in the commandlet hands out no valid instance ids. `get_instance_transform` returns None and `set_custom_data_value` writes nothing. So the step writes each tree's row id into the `instance_custom_data` array in add order, and the dump reads `instance_data` and the component's transform.
- The first load of the oak's Nanite meshes in a fresh worktree built derived data for 184 s. After that, 1.5 s.

**The step.** `step_trees.py` sits after the ground material and before the scatter. It reads only `build.json` and `trees.csv`, does nothing without a trees block with `assets`, and fails on a variant that is missing or whose bounds height is off by more than 1%. Bounds read in the engine: A 17.785, B 15.006, C 13.091, D 8.453 m. Trees go into 256 m tile actors labelled `S2S_Trees_<col>_<row>` in the outliner folder `S2S_Trees`, spatially loaded, one skinned instance component per variant per tile, tagged `s2s.trees.<variant>`, no collision, on one `DynamicWindData` provider. Rules are in `tree_rules.py` (7 tests). `common.save` now refuses to save if anything under `/Game/Megaplant_Library/` is dirty. It never fired.

**Step 9, the patch.**

| Run | Line |
|---|---|
| true PASS | `PASS trees: 381 instances in 4 variants, count ok, place ok, height ok, ground ok, repeat ok, PASS scatter: 16968 instances in 11 classes, weights ok, ground ok, counts ok, repeat ok, PASS full weights: 4068289 vertices x 7 layers within 2 of 255 (worst 0), ..., merged 100/100 heights within 2 steps (worst 0.000 cm, 0.00 steps), trace 100/100 heights within 2 steps (worst 0.082 cm, 0.42 steps), 140 weights within 2 of 255 (worst 0.00)` |
| true FAIL, bases raised 5 m in a scratch package | `FAIL trees: 381 instances in 4 variants, count ok, place ok, height ok, ground FAIL, 381 of 381 have their base above the traced ground, worst 4.90 m, repeat FAIL, places differ by up to 500.0 cm between the two builds` |
| before the step, no trees | `FAIL trees: 0 instances in 0 variants, count FAIL, english_oak_a: 0 instances, the table has 122 rows inside the bounds` |

The scatter count is unchanged at 16,968, and the read-back holds 2d's numbers. Each repeat is a second build of the same package.

**Step 10, the site.** The first site build failed the ground rule: `FAIL trees: 47870 instances in 4 variants, ... ground FAIL, 3 of 47870 are sunk more than 3 m under the traced ground, worst 3.25 m`. All three stand on cliffs.
- Cause, measured: the pipeline read the ground bilinearly, but the landscape draws each cell as two flat triangles split from its north-west corner to its south-east one. At all 47,870 trees, the traced ground matched that triangle surface to 0.11 cm. Bilinear was off by up to 35 cm, the other diagonal by up to 1 m.
- Fix: `tree_place.triangles_clamped` replaces `bilinear_clamped` in the placement and in the `unreal.trees` check. The 290 cm clamp is unchanged. It only moves bases, not counts, variants or places. The golden fixture follows.
- Then: `PASS trees: 47870 instances in 4 variants, count ok, place ok, height ok, ground ok, repeat ok`, with the same scatter, weights and heights line as the patch. 64 tiles, 256 components. All 47,870 traces hit the landscape.
- Video memory stayed under the line, so `tree_tuning.TREES_WHOLE_SITE = True` is now the default (bounds null). Set it to False to go back to the patch. `process` 32 s, then `validate`: `PASS validate hocking_hills - 39 checks, 35 passed`, `ok unreal.trees [gating]: 0 problems 47870 trees on 4 variants`.

**Step 11, frames** in `.runs/2e/frames/`, 1280 x 720, main view route. `__before` has no trees, `__trees` is the site build, `__patch` is the patch build. Poses are in `tools/site2sim-ue/poses/hocking_hills_trees.json`.

| Frame | Verdict |
|---|---|
| `scatter_eye_forest_floor` | Works. Trunks stand on the leaf litter among the ferns, with their shadows on the ground. |
| `scatter_eye_rock_soil` | Works. The forest edge stands along the far side of the grass and asphalt. |
| `scatter_eye_car_park_edge` | Works. Trees line the far edge, none on the asphalt in view. |
| `scatter_above_30m` | Works. Trees stand on the strips between the car park rows, where the table puts them. |
| `terrain_car_parks` | Works. The forest covers the rim and slopes. Some trees stand on the car park islands, from the table. |
| `forest_above_120m` | Works. The forest follows the slope and the gorge edge. The crowns are thin and much alike. |
| `forest_above_300m` | Works. The forest is continuous over the site. Seen from far, it reads as one oak repeated. |

**Step 12, measured.** Video memory is from `nvidia-smi` once a second, with about 1,024 MiB in use before Unreal. Every peak is under 7.8 GB, and no out-of-memory line appeared.

| | Before | Patch | Site |
|---|---|---|---|
| peak, build | 4,285 MiB | 4,378 | 4,588 to 4,715 |
| peak, check | 1,444 | 1,493 | 1,535 |
| peak, frames | 5,752 | 6,096 | 6,111 |
| full build | 99.2 s | 108.4 s | 101.9 to 102.7 s (155.2 s the first time, generate 83 s) |
| tree step alone | none | 1.7 s (bounds 1.5, place 0.25) | 1.5 s (place 1.47) |
| check | 56.1 s | 55.4 to 56.2 s | 61.1 to 62.2 s (trees dump 4.2 s) |
| frames, 7 poses | 112.6 s | 114.4 s | 114.1 s |
| level on disk | 42.6 MB | 42.6 MB | 45.5 MB |

The editor setting probe peaked at 3,040 MiB. The loading proof's editor peaked at 5,768.

**How the owner opens and flies it.** Open `.wt/2e/ue/Site2Sim.uproject`, then `/Game/Sites/hocking_hills/hocking_hills`. It is the site build with every default step.
- In the Outliner, click `S2S_Scatter_Area`, then press Load in Details. This loads the patch's ground, the scatter and the four tree tiles over it (2,300 trees, all 381 of the patch).
- Right-click `S2S_View_Scatter` and pick Pilot. The camera now stands 2 m in front of its tree, because the tree now stands where it used to be (`tuning.SCATTER_VIEW_TRUNK_CLEAR_CM`).
- For more of the site, load a region in the World Partition window. Every tile holds its own trees.
- Proof in `.runs/2e/loading/`: opened fresh, no tree tile is loaded. After Load, 4 tiles, 2,300 trees and 16,968 scatter instances are loaded. The camera is 2.0 m from the nearest trunk and 1.93 m over the ground, and its frame `frames/scatter_view_pose.png` shows the trees.

**Not verified:**
- Anything in the owner's project. All of it ran in the worktree.
- The frame cost in a play session, and wind. The kit's editor does not draw its viewport.
- Tall oaks scaled to 1.85 by eye up close, and the cliff trees held by the clamp (their count after the sampler change was not recounted).
- Whether a tree on a car park island is a real tree. The step places what the table says.
- A missing pack's message names the asset path, not the listing link, because the step reads only `build.json`, and `build.json` carries no listing.
- The fixture probe level `/Game/Sites/_probe/t2e_fixture` is still on disk in the worktree (ignored by git).

Run records: the editor setting `.runs/20261129T041259Z-uekit-run` (PASS) and `.runs/20261129T041350Z-uekit-run` (FAIL); the fixture `.runs/2e/fixture/`; the checks `.runs/2e/check_*.txt` with their run folders; video memory `.runs/2e/vram_*.csv`; sizes `.runs/2e/size_*.txt`; the surface measurement `.runs/2e/tri_probe.py`.
