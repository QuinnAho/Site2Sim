---
updated: 2026-12-08
---
# Tree Lean and Trunk Offset

This note records what was read and a number experiment on the site's tree table. Nothing here was built or run in Unreal.

**Answer.** A lean on every tree would fix both gaps at once, in numbers. With a lean drawn from a lognormal of median 4.0 degrees and a random direction, the trunk bases go from R 1.58 and CV 0.247 to R 1.30 and CV 0.347 (detected trees' own spacing: R 1.30, CV 0.356). The mean move is 1.5 m. No crown moves and no tree is added. Two things stop it today. The Unreal step and the judge draw a lean only for rows tagged `n1_moved`, and the cliff-rule check rejects any trunk off its crown top without that tag. Both need a small change. No published study gives a lean distribution for closed temperate broadleaf forest as shares over 5 and 10 degrees. The numbers below come from the nearest sourced values, and each is marked read or summary.

## 1. What the repo has

- **Columns.** `trunk_x_cm, trunk_y_cm, trunk_base_z_cm, lean_deg, lean_toward_deg, rule` are written at `pipeline/src/site2sim/process/trees.py:40` and `:273`. `rule` is empty, `n1_moved` or `n1_unmoved` (`nature_cliffs.py:31`).
- **Which point is which.** `east, north` (the table's `x_cm, y_cm`) is the crown spot, where the crown top stands and where the canopy shows it. `trunk_east, trunk_north` is the base (`nature_cliffs.py:38-41`). The trunk moves, the crown does not (`:157` moves a filled tree whole, a detected tree keeps its top).
- **Sign.** `lean_of` (`nature_cliffs.py:69-76`) takes lean = atan(move / height), with the move the distance trunk to crown top. `lean_toward_deg` is the compass bearing from trunk to crown top, 0 north, 90 east. So the crown leans toward the bearing and the base sits on the opposite side of the crown spot. The experiment uses the same sign: base = crown spot minus move times the lean direction.
- **Caps.** `LEAN_MAX_DEG = 25` (`nature_tuning.py:18`). The reach of a detected tree is the smaller of its crown radius and height times tan(25 degrees) (`nature_cliffs.py:129`). Trunks keep `MIN_SPACING_M = 2.0` from every other trunk (`tree_tuning.py:19`, used at `nature_cliffs.py:126`).
- **Check.** `validate/tree_checks.py:432-451` demands lean equals atan(move / height) within 0.01 degrees. It also fails a filled tree that leans (`:436`), a trunk off its crown top with no `n1_moved` mark (`:445-447`), and any two trunks under 2.0 m (`:450`). A lean on every tree trips the last three unless they are changed.
- **Unreal step.** `tree_rules.place_of` (`ue/Plugins/Site2SimBuild/Content/Python/site2sim_build/tree_rules.py:113-125`) uses the trunk and lean columns only when `row.get("rule") == MOVED` (`:119`). Every other row is placed at its crown spot, upright. The tilt maths are proved ([[n1u nature lean]], recipe `tree_rules.py:99-106`).
- **Judge.** `tools/site2sim-ue/trees_judge.py:73-77` (`moved`) and `:89-92` (`want_lean`) do the same: a lean is wanted only on `n1_moved` rows.

**Is a lean on every tree drawn today with no engine change? No.** A row with a lean and no `n1_moved` tag builds upright at its crown spot. The fix is small. Either tag the new rows with a second rule value that `place_of` and `moved` also accept, or let `place_of` use any row whose `lean_deg` is above 0 and whose trunk columns are filled. The tilt itself needs no new work.

Existing research to read first: [[Tree Form Rules]] T8 says forest trees lean to the light, so a one-sided crown can be natural (line 120). [[Forest Structure Rules]] has no lean numbers. Lane notes: [[n1 nature cliffs]], [[n1u nature lean]].

## 2. Published numbers

The table at the end marks each as read or summary. Short version:

- **Offset of crown from base (read, Getzin and Wiegand 2007).** Two deciduous stands in central Germany on 8 to 10 degree slopes. Crown vector is the horizontal distance from stem base to the centroid of the projected crown. Means 1.18 m and 0.93 m, largest 3.05 m and 3.29 m. Combined coniferous trees: 0.59 m, deciduous 1.06 m, a significant difference (the table text is garbled in extraction, so the combined values are less sure). Crown centres in the deciduous stands were random in pattern.
- **Direction (read, same paper).** In both deciduous plots the crown vectors were not uniform (Rayleigh Z 8.4 and 15.0, both p under 0.001) and pointed significantly downslope. They did not point toward the sun. The paper also says the asymmetric growth of focal trees did not depend directly on neighbour density or on where the nearest neighbours stood (that passage is only partly legible).
- **Beech offset (summary).** Old-growth European beech: mean crown displacement from the stem base 1.95 m, 0.37 of crown radius. Dominant trees have the largest absolute displacement, suppressed ones the largest relative one. Trees place crowns away from local neighbours.
- **Lean angle (summary only).** Beech mean stem tilt 6.14 degrees from a 2020 airborne laser paper, with a very small spread value that looks like a standard error. A terrestrial scan study on landslide-prone slopes in Austria gives a mean of 8.2 degrees. A terrestrial scan method paper says lean above about 2 degrees changes stem volume estimates. None of these gives the share over 5 or 10 degrees.
- **Lean direction (summary).** Airborne scan of stem inclination: beech and oak lean with the site aspect (light on a tilted slope), spruce leans leeward. Mean direction 171.7 degrees with a circular SD of 94.2 degrees at that site, so a wide spread.
- **Lean is plastic (read, abstract).** Noyer and others 2019: terrestrial scans of beech poles, most suppressed poles keep a constant lean, thinning makes them upright. No degrees in the abstract.
- **Canopy, edge and slope trees.** Only the crown-displacement papers split by dominance and slope (above). No source separates lean angle for edge trees. The Forest Research stem straightness note (read) names terrestrial lidar as a way to measure lean, with no values.

## 3. Number experiment

**Setup.** The real table, 92,020 trees (15,620 detected, 888 cliff-moved). Base before: today's trunk columns. Cliff-moved trees keep their cliff trunk. Every other tree gets a seeded lean (lognormal, sigma 0.6, capped at 25 degrees) and a direction. The base moves by height times tan(lean), capped at the tree's crown radius. R uses the canopy area 368.23 ha. The seed is 20261208.

| What | Median / mean lean (deg) | Over 5 / over 10 deg | Direction | R | NN mean (m) | CV | Pairs under 2.0 m | Pairs under 1.0 m | Mean move (m) |
|---|---|---|---|---|---|---|---|---|---|
| Today, bases | 0 | 0 | none | 1.578 | 4.99 | 0.247 | 2630 | 0 | 0 |
| Crown spots | n/a | n/a | n/a | 1.580 | 5.00 | 0.246 | 2613 | 0 | n/a |
| Low | 1.7 / 2.0 | 3.7% / 0.2% | uniform | 1.470 | 4.65 | 0.270 | 2084 | 49 | 0.69 |
| Low | 1.7 / 2.0 | 3.7% / 0.2% | away from nearest crown, 40 deg noise | 1.331 | 4.21 | 0.317 | 4013 | 311 | 0.69 |
| Middle | 3.3 / 4.0 | 24.4% / 3.4% | uniform | 1.342 | 4.24 | 0.329 | 3612 | 318 | 1.30 |
| Middle | 3.3 / 4.0 | 24.4% / 3.4% | away | 1.143 | 3.62 | 0.408 | 7828 | 1392 | 1.30 |
| High | 5.1 / 6.1 | 51.4% / 13.2% | uniform | 1.236 | 3.91 | 0.390 | 5965 | 883 | 1.84 |
| High | 5.1 / 6.1 | 51.4% / 13.2% | away | 1.015 | 3.21 | 0.484 | 12444 | 2828 | 1.84 |
| Median 4.0 | 4.0 / 4.8 | 35.5% / 6.5% | uniform | 1.295 | 4.10 | 0.355 | 4539 | 504 | 1.53 |
| Median 4.0, with a 1.0 m floor | 4.0 / 4.8 | about 35% / 6% | uniform | 1.300 | 4.11 | 0.347 | 4287 | 0 | 1.52 |

Pair counts are counts of trunk pairs at 2.0 m or less and under 1.0 m, over the whole table. "Share of pairs" is not meaningful at 92,020 trees, so counts are given. The "away" rule leans each crown away from its nearest neighbour's crown spot, so the base moves toward that neighbour. The low, middle and high rows are the three asked for. The median 4.0 rows are an extra run found by interpolating between middle and high. The floor rows halve the move of any base within 1.0 m of another, up to 6 passes (3 were needed).

**Reading it.**
- Uniform direction is nearest to the detected trees' own spacing (R 1.30, CV 0.356). Median 4.0 uniform gives R 1.295 and CV 0.355.
- The away rule over-clumps. It gives lower R and higher CV at the same lean, and 15 pairs per 1000 trees under 1 m in the middle row. A real stand does place crowns away from neighbours (summary), but with the base moved toward that neighbour it makes bases collide. If a builder wants it, it needs a floor and a smaller lean.
- The mean move of 1.3 to 1.5 m sits in the range of the sourced crown offsets (0.93 to 1.95 m). The cap at the crown radius hits 6% of trees at the middle setting, 11% at median 4.0 and 20% at the high setting, so it matters.
- Why it works: the move is up to 1.5 m on a 5 m spacing, which is enough to break the lattice, and the lean is small to the eye.
- The detected-only spacing could not be redone from this table alone (the table has no separate detected area), so the comparison is on all trees against the brief's detected R and CV. It is a rough match, not a like for like one.
- Slope-biased direction (downslope, the one direction effect read in a paper) was skipped as asked, since it needs the terrain.

## 4. Recommended rule

A builder rule behind a switch that is off by default, in `tree_tuning` or `nature_tuning` data:

1. **Draw.** For every tree without `n1_moved`, from its own seeded stream (so no other draw moves): lean = lognormal, median 4.0 degrees, sigma 0.6, capped at 25 degrees (the existing `LEAN_MAX_DEG`). Direction uniform on 0 to 360 degrees.
2. **Move.** Base = crown spot minus move times the lean direction, move = height times tan(lean), capped at the tree's crown radius. The crown spot stays as it is. Lean is then atan(move / height), recomputed after the caps.
3. **Floor.** No two bases closer than 1.0 m (trunk radius 0.4 m times scale, so 0.8 m touching). Halve the moves of offenders, up to 6 passes, then drop the tree's lean to 0 if still close.
4. **Blocked ground.** A base must land on a free, unblocked cell, and on ground with a footprint slope at or under `STABLE_SLOPE_MAX_DEG`. If not, shrink the move or keep the tree upright. A base that stood under its crown top on legal ground may not move onto water, a ribbon or a building.
5. **Direction later.** A downslope tilt (read, Getzin and Wiegand) is a better direction rule than uniform once the terrain is in the call. Keep it a separate module.

**What to check** (the existing check module, with the changes below): every crown spot equals the rules-off table's spot, no base on a blocked cell, the base floor, lean equals atan(move / height) within 0.01 degrees, lean at most 25 degrees, the move at most the crown radius, and a count of leaning trees against the manifest. One true PASS and one true FAIL for each new check.

**Files it would touch.**
- New rule module in `pipeline/src/site2sim/process/` (one file, swappable), with its numbers in a tuning file.
- `trees.py` (call it after the cliff rules, write the columns, add a new `rule` value such as `lean_all`).
- `nature_cliffs.py` `RULES` tuple, only to add the value.
- `validate/tree_checks.py` lines 436, 445-451: allow lean on the new rule, a floor of 1.0 m for it, keep 2.0 m between non-leaning trunks.
- `tree_rules.py:119` and `trees_judge.py:73-77`: accept the new rule value (or any row with `lean_deg` above 0 and trunk columns).
- Tests: the cliff rule's tests, the kit's `test_tree_lean_rule.py`, and a new test for the draw.
- No Unreal change except the one line in `place_of`. The level still has to be rebuilt and looked at by the owner before merge, since lean is seen.

**Why this and not another.** Uniform at median 4.0 matches the target numbers with the fewest near pairs. The low setting leaves R at 1.47, the high setting overshoots to R 1.24 with 883 pairs under 1 m. The alternatives are a lean that follows the downslope direction, a crown-pushed (away) lean, or a PVE-grown bent trunk (named in [[n1u nature lean]] seams). The industry way for a lean and a trunk offset in tree generators is a small random tilt per tree and a ground-fixed base, which is what this does.

## Sources

| What | Value | Source | Read or summary |
|---|---|---|---|
| Crown vector (base to crown centroid), deciduous stands | mean 1.18 m and 0.93 m, max 3.05 m and 3.29 m | Getzin and Wiegand 2007, Forest Ecology and Management 242:165-174, doi 10.1016/j.foreco.2007.01.009 | read (full text, tables partly garbled) |
| Direction of the crown vector | significantly downslope in both deciduous plots, not toward the sun | same | read |
| Beech crown displacement | mean 1.95 m, 0.37 of crown radius | Crown plasticity and neighborhood interactions of European beech in an old-growth forest, European Journal of Forest Research, doi 10.1007/s10342-011-0552-y (authors not checked) | summary (page behind a login) |
| Dominance and neighbours | dominants larger absolute offset, crowns placed away from neighbours | Seidel and others, Crown plasticity in mixed forests, Forest Ecology and Management 2011 | summary |
| Beech stem tilt | mean 6.14 degrees | ALS as Tool to Study Preferred Stem Inclination Directions, Remote Sensing 12(22):3744, doi 10.3390/rs12223744 | summary (site refused the fetch) |
| Lean direction | beech and oak with site aspect, spruce leeward, mean 171.7 deg, SD 94.2 deg | same | summary |
| Stem inclination on landslide-prone slopes | mean 8.2 degrees | Tree Stem Shapes Derived from TLS Data as an Indicator for Shallow Landslides (Vorarlberg, Austria) | summary |
| Lean over about 2 degrees matters for volume | threshold 2 degrees | Thies and others 2006, 3-D reconstruction of stems from laser scanning of standing trees | summary |
| Beech pole lean is plastic | no degrees given | Noyer and others 2019, American Journal of Botany, doi 10.1002/ajb2.1228 | read (abstract) |
| Lean can be measured by terrestrial lidar | no values | Forest Research, Assessing the stem straightness of trees, 2017 | read (no lean numbers in it) |
| Repo code and checks | see section 1 | file:line as listed | read |

## Not verified

- No published distribution of lean angle (median, share over 5 and over 10 degrees) for closed temperate broadleaf forest was found. The low, middle and high distributions are chosen to bracket the sourced means (about 2, 4 and 6 degrees), not taken from a table. The lognormal shape and sigma 0.6 are a guess.
- The 6.14 and 8.2 degree means, the 1.95 m and 0.37 beech offsets and the direction findings other than Getzin and Wiegand were seen only in search summaries. The 6.14 degree value may be a standard error, and its tilt definition is unknown.
- The crown vector is base to crown centroid, not to the crown top, and it is not stem lean. Mapping it to a lean angle assumes the top is displaced about as far as the centroid.
- Whether lean angle of canopy, edge and slope trees differs was not found for any source.
- The plot-to-slope mapping in Getzin and Wiegand's tables is partly garbled in the extracted text.
- The experiment ran on a worktree copy of the table (92,020 rows); no pipeline run, no Unreal level, nothing seen. Whether a 1.5 m base move and 4 degree tilts look right is for the owner's eyes.
- Detected-only spacing could not be recomputed from the table alone.
