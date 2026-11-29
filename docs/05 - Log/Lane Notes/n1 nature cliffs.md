---
updated: 2026-11-29
lane: n1
branch: nature-cliffs
worktree: .wt/n1
status: pipeline half built 2026-11-29, gate green, waits on merge. the unreal half is queued
---
# Lane n1: nature rules N1 and N5, trees on cliffs

**The ask:** the owner's go on all open tree calls (D-041), with the nature rules taken as recommended: N1 and N5 first, as one module ([[Nature Rules - Approaches]]). The rules for rules are in that note: a rule changes only deduced things, one module with its source named, what it changed recorded per tree, a check with one true PASS and one true FAIL, numbers in tuning data.

**What it is:** a trunk on a cliff roots on stable ground and leans so its crown stays on the measured top (N1). A filled tree on a face over 60 degrees is dropped (N5). This lane is the pipeline half only. The lean in the level is the Unreal half, queued on the [[Board]].

## What exists

Read on 2026-11-29, nothing run.

- **The tree table** is built in `process/trees.py:68` (`tree_table`, pure, the validator rebuilds it). Detected tops come first, then the fill. Placement is `process/tree_place.py:81` (`place`), on its own random stream `STREAM_PLACE` (`tree_tuning.py:65`), so the fill and the species never move.
- **The base today** (`tree_place.py:60`): the lowest ground over a trunk circle of `TRUNK_RADIUS_M` 0.4 m times the scale, at 8 points, less `SINK_CM` 10, held at most `BASE_CLAMP_CM` 290 under the centre. Ground is read on the landscape's own triangles (`triangles_clamped`, `tree_place.py:44`), which matched the engine to 0.11 cm.
- **The csv** (`trees.py:33`): `id, origin, x_cm, y_cm, z_cm, height_cm, crown_radius_cm, species, variant, yaw_deg, scale, base_z_cm`. The Unreal judge reads columns by name (`tools/site2sim-ue/trees_judge.py:46`) and takes `id` as the row.
- **Crowns:** radius from height and the nearest neighbour, 1 to 8 m (`tree_tuning.py:38-41`). Trees keep `MIN_SPACING_M` 2 m apart.
- **Measured** (2026-11-28, `layers/slope.tif` at each tree, real site): 899 trees (1.9%) over 45 degrees, 532 of them filled. 408 over 60 degrees, 246 filled.
- **Schemas:** `build.json` 0.6.0 (`package/unreal.py:20`), `site.json` 0.7.0 (`package/__init__.py:14`). The golden fixture is `fixtures/sites/hocking_hills_gorge`, compared by `tests/package/test_golden.py`.

## Scope

1. **One rule module,** `process/nature_cliffs.py`, with `NAME`, `VERSION`, `SOURCE` (name a real field or forestry source you opened, or say plainly that none was opened). Its numbers go in a new `process/nature_tuning.py`.
2. **N5 first:** a filled tree whose trunk ground is over 60 degrees is dropped. A detected tree is never dropped.
3. **N1:** a tree whose trunk footprint is over 45 degrees moves its trunk to the nearest stable ground (footprint at or under 45) within its crown radius, keeping 2 m from every other trunk.
   - Detected: the crown top stays where it was measured. The tree leans so the crown is over that top. Lean = atan(move / height). Cap it in tuning (start at 25 degrees) and keep the move inside the cap.
   - Filled: its place was deduced, so the whole tree moves, with no lean.
   - No stable ground in reach: a detected tree stays as it is today, a filled one is dropped.
4. **Ids stay a row count.** Draws are made on the full table first, then the dropped rows go and the rest are numbered again, so every surviving tree keeps its variant, yaw and scale.
5. **Recorded per tree:** a `rule` column in `trees.parquet` and `trees.csv` (empty, `n1_moved`, `n1_unmoved`). The manifest's trees block gets counts: moved, unmoved, dropped, the largest move and lean.
6. **The csv for the Unreal half:** append `trunk_x_cm, trunk_y_cm, trunk_base_z_cm, lean_deg, lean_toward_deg` (compass bearing from trunk to crown top). The old columns keep their meaning, so today's Unreal step and its judges still pass on the new package. One bump, `build.json` to 0.7.0, to name the columns. `site.json` stays at 0.7.0 unless the manifest counts force it, and then say so.
7. **A validate check:** every moved trunk is on ground at or under 45 degrees, every detected crown top is unchanged against the table with the rule off, each lean matches atan(move / height) to 0.01 degrees, no filled tree stands over 60 degrees, trunks keep 2 m apart, counts match the manifest. One true PASS on the real package and one true FAIL from a fault (`validate/faults.py`).
8. **Regenerate the golden fixture's expected files** the way commit `baae443` did, and keep it under 1.2 MB.

## Checks

- `python tools/gate.py` from the worktree root, bare. PASS line and exit 0.
- New tests in `tests/package/test_nature_cliffs.py`, run five times green before calling them green.
- The real site: copy the main checkout's `sites/hocking_hills/raw` into the worktree's own `sites/hocking_hills/raw` (195 MB), then `process` and `validate` from there. Never write the main checkout's `sites/`. Report moved, unmoved, dropped, the largest move and lean, and the validate verdict line.

## Not in this lane

The Unreal half (the lean in the level), N2 to N4, new species, anything in `ue/` or `tools/site2sim-ue/`, the tree asset table (`process/tree_assets.py`), the ground masks.

Other lanes run beside this one: r1 (the land-use rule file, in `ground_tuning.py`, `surface_tuning.py`, `scatter_tuning.py`, `request.py`) and g1 (the world anchor, in `request.py`, `frames/`, the manifest's frame block). Keep off their files. The golden fixture's expected files will conflict at merge: the orchestrator regenerates them after each merge.

## Reuse check

Trunk relocation for rim trees is not in any open-source tree placer read so far ([[Geo Plugin Prior Art]] found no tool that places trees from a canopy model at all). Plain numpy on the existing grid readers.

## Stop clause

Time box 120 minutes. Stop and report if: moved plus dropped is over 1,500 or under 400 on the real site, any detected crown top moves, the median lean is over 20 degrees, or the change needs anything in `ue/` or `tools/site2sim-ue/` to keep today's checks green.

## The build the owner will play

None yet. The lean shows in the level only after the Unreal half.

## Result

Run 2026-11-29 in `.wt/n1`, branch `nature-cliffs`.

- **Built:** `process/nature_cliffs.py` (n5 then n1, pure, `SOURCE` says no field or forestry source was opened) and `process/nature_tuning.py` (45 and 60 degree limits, the 25 degree lean cap, a switch `NATURE_CLIFFS_ON`, on). The footprint's slope is the steepest slope layer cell under the trunk circle, read at its centre and 8 points round it. Candidates are cell centres, nearest first. A moved filled tree must also land where the fill allows it: canopy over 3 m, off ribbons, water and buildings, its height within the fill's drop of the canopy there, 2 m from every top.
- **Package:** `rule`, trunk and lean columns in `trees.parquet`, six columns appended to `trees.csv` (`trunk_x_cm, trunk_y_cm, trunk_base_z_cm, lean_deg, lean_toward_deg, rule`), `build.json` 0.7.0. The manifest's trees block gains a `nature` block with the counts. `site.json` stays 0.7.0: the trees block already took new fields.
- **Check:** `trees.cliffs`, gating. True PASS on the real package and the golden one. True FAIL from the fault `cliff_trunks_left_on_face` (each leaning trunk written back under its crown top). `trees.density` now adds the cliff drops back before comparing with the target, since the drop is checked against the rules-off rebuild.
- **Real site** (`examples/hocking_hills.json`, raw copied into the worktree): 47,497 trees (15,963 detected, 31,534 filled). Moved 684 (379 detected, they lean), unmoved 69 (detected, no stable ground in reach), dropped 373 (315 by n5, 58 by n1). Moved plus dropped 1,057. Largest move 4.47 m, largest lean 11.31 degrees, median lean 5.19 degrees. No detected crown top moved.
- **Validate on the real site:** `PASS validate hocking_hills - 40 checks, 36 passed, over their starting value (not gating): registration.roads_imagery, no result: registration.canopy_ndvi, registration.water_terrain, registration.streams_terrain`. `trees.cliffs`: closest trunks 2.0 m, leans exact.
- **Golden fixture:** 15 moved, 9 dropped, 201 trees. Expected files regenerated as `baae443` did, fixture 960 KB.
- The counts differ from the 2026-11-28 measure (408 over 60) because that read the slope at the tree's point, and this reads the steepest cell under the trunk circle.

**Not verified:** the Unreal step on the new package (today's step reads columns by name and should ignore the new ones, not run). No frame of a leaning tree yet.

