---
updated: 2026-11-30
lane: n1u
branch: nature-lean
worktree: .wt/n1u
status: built and checked 2026-11-30 (daa275c), level framed by the orchestrator. Waits on the owner's look before merge
---
# Lane n1u: the lean in the level

**The ask:** D-041, a go on the nature rules as recommended, N1 and N5 for cliffs first. Lane n1 built the pipeline half ([[n1 nature cliffs]]): a detected tree on a cliff edge moves its trunk to stable ground and leans so its crown stays over the measured top. This lane makes the level show it.

## What exists

Read on 2026-11-30, nothing run for this lane.

- **The table** (`pipeline/src/site2sim/process/trees.py:40`): `trees.csv` carries `trunk_x_cm, trunk_y_cm, trunk_base_z_cm, lean_deg, lean_toward_deg, rule` after the old columns. `rule` is empty, `n1_moved` or `n1_unmoved`. `lean_toward_deg` is a compass bearing from trunk to crown top, 0 north, 90 east (`process/nature_cliffs.py:44`). On the real site: 684 moved (379 detected, which lean), largest lean 11.31 degrees, median 5.19.
- **The level frame:** X east, Y south, Z up, the pivot at the base (`tools/site2sim-ue/trees_judge.py:11`).
- **The step today** (`ue/Plugins/Site2SimBuild/Content/Python/site2sim_build/step_trees.py:62`): each instance is `Transform(Vector(x, y, base_z), Rotator(yaw=yaw), scale)`, read by `tree_rules.parse` (`tree_rules.py:42`) from `x_cm, y_cm, base_z_cm, yaw_deg, scale`. The trunk and lean columns are ignored, so a moved tree stands upright at its crown top today.
- **The judge** (`tools/site2sim-ue/trees_judge.py:88` `place_fails`): every instance within `place_tol_cm` of its row's `x_cm, y_cm, base_z_cm` and `yaw_tol_deg` of its yaw. `ground_fails` traces the ground at the instance centre.
- **Lane tc** (running) replaces the tree table with one tree per crown. Cliff rules N1 and N5 run on whatever table comes out, so this lane builds on tc's table after tc merges.

## Scope

0. **Prove the rotation on a fixture first.** The order of `unreal.MathLibrary.compose_rotators` and the sign of an axis-angle tilt in a left-handed frame are not read yet. Read the 5.9 Python API stub (`Intermediate/PythonStub/unreal.py` in the project) for `compose_rotators`, `rotator_from_axis_and_angle` and `Quat`, then on the probe level place three instances: upright, leaning 20 degrees toward +X (east), leaning 20 degrees toward +Y (south), each with yaw 90. Dump them. PASS only if each top point, pivot plus the rotated (0, 0, height), lies on the side it should, and yaw still turns the tree about its own trunk. Write the recipe here before step 1.
1. **Pipeline side, none if possible.** The columns are there. Take the lean direction from the vector trunk to crown top in level cm (`x_cm - trunk_x_cm, y_cm - trunk_y_cm`), not from the bearing, so no frame conversion is needed. The bearing stays as a cross check in the judge.
2. **The step** (`tree_rules.py`, `step_trees.py`): a moved tree (`rule == n1_moved`) is placed at `trunk_x_cm, trunk_y_cm, trunk_base_z_cm`, spun by its yaw about its own trunk, then tilted by `lean_deg` toward its crown top. Every other tree as today. A table without the trunk columns builds as today.
3. **The judge:** a moved tree is placed against its trunk columns. A lean check: the instance's up axis is `lean_deg` from vertical, within 0.5 degrees, toward the bearing within 2 degrees. A crown check: the rotated top lands within 3% of the tree's height of its measured top (a tilt puts it `h sin(lean)` out instead of the rule's `h tan(lean)`, 5 cm short at 4.5 m over 30 m). Ground at the trunk centre as today.
4. **Tests offline** in `tools/site2sim-ue/tests/`: the rule parse with and without the columns, the lean and crown checks on synthetic dumps (one true PASS, one true FAIL each).
5. **The level:** build the site from the package into its own folder `/Game/Sites/hocking_hills_lean/hocking_hills_lean` from the main checkout's kit ([[Known]]: the kit takes its project from the checkout it runs in), check with the repeat rule, and frames of three leaning trees on a gorge rim from close, side on, plus the poses of `poses/hocking_hills_trees.json`. Video memory sampled once a second, stop over 7.8 GB.

## The recipe (step 0, run 2026-11-30)

No 5.9 Python stub in the project (it is only written in developer mode), so the engine's own source was read instead: `FRotator3d::Quaternion` and `FQuat4d::Rotator` in `Core/Private/Math/UnrealMath.cpp`.

- **Recipe:** `q = tilt * spin` as FQuat multiplies (spin first). `spin` is about +Z by the yaw. `tilt` is about the unit axis `Z x d = (-dy, dx, 0)` by `lean_deg`, with `d` the level direction trunk to crown top, which takes up to `(dx sin, dy sin, cos)`. The plain algebra holds in the left-handed level frame.
- **Into the engine:** `q` goes to `(pitch, yaw, roll)` by `FQuat4d::Rotator`'s formula in plain Python (`tree_rules.rotator_of`), then `unreal.Rotator(roll=, pitch=, yaw=)` in a `Transform`. A tree that did not move keeps `Rotator(0, yaw, 0)` as before, with no maths on it.
- **Probe:** `tools/ue-kit/probes/lean_probe.py` on `/Game/Sites/_probe/n1u_lean/n1u_lean`, five instances on one `InstancedSkinnedMeshComponent`, read back through `trees_dump.world_transforms`. PASS first try: up `(0.34202, 0, 0.939693)` for east and `(0, 0.34202, 0.939693)` for south, lean 19.99994 degrees (the dump's 6-place rounding), yaw undone from the tilt 0.000 off, pivot on the trunk to 0 cm, the engine's own `Rotator.quaternion()` equal to the plain Python quaternion (|dot| 1.0). Yaw 90 and yaw 0 at one lean share the up axis exactly, forwards 90.000 degrees apart, so yaw spins the tree about its own trunk.

Steps 1 to 4 built on 2026-11-30: no pipeline change, `tree_rules.place_of` is the one rule, the dump carries each instance's quaternion, and the judge gained the `lean` and `crown` rules (tolerances in `s2sue.json`). The crown rule holds the top across the ground only, since the trunk stands on other ground than the crown top's. On the real table the rule's own tops land at most 0.65% of height off the measured tops. Step 5 is the orchestrator's.

## Result, step 5 (2026-11-30, the orchestrator)

- **The level,** from a local integration branch in the main checkout (`integrate-n1u`, main plus this branch), from main's package (92,020 trees, 888 moved, 337 of them detected and leaning): `/Game/Sites/hocking_hills_lean/hocking_hills_lean`. `PASS s2sue build (155.7s)`, rebuilt, then `PASS s2sue check (88.7s) - PASS trees: 92020 instances in 24 variants, count ok, place ok, lean ok, crown ok, height ok, ground ok, repeat ok, PASS scatter: 13620 instances in 11 classes, ... repeat ok, PASS full weights ...`.
- **Frames:** `PASS s2sue frames (112.7s)`, 3 frames from `tools/site2sim-ue/poses/hocking_hills_lean.json` (the three detected leaners with the largest lean times height, 50 m apart, side on from 1.1 heights). Video memory peak 7,331 MiB.
- **The look:** `lean_tree_42005` shows a rim oak leaning about 13 degrees out over the gorge, and it reads natural. `lean_tree_84432` sits inside the branches and shows little. `lean_tree_34542` shows the rim but no clear lean. Verdict: works, one good frame. Better poses would stand off the rim on the gorge side.
- **Not merged:** D-057's merge on the orchestrator's look covered only that night's batch, so this lane waits for the owner's eyes.

## Seams

- A row of data: the trunk and lean columns, and the tolerances in the judge's cfg.
- One swappable file: the rule that turns a row into a transform (`tree_rules.py`). A later rule, such as a bent trunk grown with PVE instead of a tilt, replaces that one function.
- What a later idea replaces: the tilt is a stand-in for a tree that grew toward the light. PVE growth with a light direction would bend the trunk instead.

## Not in this lane

N2 to N4, new species, the pipeline's cliff rules, the ground masks, the talus apron.

## Tests and the gate

`python tools/gate.py` from the worktree, bare. The kit's offline tests are in the gate. The level is proved by `s2sue check` with the repeat rule, not by the gate.

## Stop clause

Time box 120 minutes. Stop and report if: the fixture probe does not show the tilt on the expected side after two tries, any moved tree's top lands more than 3% of its height off its measured top, any other tree's place changes against main's build, or video memory passes 7.8 GB.
