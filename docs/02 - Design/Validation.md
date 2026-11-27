---
updated: 2026-11-27
status: proposed on the night loop (D-015). every threshold is a starting value until it is measured. built so far: the registry, the report, rungs V1 and V2 ([[1c package]])
---
# Validation

How Site2Sim shows that a built site matches the real place, and how agent-built work is kept honest while it does. The research behind it is [[Validation Research]]. The code-level checks, L0 to L6, are in [[Architecture - Approaches]] under "The verification loop".

## Three words

| Word | Question | Here |
|---|---|---|
| Verification | Was it built right? | The gate, the kit, and levels L0 to L6 |
| Validation | Does it match the real place, for a stated use? | The ladder below |
| Acceptance | Does a person accept it for that use? | The owner, on the report and the frames |

Validation is always for a use. The same site can be fine to fly around in and not good enough to replay a real flight.

| Use | What must hold | Rungs that gate it |
|---|---|---|
| A place to fly | It builds, it is stable, nothing is grossly wrong | V1, V2 |
| Replaying a real flight | The ground and the tall obstacles are where they really are | V1, V2, V4, V6 |
| Images for testing or training perception | The view from a real pose looks like the real view | V5, and the asset terms flagged in D-008 |

## The ladder

Cheapest trust first. Each rung compares the build with something the build did not use.

| Rung | Compares | Against | Measure | Starting value | Needs Unreal |
|---|---|---|---|---|---|
| V1 terrain | package heights, open ground only | a second elevation source | bias, RMSE, and the horizontal shift that aligns the two best | bias within 2 m, RMSE under 5 m, shift under half a cell of the coarser source | no |
| V2 registration | the layers against each other, then a top-down render against the aerial image | independent layers that see the same thing: canopy height and the vegetation index, mapped streams and the terrain's low lines | offset in metres | under 1.5 cells of the coarser layer | the render only |
| V3 ground cover | the surface masks | points labelled by eye and kept away from the builder | overall accuracy, recall per class | 85% overall, 70% for each class over 5% of the area | no |
| V4 vegetation | the tree table and the placed trees | a canopy model gridded from lidar points | canopy cover share, median and 90th percentile height | cover within 5 points, median within 2 m, 90th within 3 m | for the placed trees |
| V5 image space | a render from a real camera pose | the real frame | keypoint offset in pixels, skyline error, inlier count | median offset under 10 px at 1080p, skyline within 1 degree | yes |
| V6 flight replay | the level under a real logged track | the log's own height above ground | the difference in height above ground, and frames with the camera under the terrain | median within 1 m, no frame under ground | yes |

What each rung can honestly claim:

- **V1 cannot measure the accuracy of 1 m lidar terrain.** No open source is more accurate than that input, and a checker has to be better than what it checks. A coarser, independent model only catches gross errors: a wrong vertical datum, feet read as metres, a flip, a shift. The true accuracy is inherited from the source's published figure, which the manifest records. Measuring it needs surveyed points.
- **V1 runs on open ground.** The free global model includes the treetops, so forest cells would show a false bias.
- **V4 is a real validation in the US.** The canopy map the build uses is a model's estimate from imagery, and lidar canopy is measured. They are independent.
- **V5 and V6 need a real flight over the built site.** The public example flights are not over the candidate sites. The owner's own flights are the real validation data, and they stay out of this public repo.
- **Under 30 matched keypoints is "no result", never zero error.** Renders and photos match badly on sky and grass. The same rule is built into every check: one that ran and could not measure reports "no result", which is not a pass, not a fail, and never gates.
- **V5 lights the render for the frame's own time.** The sun direction comes from the frame's UTC time and the site's position, with exposure fixed, so shadows fall the same way ([[Sun Sky and Weather]]). Colour is still not comparable: a real camera has its own tone curve and white balance.

## A check's life

1. **Proposed.** Written down with its measure and what it compares against.
2. **Measured.** It runs and prints a number. It cannot fail a build yet.
3. **Proven.** It went green on the true site and red on its injected fault (next section).
4. **Gating.** It fails the build. Its threshold is the measured value plus a margin, not a guess.

Rules that go with it:

- Tightening a threshold is free. Loosening one, or removing a check, needs the owner and a Decision Log entry.
- A check on data is deterministic. It is never run again to turn it green.
- A check on rendered frames may run up to 3 times. Every attempt is in the record, and a check that flips is shown as a warning, not hidden.
- The record keeps every run, so each report can say what changed since the last one.

## Proving the checks: injected faults

A check is trusted after one true PASS and one true FAIL. The FAIL comes from a list of the ways a georeferenced build really goes wrong. Each fault is injected into the golden fixture, and at least one check has to go red. A fault nothing catches is a missing check.

| Fault injected | The real mistake it stands for | Must be caught by |
|---|---|---|
| Heights shifted up by 5 m | A wrong vertical reference | V1 bias |
| The geoid offset left out | Ellipsoid heights taken as heights above sea level | V1 bias |
| Heights multiplied by 0.3048 | Feet read as metres | V1 RMSE |
| The landscape Z scale off by 10% | A wrong height encoding | L3 height read-back |
| The height image flipped north to south | A wrong flip on import | L3 orientation, V2 |
| One layer shifted by half a cell, then by 3 cells | Pixel-centre against pixel-corner, a wrong grid origin | V2 offset |
| The site rotated by 2 degrees | A wrong projection, or grid north taken as true north | V2 |
| Latitude and longitude swapped in the request | Axis order | the package validator, V1 |
| Two surface classes swapped | Masks written in the wrong order | V3, L3 layer weights by name |
| Half the trees removed | A scatter density bug | V4 cover |
| Tree heights doubled | A unit or scale error in the scatter | V4 heights |
| The camera's field of view off by 10 degrees | Wrong camera settings on replay | V5 |
| The sun set from local time taken as UTC | A time zone mistake | the sun position test, and a shadow's bearing in a frame |
| A track replayed from local metres on a sphere | The flat-earth shortcut, up to 7 m at 2.5 km | V6 |

The list grows the same way a test suite does: a real bug that got through becomes a new row.

## Keeping agent-built work honest

| Rule | Here | State |
|---|---|---|
| The builder never sees the acceptance data | Labelled points, real frames and reference numbers live in a folder outside every lane's worktree, read only by the verifier | planned. A worktree only hides it. A permission rule that blocks the read is the real fix |
| A script decides first, a model second | One PASS or FAIL line with an exit code. A model only judges what a script cannot, such as the look | built for the gate and the kit |
| Every "done" carries evidence | The command, its verdict line, the run record, and a frame for anything seen | built as the report format |
| A rule with no exceptions is a hook or a gate, not a sentence | The pre-push scan, CI, the one-Unreal mutex | built. The threshold rule above is still a sentence |
| The verifier is not the builder | The orchestrator reruns every gate on the committed head. A validation report is read by a fresh agent that gets the spec and the evidence, not the builder's conversation | half built |
| The checker is audited too | The fault list above, rerun whenever a check changes | planned |

## The report

One file per run, `validation/report.json`, and one page generated from it. No number appears on the page that is not in the file.

- **Header:** run id, date, commit, schema number, data versions, tool versions.
- **Each check:** id, the rule in words, measured value, threshold, unit, severity (error, warning, info), its stage in the life above, pass or fail, where (a tile or a pose), and the evidence file.
- **Summary:** counts per severity, one PASS or FAIL line, duration, what changed since the last run, and a "not verified" list.
- **Exit code 0** only when no gating check failed.
- **The page:** the verdict, the table of rungs with value against threshold, and for V5 a few pairs of real frame and render with the offset drawn on.

## What is generic (D-002)

Reusable in any Unreal project: the check registry with the four stages, the report schema and the page generator, the fault runner, frames from fixed poses with image comparison, and the run records. Site2Sim's own part is the six rungs and the fault list.

## What a person still judges

- Whether it looks and feels like the place. One flight through it per release.
- Which error is acceptable for which use.
- Whether the reference data deserves trust: the age of the lidar, the classes of a land cover map.
- Any check an agent proposes to loosen or drop.

## Build order

| With stage | Built |
|---|---|
| 1, data in hand | The report format, the check registry, V1, V2 between layers, V3, and their faults. All without Unreal. Built on 2026-11-27 except V3, which waits for labelled points. Nothing from the ladder gates yet |
| 2, base world | The L3 read-back, V2 on a top-down render, frames from poses |
| 3, living world | V4, then V5 once real frames of a built site exist |
| F, fly (parked, D-016) | V6 |
