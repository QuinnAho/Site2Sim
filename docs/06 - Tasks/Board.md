---
updated: 2026-11-29
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]]. The order of the stages: [[Roadmap]]. Traps and what is not verified: [[Known]]. Queued experiments: [[Experiments]].

Phase: stage 2, the level, on the first site: Hocking Hills, Ohio (D-016). Stage 1, data in hand, is built. Generation only for now. The flight side is parked.

## In progress

All on D-045, the owner's pick of 2026-11-29: diagnose the grown oaks against nature's rules, learn from the packs, and install every free Quixel tree. Lane D is parked (D-043).

- **Skeleton dump, inside the editor.** The editor the last session started (pid 18588, `.runs/editor.pid.json`) dumps every whole tree of every pack, in alphabetical order, into `.runs/fab-trees/skeletons/`, in one long `execute_python` call. 78 of 163 at 06:46 on 2026-11-29. No client waits on it. The owner chose to let it finish.
- **Quixel installs.** 33 of 48 in, ignored by git, the oak pack unchanged. The other 15 wait for the editor.
- **Lane tf, the tree form judge** ([[tf tree form]]), branch `tree-form`, offline. Part 2 is on the branch at `ecc5d39`: species groups fixed, a conifer band from the two pines, and a check that bones and growth files agree before they share a band. That check waits for the hazel, aspen, beech and maple dumps.
- **Lane v1 part 2, the diagnosis** ([[v1 pve variety]], branch `pve-variety`, `.wt/v1`). Starts when the editor is free. The lead: the Grower's gravity default is 9.8, Quixel grew at 1.3 to 5.35, and sag goes with its cube ([[PVE Craft]]). Eight cases since D-046.

**When the editor answers again** (a `1+1` through `execute_python` passes):
1. `python .runs/fab-trees/install_all.py` for the last 15 (it skips what is done, Japanese Medlar timed out and is retried). Dump only the new folders: first try `.runs/fab-trees/inv_skel.py`, which reads bones from the `_Skeleton` asset alone and skips the minutes-long Nanite build. Use it only if `check_against` gives equal parents and positions on three trees already dumped, else fall back to `inv_engine.dump_all`. Then run `inventory` in `.runs/fab-trees/inv_engine.py` for a table of every pack, filed as a note on the Quixel tree library. Then `python tools/ue-kit/uekit.py editor --stop`. The permission check refused that stop last time, so the owner may need to run it.
2. Lane tf: rerun the baseline on the full dumps, with the command in its lane note.
3. Dispatch v1 part 2 in `.wt/v1`. Judge its dumps with tf's judge, and look at its frames before the owner flies anything.

## Waiting on the owner

0. **A lane that fits Grower settings to Quixel's trees: go or later.** A script grows, dumps and scores each try with lane tf's judge, and searches the settings until a grown tree sits inside a species band. About 40 tries an hour. The route to hemlock, hickory, tulip poplar and sycamore, which have no Quixel stand-in ([[PVE Craft]], last section). Best after v1 part 2 shows which settings matter.
0. **Open calls from the nature research.** Tree density: the fill targets 130 trees per hectare from an unsourced number, while Ohio field data says 378 at 10 cm and up, mostly the sub-canopy layer. Raise it and pay the frame cost on the 8 GB card, or later. What to build first among the new rules: the talus apron under cliffs (S8), standing dead trees (S6), the sub-canopy layer with gaps (S3, S10), or the gorge wall route. N2 already had its go and runs as lane n2 (D-047). Hemlock, hickory, tulip poplar and sycamore have no close Quixel stand-in, so growing them with PVE is the likely route once the diagnosis shows a Grower can make a natural tree.
0. **Three small ideas from [[NWIRO Prior Art]]: go or later, each.** A place name as the request, resolved to a box before the pipeline. A user's own heightmap or photo as a terrain module, marked user-supplied in the manifest. A thin chat route that runs the pipeline from a prompt.
0. **For a paid plugin (D-040):** bundling Quixel files is likely not allowed, and each user fetching their own copy fits the license text but is unconfirmed. Asking Epic in writing is the owner's call.
0. **Geometry detail added by hand (D-034): go or later.** The other two follow-ups from the look at the ground have their go (D-041, D-043) and are one lane under Next. The criteria are in [[Experiments]].
0. **Grass and the parameter names** were taken as recommended in [[Scatter Step - Approaches]], not confirmed. A word changes either.
1. **Experiment x4, a second pass: go or later.** For the frame cost on the 8 GB card and a clean wind proof.
3. **A lidar canopy check on the tree heights (x7): go or later.** The heights come from a model's estimate that reads tall canopy short, and nothing has checked them.
4. **The remote branches `terrain`, `x10`, `ground`, `rock-b`, `world-anchor`, `nature-cliffs` and `land-use-rules`: delete them, yes or leave.** All seven are fully on main. Locally, the worktrees of merged lanes `.wt/2c`, `.wt/2d` and `.wt/2e` still hold their run records, frames and built levels (2c alone is 3.8 GB), and `.wt/2e` has the probe level `/Game/Sites/_probe/t2e_fixture`: remove them, yes or leave. `pve-wind` with `.wt/x4` stays for x4's second pass.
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
