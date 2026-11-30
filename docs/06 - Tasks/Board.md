---
updated: 2026-11-29
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]]. Traps and what is not verified: [[Known]]. Queued experiments: [[Experiments]].

Phase: stage 2, the level, on the first site: Hocking Hills, Ohio (D-016). Stage 1, data in hand, is built. Generation only for now. The flight side is parked.

## In progress

On D-045 and D-049, the owner's picks of 2026-11-29: diagnose the grown oaks against nature's rules, learn from the packs, and install every free Quixel tree. Lane D is parked (D-043).

**Handoff, 2026-11-29 5:30 PM.** Lane v1 is merged to main (`fa78589`, `PASS gate all (97.0s) - 631 tests, 3 skipped, lint clean`). The droop was part 1's radius setting. `Phototropism.Apical` 0.25 widens the crown to a real oak's proportions ([[v1 pve variety]], parts 2 and 3, [[Oak Crown Reference]]). Eight grown oaks sit in `/Game/Sites/_grown/variety2` in `.wt/v1`: V1, V2, V5 and V6 read as young forest oaks. V3 and V4 are thin, and V7 and V8 are see-through columns.

**The owner flew `variety2`** on 2026-11-29, about 6 PM, and said it looks good.

**Part 4 ran on a clear card** (`2dc2210` on `pve-variety`, `PASS gate all (84.4s) - 631 tests, 11 skipped, lint clean`, rerun by the orchestrator). The Scale node keeps the form and the leaves' real size. S3 and S4, at times 1.27 and 1.43, have full crowns where V3 and V4 were columns. S7 and S8, at times 2 and more, read as half-leafed, since the leaf count stays the same on a crown twice as wide. Part 4b regrows them from V5's 70-cycle form with a scale of 1.2 to 1.4 ([[v1 pve variety]]).

**Running:** part 4b in `.wt/v1` (builder on sonnet, medium, from `565de2d`). It starts and stops its own editor, so no other Unreal and no game on the card until it reports. A leftover memory logger from part 1's session (pids 8716 and 8772) still writes `.wt/v1/.runs/v1/vram_warm.log`. It is not this session's, so the owner stops it.

**The next two steps:**
1. Lane v1 part 4, the tall trees ([[v1 pve variety]], part 4): S3, S4, S7 and S8 grown as V1's wide young form and scaled to 16, 18, 25 and 28 m by the export path's Scale node, with S1 (V1 at times 2) as the proof that leaves keep their size. Each is checked against Bechtold's crown width and the FVS height for its trunk. Then the orchestrator looks at the frames, gates and merges, and the owner flies `variety3`.
2. The Unreal queue under Next: re-process the owner's site package, then 2f, the blending pass and n1's Unreal half, each with its lane note.

## Waiting on the owner

0. **Later: Substrate and fog screen space scattering where needed.** Raised by the owner on 2026-11-29. Substrate is already on in the project (`r.Substrate=True`). FSSS is real in 5.9: `r.Fog.ScreenSpaceScattering`, asked for by the height fog's own switch (`FogSeparateComposition.cpp:28-81`, read, not run). Where each earns its frame cost, such as leaves, wet rock or morning haze in the gorge, is a research note to write. Not started, and no go yet.
0. **Later: the owner's notes on the grown branches** (2026-11-29, after the v1 merge, not urgent). Some branch angles look odd, and branches should generally rise above 45 degrees. A check could count order 1 limbs below 45 degrees of elevation per tree, beside lane tf's T1 and T4. The branch also does not blend into the trunk where it joins: no collar or smooth junction. Read the PVE mesher's junction settings first, then test. Best folded into v1 part 4 or the per-species rules.
0. **Later: drone video, other video and photos as an input.** Raised by the owner on 2026-11-29: once real footage is in the loop, how does it go into the pipeline? Ideas to weigh, nothing decided: a new fetch module that takes a user's video or photo set and records it in the manifest as user-supplied, with its source, date and license. Uses could include a reference for tree species and form, ground truth for validation (rung V3 labels, or frames of the level set beside real frames from the same pose), and terrain or objects by photogrammetry. The flight log readers and the two public flights in `data/` are the starting point. Related: the user-supplied heightmap or photo idea from [[NWIRO Prior Art]]. Not started, and no go yet.
0. **Later: growth and scaling rules per species.** Raised by the owner on 2026-11-29, after v1 merged: different trees grow and scale by different rules. The likely shape is one module per species, each with its own Grower settings row, its real width and height curves as the target ([[Oak Crown Reference]] for the oaks), and its own way to reach height, such as more cycles or the Scale node. Part 4's Scale step for the tall oaks is the first case. Not started, and no go yet.
0. **Grown oaks in the site build: the owner's word.** `variety2` was flown and looks good. The four pack oaks stay the default until the owner says the grown ones go in (D-049). Best asked after part 4's `variety3`.
0. **A lane that fits Grower settings to Quixel's trees: go or later.** A script grows, dumps and scores each try with lane tf's judge, and searches the settings until a grown tree sits inside a species band. About 40 tries an hour. The route to hemlock, hickory, tulip poplar and sycamore, which have no Quixel stand-in ([[PVE Craft]], last section). Best after v1 part 2 shows which settings matter.
0. **Open calls from the nature research.** Tree density: the fill targets 130 trees per hectare from an unsourced number, while Ohio field data says 378 at 10 cm and up, mostly the sub-canopy layer. Raise it and pay the frame cost on the 8 GB card, or later. What to build first among the new rules: the talus apron under cliffs (S8), standing dead trees (S6), the sub-canopy layer with gaps (S3, S10), or the gorge wall route. N2 already had its go and runs as lane n2 (D-047). Hemlock, hickory, tulip poplar and sycamore have no close Quixel stand-in, so growing them with PVE is the likely route once the diagnosis shows a Grower can make a natural tree.
0. **Three small ideas from [[NWIRO Prior Art]]: go or later, each.** A place name as the request, resolved to a box before the pipeline. A user's own heightmap or photo as a terrain module, marked user-supplied in the manifest. A thin chat route that runs the pipeline from a prompt.
0. **For a paid plugin (D-040):** bundling Quixel files is likely not allowed, and each user fetching their own copy fits the license text but is unconfirmed. Asking Epic in writing is the owner's call.
0. **Geometry detail added by hand (D-034): go or later.** The other two follow-ups from the look at the ground have their go (D-041, D-043) and are one lane under Next. The criteria are in [[Experiments]].
0. **Grass and the parameter names** were taken as recommended in [[Scatter Step - Approaches]], not confirmed. A word changes either.
1. **Experiment x4, a second pass: go or later.** For the frame cost on the 8 GB card and a clean wind proof.
3. **A lidar canopy check on the tree heights (x7): go or later.** The heights come from a model's estimate that reads tall canopy short, and nothing has checked them.
4. **The remote branches `terrain`, `x10`, `ground`, `rock-b`, `world-anchor`, `nature-cliffs` and `land-use-rules`: delete them, yes or leave.** All seven are fully on main. Locally, the worktrees of merged lanes `.wt/2c`, `.wt/2d`, `.wt/2e`, `.wt/tf` and `.wt/n2` still hold their run records, frames and built levels (2c alone is 3.8 GB), and `.wt/2e` has the probe level `/Game/Sites/_probe/t2e_fixture`: remove them, yes or leave (`.wt/n2` holds the one package built with rule n2 on, with its `moisture.tif`). `pve-wind` with `.wt/x4` stays for x4's second pass.
5. **The shader cache (D-025, D-026).** The system drive has room again. Whether launches now keep their shaders is not checked.
6. **The closer layer: six picks** in [[Closer Layer - Approaches]] (D-022).
7. **Smaller calls:** the Android file server plugin stays off (D-012), the README's wording while the flight side is parked, a license for the repo, a look at [[Architecture]], [[Roadmap]] and [[Validation]], the ground surfaces table (D-018, tree density is in the first item), who labels points for rung V3, a leftover scratch folder `s2s-scratch` at the top of the data drive, and the Visual Studio update for any C++ (D-009).

Standing unless the owner objects: "the owner" as the public wording, and the kit living in a folder of this repo.

## Next, not started

The Unreal queue after D-045, in order: 2f, the blending pass, then n1's Unreal half. Re-process the owner's site package first: it predates n1, g1 and r1.

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| 2f | Grass on by default, and more Fab assets for variety, free Quixel only (D-038, D-040) | yes | its lane note. Go given |
| blend | The blending pass with the displacement tuning, one lane (D-041, D-043). Recipes: [[Ground Blending State of the Art]], [[Nanite Displacement and Tessellation]] | yes | its lane note. Go given |
| n2 on | Turn rule n2 on by default (merged off, D-047). It changes only the species column, so it shows once species other than oak have assets ([[n2 nature species]]) | no | the owner's word, best with the species map |
| n1u | n1's Unreal half: each moved tree placed at its trunk with its lean, from build.json's trunk and lean columns ([[n1 nature cliffs]]) | yes | its lane note. Go given (D-041) |
| 2 | The rest of milestone 2: the georeference, the level's own checks and frames | yes | a lane note and the owner's go |
| x4 | A second pass of PVE trees and wind, for the frame cost and the wind proof ([[x4 pve trees and wind]]). HLOD and distance proxies are the lead for the cost ([[Geo Plugin Prior Art]], last section) | yes | the owner's go |
| 1c | Rung V3 of [[Validation]]: the ground masks against points labelled by eye and kept away from the builder | no | who labels the points, the owner's call |

## Parked with the flight side (D-016)

Not dropped. They come back when the owner reopens the flight side.

- x9: PX4 on its own physics with Unreal drawing the pose ([[PX4 with Unreal]]). It also needs Linux or WSL2.
- Three more flight log readers: `px4_ulog`, `zurich_mav`, and `telemetry-parser` as one reader for several cameras.
- The replay rung of [[Validation]] (V6), and the runtime plugin for the drone and its sensors.
