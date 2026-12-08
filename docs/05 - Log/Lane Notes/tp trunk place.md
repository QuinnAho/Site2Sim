---
updated: 2026-12-08
type: lane
status: merged, off by default
---
# tp, where a trunk stands under its crown

**Ask.** A trial taken on the night run of 2026-12-08 under D-073, behind a switch that is off by default. It comes from the realism look ([[rl realism look]]): the trunks stand in a near lattice, all upright, all on a whole metre, and 228 of them stand on a road or a trail.

**Branch and worktree.** `trunk-place`, in `.wt/us` (reused after the understory merged, since it holds the site's raw data).

**The idea.** A real trunk's base is not under its crown's top. In two deciduous stands the crown's centre sat 1.18 m and 0.93 m from the base on average, 3.05 m and 3.29 m at most, and pointed downslope ([[Tree Lean and Trunk Offset]], read in full). So each canopy tree keeps its crown where the canopy shows it, and its base moves by a drawn offset. The lean follows from the offset and the height. No tree is added and no crown moves (D-022).

## What exists

- The cliff rule already moves a trunk and sets a lean: `pipeline/src/site2sim/process/nature_cliffs.py` (`lean_of` at 69 to 76, the reach at 129), with the columns written in `process/trees.py`.
- The check that pins it: `pipeline/src/site2sim/validate/tree_checks.py` 432 to 451. It fails a filled tree that leans, a trunk off its crown top with no `n1_moved` mark, and two trunks under 2.0 m.
- The Unreal step draws a lean only for `n1_moved` rows: `ue/Plugins/Site2SimBuild/Content/Python/site2sim_build/tree_rules.py` 113 to 125, and the judge `tools/site2sim-ue/trees_judge.py` 73 to 92. The tilt maths are proven ([[n1u nature lean]]).
- The spacing experiment on the real table: the research note, section 3.

## Scope

1. **One rule module** in `pipeline/src/site2sim/process/`, pure, with every number in a tuning file beside it. Off unless `S2S_TRUNK_OFFSET=1`, the way the understory's switch works. With it off the table is the same to the byte.
2. **The offset.** For every canopy tree the cliff rule did not move: a distance drawn from a Rayleigh distribution with a mean of 1.05 m (the mean of the two stands; a Rayleigh with that mean gives about 3.1 m at one in a thousand, beside the measured 3.05 and 3.29 m). The shape is a design choice. Capped at the tree's crown radius and at the height times tan of 25 degrees.
3. **The direction.** A function of its own, picked by name: `uniform`, or `downslope`, which draws round the downslope bearing with a concentration that grows with the slope (a von Mises, concentration 0.6 at 9 degrees, none on flat ground, capped at 0.9). The default of the rule is `downslope`. The concentration is a design value: the paper gives the test, not the spread.
4. **A trunk on a road or trail.** A tree whose crown top is over a blocked cell takes the nearest free cell inside its crown radius as its base, in place of the draw. If there is none it stays and is counted.
5. **Where a base may land.** A free cell, at a spot inside the cell and not its centre, on a footing the cliff rule would accept. If the drawn spot fails, halve the offset up to 4 times, then leave the tree as it was.
6. **A floor between bases** of 1.0 m: halve the offsets of the pair up to 6 passes, then leave the tree as it was.
7. **The columns.** `trunk_x_cm`, `trunk_y_cm`, `trunk_base_z_cm`, `lean_deg`, `lean_toward_deg` by the cliff rule's own sign, and `rule` set to `trunk_offset` or `trunk_off_road`. The understory already reads the trunks, so it follows by itself.
8. **The check.** A new check for the moved rows: the crown spot is the same as with the rule off, the base is on a free cell, no two bases under 1.0 m, the offset is inside the crown radius, the lean is atan of offset over height within 0.01 degrees and at most 25 degrees, and the mean offset is within 20 percent of 1.05 m. The old check keeps its rules for every other row. One fault that makes it fail.
9. **The Unreal side, not run:** `place_of` and the judge accept the two new rule values. Pure, with the kit's tests.
10. **The real site:** one run with the rule on, and the numbers below.

## Numbers to print

Before and after, for the trunk bases: Clark and Evans R over 368.23 ha, the nearest neighbour mean and its coefficient of variation, pairs under 2.0 m and under 1.0 m, the mean and largest offset, the lean's median and the share over 5 and over 10 degrees, trunks on a blocked cell (228 today), trunks on a whole metre (92,020 today), trees left as they were and why. The research note's experiment gives R 1.47 at a mean offset of 0.69 m and 1.34 at 1.30 m, so about 1.4 is expected: print it, do not tune to it.

## Stops

- The mean offset outside 0.8 to 1.3 m on the real site.
- More than 10 percent of trees left as they were.
- Any crown spot moved, or the table with the switch off not the same to the byte.
- The process run over 600 s.
- The same proof failing three times.

## Not in this lane

Any Unreal run or frame. A bent trunk grown in PVE. Real tops from lidar. Turning it on by default.

## Reuse check

The cliff rule's `lean_of`, its footing test and its columns. numpy and scipy, both already in the lock. Nothing new to install.

## Seams

A row of data: every number in the tuning file. One swappable file: the rule module, and inside it the direction function picked by name. A later idea replaces: the draw with real base to top vectors from lidar, the direction with a light or neighbour rule.

## Run

**Built.** `process/trunk_offset.py` with its numbers in `process/trunk_offset_tuning.py`. Off unless `S2S_TRUNK_OFFSET=1`, and `S2S_TRUNK_OFFSET_DIRECTION` picks `uniform` or `downslope` (the default). Each draw is keyed by the tree's crown cell, so adding a tree moves no other draw. It runs in `trees.py` after the cliff rules and before the understory. Rows the cliff rules marked (`n1_moved`, `n1_unmoved`) are never touched. The rule column gains `trunk_offset` and `trunk_off_road`. site.json's trees block gains a `trunk_offset` block when the rule ran (schema updated). A new gating check, `trees.trunk_offset`, covers the moved rows. `trees.cliffs` keeps its old rules for every other row. One fault, `trunk_offset_on_road`. On the Unreal side, `place_of` and the judge treat the two new values as they treat `n1_moved`. Nothing ran in Unreal.

**Checks seen to fail.** The new check passes the golden table with the rule on. It fails on each break in its pure test: a crown spot moved, a base past its crown radius, a lean 1 degree off, two bases 0.3 m apart, a mean offset of 0.72 m, and a count that differs from site.json. It also fails on the fault. `trees.cliffs` fails when an offset row loses its mark.

**The real site**, before and after (R over 368.23 ha, about 1.4 expected):

| What | Before | Downslope | Uniform |
|---|---|---|---|
| Clark and Evans R | 1.578 | 1.417 | 1.407 |
| Nearest neighbour mean, CV | 4.99 m, 0.247 | 4.48 m, 0.302 | 4.45 m, 0.305 |
| Pairs at 2.0 m or less, under 1.0 m | 2,630, 0 | 3,216, 0 | 3,285, 0 |
| Mean, largest offset | 0, 0 | 1.02 m, 3.83 m | 1.02 m, 3.83 m |
| Lean median, over 5, over 10 deg (moved rows) | 0 | 2.86 deg, 15.6%, 0.66% | 2.86 deg, 15.6%, 0.68% |
| Trunks on a blocked cell | 230 (19 asphalt, 209 gravel) | 9 | 9 |
| Trunks on a whole metre | 92,020 | 1,015 | 1,007 |
| Moved: offset, off road | 0 | 90,784, 221 | 90,792, 221 |
| Left as they were | n/a | 102: 94 no landing, 8 road with no free cell, 0 floor | 94: 86, 8, 0 |
| Floor passes | n/a | 3 | 2 |

R about 1.4 expected: met (1.417 and 1.407). No number was tuned to reach it. The 1,015 on a whole metre are the 888 cliff-moved trees, the 25 cliff-unmoved ones and the 102 left. The process ran in 193 s with the rule on (the tree step 89 s). Validate: PASS, 58 checks, on the downslope run. The downslope package, without its raw folder, is in `sites/hocking_hills_tp`. No stop was hit: the mean offset is in 0.8 to 1.3 m, 0.11% left, no crown spot moved, the switch off gives the fixture's table to the byte.

**Gate.** Two runs failed on this lane's own files before it passed. The check id list in `test_site_checks.py` needed the new id. The kit's real-table test held that over 1,000 rows stay upright, which is no longer true with the rule on (119 do). It now holds the table's size, and still checks every upright row builds as today and every moved one leans onto its top (worst 0.76% of height).

**The orchestrator's check (2026-12-08).** Gate on the committed head `17798c9`, bare: `PASS gate all (433.4s) - 1223 tests, 12 skipped, lint clean`, exit 0. Merged to main with the switch off. Main after the merge (`b586b9b`): `PASS gate all (329.9s) - 1231 tests, 4 skipped, lint clean`.

Checks the builder did not see, on the downslope package against the table without the rule, by a one-off script:
- No crown column differs on any of the 92,020 rows: place, height, crown radius, model, yaw, scale.
- 91,005 rows moved. Mean offset 1.019 m, median 0.965 m, largest 3.827 m. Five rows pass their crown radius by 0.1 cm, which is the table's rounding.
- The lean column is atan of offset over height within 0.009 degrees. The rows not moved keep their trunk.
- Bases on a blocked cell go from 228 to 10, on a whole metre from 92,020 to 1,015, and on ground over 45 degrees stay at 25.
- R goes from 1.578 to 1.417 and the nearest neighbour's CV from 0.247 to 0.302, with no pair under 1.0 m.
- Downslope holds: on slopes of 9 degrees and more, 73.9 percent of crowns sit downhill of their base (mean cosine 0.38). On ground under 3 degrees the mean cosine is 0.07.

A map of an 80 m window with each base before and after: `.runs/realism/trunk_maps/offset_closed.png`. In tall closed forest the trees stand about 9 m apart, so a 1 m offset is a small change there. The lattice is in the filled stands at 5 m. Not seen in a level: no frame exists.

**Not verified.**
- Validate on the uniform run.
- Anything in Unreal: the build, the judge on a dump, how the trunks look.
- Whether the downslope direction reads as downslope by eye. Its numbers come out almost the same as uniform's.
- The judge's crown rule allows a top 3% of the height off the crown spot. A tilted tree's top falls short by tan minus sin of its lean, which passes 3% at about 22.5 degrees. The largest lean here is 14.0 degrees, so no row is near it today.
