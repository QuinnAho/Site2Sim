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

Written as each part lands.
