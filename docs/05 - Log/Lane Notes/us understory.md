---
updated: 2026-12-08
---
# Lane us: the understory

The stems under the crowns: saplings and small trees that fill the space between the floor and the canopy. A trial behind a switch that is off by default.

## The ask

The owner flew the leaf level on 2026-12-08, found it still lacking realism and asked to find out why, with leave to take assumptions on a night run (D-073). The realism read found green at trunk height at 0.057 in the level's eye frame, against 0.82 in May photos of moist coves and 0.36 in the site's own July photos ([[rl realism look]]). It is under every photo of both sets, and third in the order of the gaps after the light and the ground's colour. This lane is the waiting item "the trees under the canopy", taken as a trial.

## Branch

`understory` in `.wt/us`, from main on 2026-12-08.

## What exists (read by a scout on 2026-12-08, `.runs/realism/trees_scout.md`, not in git)

- The tree table holds canopy trees only: the lowest is 3 m (`tree_tuning.py:11`), 14.7 percent stand at 15 m or under. Its two origins are `detected` and `filled` (`trees.py:36`).
- The research and its plan: [[Understory from Inventory]], section 5. Counts per hectare from the national forest inventory for 12 southeast Ohio counties, oak-hickory and maple-beech-birch: stems of 2.5 to 7.4 cm 813 and 554, stems of 7.6 to 12.4 cm 252 and 185. Heights by class were not tallied there. Field plots give 2,265 saplings per hectare ([[Forest Structure Rules]] S3).
- The Unreal tree step reads only place, base, yaw, scale and variant (`step_trees.py`), so more rows need no engine change. Memory did not move from 47,520 to 92,020 trees ([[Tree Memory Budget]]). Frame time per tree was never measured.
- Four small variants are already in the rule file with their measured heights: beech C 7.94 m and D 5.76 m, maple C 6.16 m and D 2.58 m. Beech and maple are also the most common saplings of the real stand (red maple 13.6, sugar maple 13.3, beech 7.0 percent).
- More stand-ins are installed and not in the rule file: hazel, spindle and elder shrubs, and beech, maple, aspen and rowan saplings from 0.5 to 5 m. Each needs its height read in the engine first.

## Scope

1. **The stand table, built once.** A script follows the research note's step 1: the inventory's public tables for Ohio, live trees in the 12 counties, by forest group, in 2 inch classes, with the median height and the stems per hectare. It writes a small rule file with its source, year and license. If the tables cannot be had inside 30 minutes, the counts above and the 2 to 8 m range of [[Forest Structure Rules]] S3 stand in, and the note says so.
2. **The module**, one file, pure: `process/tree_understory.py`. It draws stems of 2.5 to 12.4 cm from the stand table for each forest group and places them by the research note's rules, each a named value: weight 1.0 under closed canopy and 1.5 in gaps, at least 1.0 m between understory stems, at least 0.4 crown radii from a canopy trunk, 60 percent of the thin stems in clumps of 4 m around gap seeds, a height of at most 0.7 of the canopy over the point, none on a blocked cell, species by forest group and wetness.
3. **Names:** `UNDERSTORY_ON` (off), `UNDERSTORY_DENSITY_SCALE` (1.0 is the inventory's count, a trial sets less), `UNDERSTORY_MIN_HEIGHT_M` (2.0), and the scale band a variant may be stretched over.
4. **The rows** go in the tree table with a third origin, `understory`. The cliff rules skip them. The canopy checks (the 2.0 m spacing, the density) leave them out, and they get their own: the count within 5 percent of the target after the rules, no stem on a blocked cell, the 1.0 m spacing, the height cap.
5. **Assets:** the four variants above first. A stem no variant can serve inside the scale band is dropped and counted. More variants are rows to add once their heights are read in the engine.
6. **Proof without Unreal:** the switch off gives today's table byte for byte on the fixture. The real site processed at scales 0.1 and 1.0, with the counts, the time and the validation line.
7. **With Unreal, later, on a level of its own:** the cost in steps (scale 0.1, 0.3, 1.0) against the card's 7,800 MiB stop and the frame time, then frames at the realism read's poses.

## Checks

- `python tools/gate.py`, bare, in the worktree.
- Each new test file runs five times, and each new check is seen to fail once.

## Not in this lane

- Shrub species with no asset, seedlings and the herb layer (the ground cover groups own that), evergreen understory.
- Reading new assets' heights in the engine.
- Anything on in the default build.
- Real positions from lidar, which is the root fix for where trees stand and is still a waiting item.

## Reuse

The inventory's own tables are the count. The tree step, its wind, its tiles and its checks carry the rows. No new placement engine.

## What the owner flies

A level of its own, named when it is built.

## Seams

- The stand table is a data file. Another region is another file.
- Every placement number is a named value.
- The module is one file behind one switch. Off gives the table as it was.
- A variant is a row.

## Stop

- The real site at scale 1.0 gives under 150,000 or over 900,000 stems.
- `process` on the real site takes over 600 s (it took 130 s).
- Over 10 percent of the stems find no variant.
- The same proof fails three times.

## Run

### 2026-12-08, the pipeline side, stopped on the variant line

**Built.** All of it is off by default. With the switch off, the fixture table is the same to the byte (test).
- `process/stand_table.py` builds `rules/understory_stand.json` from the inventory's Ohio CSV files (PLOT, COND, TREE, 131 MB, kept in `cache/`, not in git). It takes live trees of 1.0 to 4.9 in on forested plots in the 12 counties, each plot's latest visit in 2021 to 2025. That is 509 plots, of which 244, 59 and 47 hold oak-hickory, maple-beech-birch and other forest. The count is a pooled ratio with no stratum weights. Stems per ha come out as oak-hickory 683 thin and 224 thick (the service gives 813 and 252), maple-beech-birch 583 and 193 (554 and 185), other 790 and 289. Median heights are 5.8 to 6.4 m thin and 10.2 to 10.7 m thick. Those are taller than the 2 to 8 m the notes assumed.
- `process/tree_understory.py` is pure, with every number in `process/understory_tuning.py`. Each stem goes on forest ground (off blocked cells), with gaps weighted 1.5. 60 percent of thin stems sit in 4 m clumps round gap seeds, and clumps take their room first. Stems keep 1.0 m apart and stay 0.4 crown radii off canopy trunks. Height comes from the class's quantiles between 2 m and 0.7 of the highest canopy within 5 m. A clump pool short of room hands the rest to the scattered stems, counted as `clump_short`. A stem with no variant inside the 0.7 to 1.4 band is dropped and counted.
- The rows go into the tree table with origin `understory`, after every canopy rule. The cliff rules never see them. The canopy checks leave them out. A new check, `trees.understory`, judges the count with the no-variant drops (within 5 percent of the target), blocked cells, the spacing, the height cap and the trunk distance. site.json gets `trees.counts.understory` and a `trees.understory` block with the counts and the stand table's source. The schema has both.
- A run turns it on with `S2S_UNDERSTORY=1` and sets the density with `S2S_UNDERSTORY_SCALE`, the same kind of override rule n2 uses.

**Checks.** The gate passed with 1,172 tests. The two new test files went green five times each. `trees.understory` was seen to fail three ways: in a test on a short table ("8.1% off the target"), on each break in its pure test, and on the fault `understory_stem_on_road` ("1 stems stand off forest ground or on a blocked cell").

**Real site, scale 0.1.** Process took 205 s (130 s before) and validate passed 57 checks.
- Canopy: 92,020 trees as before.
- Understory: target 33,494, of which 28,399 were placed and 5,095 had no variant. That is 15.2 percent no-variant, over the 10 percent stop, so the scale 1.0 run was not made.
- Density: 78 stems per ha of 363.9 ha of forest ground.
- Heights p5, p50, p95: 4.06, 6.53, 10.42 m.
- Variants: maple C 52.8, beech C 28.6, beech D 14.0, maple D 4.6 percent.
- Nearest neighbour mean 4.64 m, min 1.0 m. Thin stems in clumps: 59.7 percent.

**Why no variant.** Nothing serves 3.61 to 4.03 m (about 5 percent of stems) or anything over 11.1 m (about 11 percent, mostly thick stems). A band of 0.7 to 1.6 would leave about 6 percent, and 0.7 to 2.0 under 1 percent. These are estimates from the stand table, not runs. The other fix is a taller small variant (beech or maple at 12 to 16 m) or a variant near 4 m.

**Not verified**
- The scale 1.0 run, its count, its time and its nearest neighbour mean.
- Any cost or look in Unreal.
- The stand table's stratum weights. The pooled ratio is 5 to 16 percent off the service's numbers.
- The licence terms on the inventory's own pages, beyond the note's reading.
- Species by wetness. It runs only when rule n2 is on, and nothing checks it.
- The placement numbers, which are design values from the research note.

### 2026-12-08, the wider variant list

**Change.** The understory now draws from every variant of the rule file's five rows (24: oak, grown oak, beech, maple, baltic pine). Each species takes its canopy rows first (oak, hickory, tulip poplar, hemlock, ash, elm and sycamore the two oak rows, maple, beech and pine their own), then any row that serves its height. The band stays 0.7 to 1.4. Worked from the stand table before any run: the old four variants left 14 to 17 percent unserved, the 24 leave 2.4 to 5.2 percent at 1.4 (1.3 to 2.0 at 1.5, none at 1.6). That is under 10, so the band was not widened. One hole is left, 3.61 to 4.03 m. A new test pins the 24 variants, the hole and the share under 10 percent, and it was seen to fail on the old four rows.

**Runs on the real site** (one at a time, validate PASS with 57 checks each, `trees.csv` row counts match the table).

| scale | understory placed | no variant | per ha | p5 / p50 / p95 m | process | table rows |
|---|---|---|---|---|---|---|
| 0.1 | 31,738 | 1,756 (5.2%) | 87 | 4.10 / 6.90 / 12.87 | 201 s | 123,758 |
| 0.3 | 95,514 | 4,970 (5.0%) | 262 | 4.09 / 6.89 / 12.87 | 178 s | 187,534 |
| 1.0 | 318,608 | 16,333 (4.9%) | 876 | 4.12 / 6.94 / 12.86 | 196 s | 410,628 |

Per ha is over 363.9 ha of forest ground. At every scale the variants split about the same: maple 65 percent (maple C 43), beech 15, oak 13, grown oak 5, pine 1. The packages are kept without `raw` as `sites/hocking_hills_u01`, `_u03` and `_u10`.

**The orchestrator's check (2026-12-08).** Gate on the committed head `92fe108`, bare in `.wt/us`: `PASS gate all (316.5s) - 1176 tests, 12 skipped, lint clean`, exit 0. Merged to main, since the switch is off and the default table is the same to the byte. Main after the merge (`23ae624`): `PASS gate all (307.7s) - 1212 tests, 4 skipped, lint clean`. Not seen by the orchestrator: no frame exists yet.

**Maps, seen by the orchestrator.** Three windows of 150 m from the 30 percent package, drawn from above: `.runs/realism/understory_maps/closed.png`, `gaps.png`, `edge.png`. Under closed canopy the stems are scattered, 407 beside 403 canopy trees. In the gaps the thin stems stand in tight clumps on the lowest canopy, and a third to two fifths of a window's stems stand where the canopy is under 12 m. None stands in the lake. The map script counted 5 stems of 571 on a trail's edge. That was the script: the layers are 2,017 cells with a cell centred on each metre, and the script cut where it should have rounded. Counted with the right cell over the whole site, 1 stem of 95,514 falls on a blocked cell, and the package's own check counts none. That one was not chased. The dots and the tint in the three pictures sit up to half a metre off for the same reason.

The same count found an old limit again, not from this lane: 228 of the 15,620 detected canopy trees (1.5 percent) have their trunk on a road or trail cell, 19 on asphalt and 209 on gravel ([[tc tree crowns]] records 233). It is in [[rl realism look]] as a fix to try.

### 2026-12-08, a fresh verifier's findings: four faults, none in the default build

A verifier that never saw the builder's work ran ten checks of its own on the full count package (`.runs/realism/understory_verify.md`, its script beside it, both kept out of the repo). Six pass: the canopy rows are the same in every column, the count, the spacing, the model's fit to each stem, the species shares, and stems are 3.45 times denser where the canopy is under 12 m. Four found something, and the orchestrator counted the worst one again with the package's own slope layer:

1. **Stems on cliff faces.** 6,420 stems (2.0 percent) stand on ground steeper than 45 degrees, the cliff rule's own limit for a footing. 3,188 are over 60 degrees and 843 over 72. No filled canopy tree is over 45. The lane kept the cliff rules away from the understory, and nothing else kept the stems off the walls. In a gorge view this is saplings growing out of rock faces.
2. **Stems inside building outlines.** 33 stems stand inside a building's polygon and 2 on a blocked cell. A stem takes any spot inside a free cell, so its own point can cross an outline that its cell's centre does not.
3. **The height cap reads a square.** 1,953 stems (0.6 percent) are over 0.7 of the highest canopy within a 5 m circle. The module takes the highest inside an 11 m square, corners and all.
4. **Clumps thin out at the full count.** The package's own record says 26.5 percent of thin stems sit in clumps at the full count, against the 60 percent the rule sets and the 59.7 the 10 percent run gave. A clump holds only so many stems 1 m apart, and the rest are scattered.

Also seen, not faults: the per-group counts run 0.95 to 1.04 of the stand table, inside the builder's own 5 percent, from the stems with no model and from clumps that cross a small patch's edge. The table does not say which stems are thin and which thick.

**To fix before any level takes the understory:** stems only on ground the cliff rule would accept as a footing, a stem's own point off every blocked cell and outline with a margin of one cell, the cap from a circle, and enough clump seeds for the count so the share holds at every density. Then the three packages again and the verifier's script again. The switch stays off, so main's default table is not touched by any of this.

**For the Unreal step.** A whole build from each package in turn, `_u01`, `_u03`, `_u10`, on a level of its own, with the card watched (stop at 7,800 MiB) and the frame cost read at the eye pose each time. After the fixes below the table grows from 92,020 rows to 122,564, 183,933 and 399,260, so the build's time is the first thing to read. The queue is in [[rl realism look]].

**Not verified**
- Any cost or look in Unreal. No editor was started.
- Whether tall saplings on maple A (12.9 m, scaled down to 0.7) look right.
- The species check (`trees.species`) gave no result, as before.
- The stand table's stratum weights and the placement numbers, as above.

### 2026-12-08, the three faults fixed, packages made again

**What changed.** Forest ground for the understory now leaves out ground steeper than the cliff rule's footing limit (45 degrees) and a margin of one cell (`BLOCKED_MARGIN_M`, 1.0 m) round every blocked cell. The count's target follows the smaller forest ground, so nothing is crammed in. The height cap reads the highest canopy inside a 5 m disk, not an 11 m square. The check `trees.understory` now fails on a stem over 45 degrees (by the package's slope layer, at the cliff rule's own footprint function), on a stem whose own point is inside a building polygon, on a stem on or next to a blocked cell, and on a stem over the disk's cap. One new fault, `understory_stem_on_cliff`. The comment on the clump share (0.6) now says the gaps' room caps it. The fourth finding, clumps at the full count, is not fixed. The switch is still off, and the fixture's table with it off is the same to the byte.

**Checks seen to fail.** On the old module the four new tests fail: the forest ground is 1.392 ha where the margin gives 1.368, the slope argument does not exist, the control with no margin has stems inside the outline, and the cap at 7.07 m from a 40 m tree is 28 where the disk gives 4.2. The check's own test fails on a stem on a 60 degree cell, on a point inside an outline whose cell is free, on a cell beside a blocked one, and on a stem over the disk's cap. The new fault fails `trees.understory`. The new tests ran five times, green each time.

| scale | stems | per ha | forest ha before, after | no model | thin in clumps | over 45 deg | in a building | over the cap | process | validate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.1 | 30,544 | 86.9 | 363.9, 351.3 | 5.5% | 59.7% | 0 | 0 | 0 | 188 s | PASS, 58 checks |
| 0.3 | 91,913 | 261.6 | 363.9, 351.3 | 5.3% | 45.4% | 0 | 0 | 0 | 186 s | PASS, 58 checks |
| 1.0 | 307,240 | 874.5 | 363.9, 351.3 | 5.0% | 24.8% | 0 | 0 | 0 | 170 s | PASS, 58 checks |

The forest ground shrank 3.5 percent. The counts before the fix were 31,738, 95,514 and 318,608. Stems on a blocked cell: 0. The packages are `sites/hocking_hills_u01`, `_u03` and `_u10`, without `raw`.

**Not verified**
- Any cost or look in Unreal. No editor was started.
- The verifier's own script was not run again, the counts above are from the lane's own measure script.
- Clumps at the full count, still capped by the gaps' room.

**The orchestrator's check of the fix (2026-12-08), before the merge this time.** The verifier's own script, which the fixer never saw, on the full count package made again (`.runs/realism/understory_verify_fix.md`): the canopy rows are the same in every column, 0 stems on a blocked cell, 0 inside a building outline, 0 over the cap of a 5 m circle, spacing and species as before. By the package's own slope layer, stems on ground over 45 degrees go from 6,420 to 2, and both of those sit on a cell's edge where the table's rounding picks the neighbour. The script's count check fails as it should: it holds the old forest ground of 364 ha, and the fix takes 3.5 percent of it away, so 307,240 stems stand where 318,608 did, still 874.5 per hectare. Gate on the committed head `363e5ea`, bare: `PASS gate all (293.0s) - 1228 tests, 12 skipped, lint clean`, exit 0. Merged with the switch off. Main after the merge (`4edc9a0`): `PASS gate all (276.4s) - 1236 tests, 4 skipped, lint clean`.

**Left open.** The clumps at the full count: 24.8 percent of thin stems, where the rule asks 60. The gaps' room caps it, and it is recorded beside the number in the tuning file, not changed. Whether a real stand of this density is that scattered is for a frame and the owner's eyes.
