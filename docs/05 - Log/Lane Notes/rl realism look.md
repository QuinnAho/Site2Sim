---
updated: 2026-12-29
---
# Lane rl: the realism look

What the level still lacks beside a real forest, found by measure and by eye, then fixed in order of size.

## The ask

The owner flew the leaf level on 2026-12-08 and said it still lacks some realism, and asked to find out what it is. Then carry on with the plan. It was said before a night run, with leave to take assumptions when the work runs out (D-073).

## Branch

`geometry-ground` in `.wt/gg`, brought up to main on 2026-12-08. The fixes continue lane [[gg geometry ground]]'s block 3, so they share its branch, its package (`.wt/gg/sites/hocking_hills`) and its level, `/Game/Sites/hocking_hills_leaf/hocking_hills_leaf`. Unreal runs go from the main checkout on a local integration branch ([[Known]]).

## What exists (2026-12-08)

- The leaf level at its defaults, and its frames: `.wt/gg/.runs/gg/block3b/frames/leaf_eye__fix2.png` and `leaf_up10__fix2.png`.
- A judge that tells geometry from a flat material, a colour mix measure and a black check ([[gg geometry ground]]). None of them compares a frame with a real photo.
- Research on structure: [[Forest Structure Rules]], [[Understory from Inventory]], [[Leaf Litter Albedo]].
- A cure for dark surfaces and exposure that is built and off, since canopy shade went black with trees in ([[Board]]).

## The orchestrator's first look, before any measure

Seen in the two frames above and in `.runs/tc-level/cmp_forest_above_120m.png`. These are guesses to test, not findings.

1. **Light.** Shade is close to black and sunlit ground is pale. A real forest interior is lit by the sky and by light through the leaves, and a camera exposes for the shade.
2. **Too much sun on the floor.** Large sunlit patches reach the ground. Under a closed canopy the sun arrives as small flecks.
3. **Past the leaf tile the ground reads as sand.** The flat surface takes over at about 15 m, pale and pebbly.
4. **Green leaves lie on the floor.** In summer the floor is last autumn's brown litter.
5. **Bare poles.** Straight trunks at even spacing, one species, no root flare, nothing between the floor and the crowns: no shrubs, saplings or low branches.
6. **No air.** Far trunks are as crisp and dark as near ones. No haze, no shafts.
7. **From above** the canopy is dark olive with black gaps where a real one is bright and soft.

## Scope

1. **The reference.** 12 to 16 real photos with a free license, in `.runs/realism/ref/` with `sources.json` (not in git), and the numbers a forest of this kind is known by: [[Forest Realism Reference]].
2. **The facts.** What the build sets today for light, trees, ground and terrain, with file and line: `.runs/realism/facts.md` (not in git).
3. **The realism read.** A pure Python measure of a frame beside photos of the same view: how much is black or clipped, the stops between shade and sun, the share of sunlit floor, green at trunk height, the floor's colour, and how the darkest tones lift with distance. Per view it gives the photos' band, the frame's value and a ranked list of gaps. It is a crude judge: it sees tone and colour, not shape.
4. **The diagnosis.** The gaps in order, each with its cause in the build, its fix, the lane that owns the fix and whether that has a go. Written here and in the night's report.
5. **Fix passes** on the leaf level, one step alone and a frame each, read before and after. Every value is a tuning name, off or unchanged in the default build.
6. **The report**, with the frames to open.

## Checks

- `python tools/gate.py`, bare, in the worktree.
- The read's test file runs five times before it counts, and each check is seen to pass and to fail.
- A fix is proven by a frame at a held exposure and by the read's numbers, before and after.

## Not in this lane

- Anything on in the default build.
- Moving measured data: heights, tree places, sizes (D-022).
- The photos as textures. They are a reference to measure against, never a material (D-022).

## Seams

- A measure is one function in the read, and a view's band is data from the photo set. More photos is more rows in `sources.json`.
- A fix is a tuning name or a step file. Dropping one is one edit.

## Stop

- The pool under 2 GB, the card over 7,800 MiB, the same proof failing three times.
- An Unreal process this lane did not start: wait, check every 3 minutes, and do the work that needs no Unreal meanwhile.

## Run

### The reference, the facts and the read (2026-12-08)

- **The reference:** [[Forest Realism Reference]]. 16 free photos: 6 forest interiors at eye height, 3 of the floor, 2 of the gorge, 3 low obliques, 2 straight down. Weak spots: most interiors are one Ohio state forest in May, when the herb layer peaks, and the aerials are a farm woodlot.
- **The facts:** `.runs/realism/facts.md`, read from the code and the package, nothing run in Unreal.
- **The read:** `tools/site2sim-ue/probes/rl_read.py`, 15 numbers per image, a band per view from the photos, and each frame's gaps ranked. 19 tests. Gate on the branch head, run by the orchestrator: `PASS gate all (252.5s) - 1156 tests, 12 skipped, lint clean`, exit 0. On main as `1294447`.
- **The first run:** `.runs/realism/read0/`: `read.md` and one contact sheet per view. From `pipeline/`: `uv run --locked python ../tools/site2sim-ue/probes/rl_read.py --ref <ref folder> --frame <png>=interior_eye --out <folder>`.

### The diagnosis (2026-12-08)

The leaf level's eye frame (`leaf_eye__fix2.png`) beside six real interiors. A gap is the distance from the photos' median in units of their spread.

| Measure | The frame | The photos, median (min to max) | Gap |
|---|---|---|---|
| Green at trunk height | 0.057 | 0.819 (0.441 to 0.936) | -14.1 |
| Pure black | 0.407 | 0.001 (0.000 to 0.007) | +8.1 |
| Green on the floor | 0.087 | 0.697 (0.175 to 0.760) | -5.0 |
| Stops from dark to bright | 11.96 | 4.52 (3.84 to 6.46) | +4.7 |
| Green in the top band | 0.029 | 0.807 (0.461 to 0.882) | -3.7 |
| Stops between shade and sun on the ground | 3.43 | 2.30 (1.36 to 2.83) | +1.7 |

From 10 m up (`leaf_up10__fix2.png`, three photos only): green in the lower band 0.024 against 0.685, pure black 0.369 against 0.011, and brown ground 0.417 against 0.070.

The gaps, in order, each with its cause in the build:

1. **Nothing grows between the floor and the crowns.** The tree table holds canopy trees only: the lowest is 3 m and few are under 8 m. There are no saplings, shrubs or low branches. A real stand of this kind has about 2,265 saplings per hectare against 378 trees, six thin stems per thick one, and the view closes at 40 to 60 m. This is the largest gap by far. The fix is an understory layer. It was a waiting item ("the trees under the canopy") and is taken as a trial (D-073).
2. **The light.** The level holds one manual exposure, EV100 12.5, set for open ground (`step_light.py:73-94`). Under a closed canopy the light is about 5 percent of open sky, so the shade falls to black, where a camera would meter the shade and let the sun patches clip. A trap made it worse on this level: `LIGHT_PRESET` is worked out when the tuning file loads (`tuning.py:71-72`), so the brightened ground of `GROUND_ALBEDO_CALIBRATE` came without its exposure, and sunlit ground reads pale. The fix is a camera-like exposure mode with local exposure, behind tuning names.
3. **The floor is not green.** The herb layer's groups (ferns and forbs by cover map) are built and not drawn: `SCATTER_PLANTS` is off and only the lawn, rough grass and leaf litter groups are in `GRASS_GROUPS`. The photos are from May, when herbs peak. A midsummer floor shows more litter than they do.
4. **The leaves on the floor are yellow green.** The floor's hue reads 69 degrees near the camera, and the pull toward brown starts only at 8 m. A summer floor is last autumn's litter, dark brown and broken. The fix is the pull from 0 m, a tuning value.
5. **Too much direct sun reaches the floor.** By eye, and not yet by number: the read's sun share cannot tell a sun patch from light shade. With a leaf area index near 4.9 the direct beam should reach 1 to 7 percent of the floor, in dim patches about a metre across. A count of ground points that see the sun would measure it. The understory will take part of it.
6. **The trees stand too evenly, all upright and all one build.** Nearest neighbour spacing has a coefficient of variation of 0.246 with a hard floor at 2.0 m, 83 percent of the trees are filled in, trunk width follows height, and all but 888 stand at 0 degrees.
7. **Not seen by the read:** root flare, fallen logs in many states, glowing backlit leaves. Haze is not a gap inside the forest: air takes under 4 percent of contrast within 300 m.

What the read cannot settle: the eye pose looks down at the floor and the photos look level, so the top band compares crowns with ground. The next frames use level poses.

### The second read, which reorders the gaps (2026-12-08)

The first set leaned on one forest in May, in moist coves, when the herb layer peaks. A second pass added four July interiors from the site's own park (hemlock and mixed stands on slopes and benches), three summer overlooks, and ten crops of the site's own aerial image (0.30 m, late May 2023, public domain) as the straight-down reference. 33 files now. Outputs: `.runs/realism/read1/` and `read1_summer/`.

The same eye frame against the four July interiors alone:

| Measure | The frame | July photos, median (min to max) | Gap |
|---|---|---|---|
| Pure black | 0.407 | 0.012 (0.002 to 0.064) | +7.9 |
| Saturation of the ground | 0.518 | 0.242 (0.161 to 0.273) | +5.5 |
| Stops from dark to bright | 11.96 | 6.67 (5.61 to 8.05) | +2.9 |
| Neutral tones on the ground | 0.001 | 0.206 (0.163 to 0.423) | -2.9 |
| Green at trunk height | 0.057 | 0.355 (0.189 to 0.530) | -1.5 |
| Green on the floor | 0.087 | 0.076 (0.010 to 0.110) | +0.2 |

**So the order is corrected.** The orchestrator's first reading put the understory first on the May photos. Against the site's own summer photos:

1. **The light is the first gap in every set** (pure black +7.9 to +8.1).
2. **The ground's colour is second.** The level's floor is saturated yellow green with no neutral tones. The real floor is grey brown: old litter, needles, wet soil, roots and rock.
3. **Green at trunk height is third.** It is still under every photo of both sets, but by 1.5 spreads against July, not 14. The floor's own green is no gap at all in July: the green herb carpet belongs to moist coves in spring, not to these stands in summer.
4. **Seen in every July photo and not measured:** fallen logs and branches with moss, root flare with surface roots, rock, dead lower branches on the trunks, and sky through the crowns.

Both kinds of stand are on the site, so the herb layer and the understory stay as layers that read the site's data (forest group, wetness, canopy), not one recipe everywhere. They move behind the light and the ground colour in the order of the fixes.

From straight above, the eight closed forest crops of the real aerial image read pure black 0.000 and 1.5 stops from dark to bright (1.2 to 2.9), with a ground saturation of 0.22. The aerial camera's green sits at a hue of 175, outside the read's green window, so its green shares are not usable. A level frame from above is held against the black share, the stops and the saturation.

Weak spots that remain: the July interiors are one photographer on one day, mostly hemlock stands, where the site is mostly oak and hickory. No free drone shot from inside or just over a continuous oak canopy was found.

### The light fix, Python side (2026-12-08)

Built with no Unreal, since an editor the lane did not start held the slot. On main as `591ea05`. Gate on the branch head, run by the orchestrator: `PASS gate all (255.1s) - 1149 tests, 15 skipped, lint clean`, exit 0.

- **The trap is closed.** `tuning_override.derive` works out the names that follow other names after `--tuning` is applied: `LIGHT_PRESET`, `DEBUG_EMISSIVE` and `SUN_ROTATION_DEG`. A value given for one of them wins. So `GROUND_ALBEDO_CALIBRATE` by `--tuning` now brings its exposure (EV100 15) with it in the manual mode.
- **Exposure is a set of tuning names**, with defaults that give exactly the volume of before (a test pins it):

| Name | Default | The alternative |
|---|---|---|
| `EXPOSURE_MODE` | `"manual"` | `"auto"`, the histogram method, like a camera's meter |
| `EXPOSURE_AUTO_MIN_EV100`, `EXPOSURE_AUTO_MAX_EV100` | 7.0, 15.0 | 15 is the sunny 16 rule for open sunlit ground, 7 is deep shade on an overcast day. A sunlit day's forest floor meters near 9.5 to 10 |
| `EXPOSURE_AUTO_COMPENSATION` | 0.0 | stops over or under the meter |
| `EXPOSURE_AUTO_SPEED_UP`, `EXPOSURE_AUTO_SPEED_DOWN` | 3.0, 1.0 | the engine's own |
| `LOCAL_EXPOSURE_HIGHLIGHT_CONTRAST`, `LOCAL_EXPOSURE_SHADOW_CONTRAST` | 1.0, 1.0 (off) | 0.8 each for the trial |
| `LOCAL_EXPOSURE_METHOD` | `"bilateral"` | `"fusion"` |
| `BLOOM_INTENSITY` | 0.0 | 0.675, the engine's default |
| `SUN_PITCH_DEG`, `SUN_YAW_DEG` | -35.0, 45.0 | any sun |

- The pure rule is `light_rules.exposure_settings`, and `step_light` only applies its result. Read in the engine source: the auto range is in EV100 under this project's settings, so no config changes.
- The frames verb takes `--ev100`, a held exposure for a frame that is measured. Without it a frame takes the level's own.
- The light step is safe to run alone: the runner clears a step's tagged actors before each run (a test pins it).

Not run: everything in Unreal. The enum names, the dict applied to the volume, the light step alone on a built level, and a frame under auto exposure.

### The herb layer by the grass route, Python side (2026-12-08)

On main as `77a0039`. Gate on the branch head, run by the orchestrator: `PASS gate all (282.0s) - 1181 tests, 15 skipped, lint clean`, exit 0.

- The package already holds the herb layer: the fern group covers 59 percent of the site (lady fern 0.4 and glade fern 0.3 per m2), the forb group 19 percent, moss 33 percent. The forbs and moss were not in the drawn list, and the ferns went only to the one stored 256 m patch.
- `GRASS_GROUPS` now takes any cover group's name, whatever its route in the package. Its enabled static classes are drawn as grass varieties over the whole site with the class row's density, scale and cull (a class of 0.4 per m2 gives 40 per 100 m2). Megaplant classes are skipped and counted, since the grass system takes static meshes only. With the plant branch on as well, a group drawn as grass is not stored, so nothing is drawn twice. The default list is unchanged.
- `check` takes `--tuning`, and its light judge follows the exposure mode.
- The build's tuning for it: `"GRASS_GROUPS": ["lawn", "rough_grass", "floor_forb", "moss", "floor_fern"]` beside `SCATTER_GRASS` and `GRASS_LEAF_LITTER`.

Not run: everything in Unreal. Ferns as grass varieties, their cost at 100 to 200 m of cull, and the read back of an auto exposure volume.

### The spacing of the filled trees: stopped, with a finding (2026-12-08)

Measured on the site's tree table, with R the Clark and Evans index (1.0 is random, 2.15 a perfect lattice) and CV the spread of nearest neighbour distance over its mean:

| Trees | Count | R | CV |
|---|---|---|---|
| All | 92,020 | 1.58 | 0.246 |
| Detected from the canopy | 15,620 | 1.30 | 0.356 |
| Filled in | 76,400 | 1.46 | 0.259 |

44 percent of all trees have their nearest neighbour between 5 and 6 m. The filled trees are the leftover canopy's tops (`tree_crowns.gap_tops`), found with no randomness.

A builder tried a seeded jitter on the gap window, on a 600 m crop and on the whole site: R moved from 1.515 to 1.50 at best. **The window is not the cause.** Each new top lands just outside its neighbours' capped crowns, and the cap is 0.25 of the height, so the lattice is set by the crown cap. A random cap per top did lower R (1.35 at a spread of 0.6), only by packing in 72 percent more trees. The builder stopped on its brief's rule and nothing was committed. Its script and runs are left in `.wt/sp` (not in git).

What is left to try, not started: a random cap that keeps the mean crown area, so the count holds. The root fix is real tree tops from lidar, which is a waiting item. The understory should break the plantation look more than either, since thin stems in clumps fill the space between the trunks.

### The read's own fixes: built 2026-12-08, merged 2026-12-29

The second read showed three weaknesses in the measure, and a builder fixed them on `geometry-ground` (`4dcee4e`, pushed):

- **Hue is a circle.** The band over the photos and the gap treated hue as a number line, so one reddish litter photo gave a band of 7 to 359 degrees. Now the centre, the spread, the gap and "outside" are all worked on the circle.
- **Each view ranks what it can judge.** Straight down drops the green shares, the ground's hue and the lift of the darks, since the aerial camera's green sits at 175 degrees and there is no depth. The sun share is ranked only where the ground really splits in two (a split of 0.8 or more in the frame and in half the photos). The eye frame reads 0.64, so it was never a sun measure there. What is not ranked is still printed.
- **A measure of sun patches**, `fleck_share`, for a new view, `floor_down`: a frame looking straight down at the floor from a few metres at a held exposure. It is the share of pixels 2 stops over the median.

With it the eye frame's order holds: pure black +8.1, the ground's saturation +3.5, the stops +3.3, neutral ground -2.4, green in the top band -2.0, green at trunk height -1.5 (ten photos). Outputs: `.runs/realism/read2/` and `read2_summer/`.

**Merged on 2026-12-29.** The orchestrator's gate was stopped for low memory on the night it was built. Run again, bare, on the branch brought up to main: `PASS gate all (152.3s) - 1233 tests, 15 skipped, lint clean` on `f59ad43`, exit 0. The orchestrator read the diff first and took out one table nothing used. The read's 27 tests ran five times.

### The Unreal queue: written, not run (2026-12-08)

Nothing below has run. An editor the lane did not start held the one Unreal slot through the night. From the repo root, in Git Bash with `MSYS_NO_PATHCONV=1`, with no editor open, the card read first (`nvidia-smi`, stop at 7,800 MiB) and the pool over 2 GB. `<package>` is the absolute path of `.wt/gg/sites/hocking_hills`.

1. **Poses: made, not yet flown.** `.runs/realism/poses_real.json`, 13 poses picked by rule with a seed from the package's canopy, slope, trunks and blocked cells (`make_poses.py` beside it). The two of block 3. Four at eye height looking level under closed canopy, as the photos do (the old eye pose looks down): two on gentle ground and two on slopes of 15 to 25 degrees, two of them looking along an axis from between two lines of trunks, which is where the whole-metre lanes should show. The same four spots straight down from 4 m (view `floor_down`, for the sun patches). One oblique from 60 m. Two straight down from 228 m, which sees 250 m like the site's aerial crops. Each pose names its view for the read. Whether a spot sits inside a crown is only known from its first frame.
2. **The before frames** on the leaf level as it is, at the new poses: `python tools/site2sim-ue/s2sue.py frames <package> --level /Game/Sites/hocking_hills_leaf/hocking_hills_leaf --poses <poses.json> --out <absolute folder> --suffix __before --grass-wait-sec 120`.
3. **A level of its own with the light and the floor's colour:** `python tools/site2sim-ue/s2sue.py build <package> --level /Game/Sites/hocking_hills_real/hocking_hills_real --tuning '{"SCATTER_GRASS": true, "GRASS_LEAF_LITTER": true, "GROUND_ALBEDO_CALIBRATE": true, "EXPOSURE_MODE": "auto", "LOCAL_EXPOSURE_HIGHLIGHT_CONTRAST": 0.8, "LOCAL_EXPOSURE_SHADOW_CONTRAST": 0.8, "BLOOM_INTENSITY": 0.675, "LEAF_PULL_NEAR_M": 0.0, "LEAF_PULL_FAR_M": 2.0}'`. About 410 s by the leaf level's build. Then its `check` with the same `--tuning`.
   **What to expect of the pull, read on the fixture's old frames** (`.runs/realism/read_fixture_pull/read.md`): the pull moves a leaf's hue to the surface's and will not by itself bring the saturation down. In base colour the floor reads 0.46 with no pull and 0.37 at a share of 0.5. Lit, in open sun, it reads 0.64 pulled or not. The surface the leaves are pulled toward has a mean base colour of saturation 0.32, the leaves 0.42, and the photos' floor reads 0.24. So if the first frame's floor is still over about 0.35, the next levers are, one build and one frame each: the per-layer saturation scale that exists and has never run in Unreal (`GROUND_LAYER_CALIBRATE` with a `forest_floor` row in `LAYER_CALIBRATION`, the `grass` row kept), then the pull's own target colour (`pull.unit` in `gg_tile.json`). A real floor under a canopy is also lit mostly by the sky and by light through leaves, not by the warm sun, so read the floor's saturation again once the understory and the light are in before cutting the colour hard.
4. **The after frames** on that level at the same poses, once as the level meters them and once with `--ev100 12.5` for the pair that is measured. A frame under auto exposure may need more settle frames than the 64 of today: look before trusting it.
5. **The read**, before and after, against `.runs/realism/ref` and `ref_summer`. Wanted: pure black under 0.07, the ground's saturation near 0.24, the stops near 6.7.
6. **The understory**, on the same level by a whole build from each of the lane's packages in turn (`.wt/us/sites/hocking_hills_u01`, `_u03`, `_u10`), with the card watched and the frame cost read at the eye pose each time ([[us understory]]).
7. **The herb layer** as a trial: the same build with `"GRASS_GROUPS": ["lawn", "rough_grass", "floor_forb", "moss", "floor_fern"]`, a frame, and its cost.
8. **The sun patches:** `fleck_share` on the four `floor_down` frames at a held exposure. Physics says 1 to 7 percent of the floor.

9. **The trunk offset** ([[tp trunk place]]): a whole build from `.wt/us/sites/hocking_hills_tp` on a level of its own, then the two axis poses, `eye_level_a` and `eye_level_b`, beside the same poses on the leaf level. Before, the trunks should line up in lanes 1 m apart. After, they should not, and each tree should lean a few degrees onto its crown's top. The kit's judge on a dump of the built trees proves the lean's maths, the frame proves the look.

A fix is kept only if the frame shows it and the read's numbers move toward the photos. The leaf level stays as the owner flew it, for a before and after by flying.

### Trunks on roads and trails: an old limit, counted again (2026-12-08)

A detected tree stands where its crown's top is. Where a crown hangs over a road or a trail, the top is over it and so the trunk is on it. Counted on the site's table: 228 of 15,620 detected trees (1.5 percent) have their trunk on a blocked cell, 19 on asphalt (17 at half weight or more) and 209 on gravel trails (77 at half weight or more), none in water. They are 15 to 26 m tall, so each is a full trunk in a road or a path. The nearest free cell is 1 m away at the median and 2 m at the ninetieth percentile, and 220 of the 228 have one inside their own crown radius. Filled trees: none on a blocked cell.

**Every canopy trunk stands on a whole metre.** All 92,020 detected and filled trees have x and y at an exact metre, the centre of a canopy cell. The understory's stems do not. Seen along north, south, east or west, the trunks then stand in lines 1 m apart with clear lanes between them, as in a plantation. This is part of the lattice look, and a seeded offset inside the tree's own cell cures it without moving any tree past what the 1 m canopy can know. Counted by a one-off script.

The fix to try, as a rule of its own behind a switch: move the trunk to the nearest free cell and keep the crown where the canopy shows it, the way the cliff rule already moves a trunk. It belongs with the lean rule ([[Tree Lean and Trunk Offset]]), since both say the same thing: a trunk's base is not under its crown's top. Counted by a one-off script, not a check.

### The order of the fixes

Corrected after the second read:

1. The light: the auto exposure mode with local exposure, on a level of its own, and frames at level poses.
2. The ground's colour: the litter's pull toward brown from 0 m, then the surface's saturation if the read still shows it.
3. The understory trial, at the inventory's counts by forest group, in steps of density with the cost.
4. The herb layer's groups, as a layer for moist ground, judged by a frame beside the July photos.
5. A measure of direct sun on the floor.
6. Dead wood, roots and rock: assets to pull, which needs the editor.
7. The spacing of the filled trees, see above.
