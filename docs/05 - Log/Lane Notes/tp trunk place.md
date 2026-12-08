---
updated: 2026-12-08
type: lane
status: building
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

(to be filled by the builder)
