---
updated: 2026-11-28
lane: 2c
branch: light
worktree: .wt/2c
status: built on branch light, waiting for the owner's eyes. fix round done, the frames now go through the main view and show the sky's fill in the shade. 4 fixture proofs pass, ev100 12.5, frames pass the clip rule. frames are slower, 223 s against 170 s
---
# Lane 2c: light the level with the engine's best

**The ask:** for the light, use the engine's flagship features, Lumen and the like. MegaLights is probably not needed (D-035). The lane has its go.

**What it is:** the third step of stage 2. Today the level has a plain sun at 10 lux, a sky light that captures nothing, no fog and no exposure. Shadows are black, sunlit ground washes out, and rock on the gorge walls cannot be judged ([[2b ground material]], step 4). This lane gives the level real light, and gives the kit a frame capture that can show it.

## What exists

Checked on 2026-11-28 by reading files. Nothing new was run in Unreal.

- **The project already picks Lumen.** `ue/Config/DefaultEngine.ini:13` sets Lumen for global illumination, `:15` Lumen for reflections, `:8` virtual shadow maps, `:19` ray tracing on, `:23` Substrate. So the engine's features are on. What is missing is in the level and in the capture.
- **The level's light** is `step_sun.py:23-37`: a movable sun, a sky light and a sky atmosphere. Its numbers are in `tuning.py:14-26`: the sun comes from the north-west at 35 degrees up, at 10 lux, and the sky light's real-time capture is off.
- **Why the light was left that way:** the frame capture cannot hold an exposure. Lane 2b measured it: a 100 000 lux sun came back pure white at a fixed EV100 of 15 and at -14 EV, and a sky light with real-time capture washed every frame out.
- **The cause, read in the engine's source.** The kit's `capture_pose` (`tools/ue-kit/VerifyKit/Content/Python/verify_kit/toolset.py:141-176`) calls the engine's `SceneCaptureToolset.Capture`. Paths below are under `Engine/Plugins/Experimental/Toolsets/SceneCaptureToolset/Source/SceneCaptureToolset/`:
  - `Private/SceneCaptureToolset.cpp:1052-1067` builds its view from plain init options and never gives it a view state.
  - `Internal/SceneCaptureToolset.h:442` says so: world post-process volumes, "with no temporal history".
  - `Private/SceneCaptureToolset.cpp:395` is Epic's own note that Lumen views wait for captures that keep a view state.
  - Its options (`Internal/SceneCaptureToolset.h:303-330`) are a width, a height, a screen percentage and a sub-mode. Nothing for exposure or settle frames.
  - Lumen's bounce light and the eye adaptation both live in the view state. So this call can show neither, whatever the level holds.
- **Other capture calls in the same toolset** read a live viewport: `CaptureGameViewport` (`.h:479`) and `CaptureEditorViewport` (`.h:576`). The kit's editor is started detached and its level viewport does not draw ([[Known]], from x4).
- **A scene capture component can keep its state.** `Engine/Source/Runtime/Engine/Classes/Components/SceneCaptureComponent.h:132` has `bAlwaysPersistRenderingState`, `:164` `bUseRayTracingIfEnabled`, `:81` the capture source. Read, not run.
- **Frames today:** `s2sue.py:136-172` opens an editor, loads the level, warms each pose once and captures it once. 15 poses in two files under `tools/site2sim-ue/poses/`: 6 far ones and 9 close ones.
- **The before frames** are in `.runs/2b-owner/frames/`: 15 frames of main's level in the owner's project.
- **The card:** 8192 MiB, with 950 MiB in use and no Unreal open (`nvidia-smi`, 2026-11-28).
- **Read and never run:** [[Sun Sky and Weather]], the recipe's lines 3 to 6: the engine's default sky set, the sun flagged as the atmosphere's light, a manual exposure through an unbound post-process volume, real-time capture on the sky light. Every Python name there is a guess from its C++ name.

## The capture: three routes

The lane tries A first, and B only if A cannot show Lumen.

| Route | What it is | My read |
|---|---|---|
| A | **A scene capture component that keeps its rendering state,** captured several times so Lumen and the exposure settle, then written to a PNG. The exposure sits on the component's own post-process settings | How simulators render their cameras (AirSim and CARLA both do). Needs no drawn window, so it fits the kit's detached editor. The same code later serves the sensor slot. Not proven here |
| B | **Movie Render Queue,** Epic's tool for offline frames, with warm-up frames built in | The industry standard for final-quality stills. Heavier: a sequence, a camera cut per pose and a render job per run |
| C | **Read a live viewport,** through the toolset's viewport calls or a game-mode run with a screenshot command | The truest to what a player sees. Needs a window that draws, which the kit's editor does not have |

## Steps

1. **A capture that keeps a view state, in the kit.** Route A, time box 45 minutes, then route B.
   - A new argument on `capture_pose` or a new tool beside it: the number of settle frames and a manual EV100. The old route stays for the unlit and depth modes.
   - Proven on a fixture level before the real one: a floor, a white wall, a red wall facing it, a sun, and one face that only bounce light reaches.
   - **Exposure is held:** the same pose at EV100 13 and 15. Neither is white or black, and the mean falls between them by a factor of 2.5 to 5 in linear terms (4 by the maths). True FAIL: the old route on the same level comes back white.
   - **Bounce is shown:** the face in shadow reads redder and brighter with Lumen on than with global illumination off. The step fixes the region and the margin before the run.
   - **It settles:** two captures in a row from one pose differ by under 1% of the range, mean absolute difference. Record how many settle frames that took.
   - The pure rules (pixel statistics, the comparison) go in the kit's offline tests.
2. **The lighting step,** `step_light.py`, one file, a new module in the sky slot. It takes `step_sun`'s place in `DEFAULT_STEPS`. `step_sun` stays, runs by name, and is the fallback (D-035). The step makes, each tagged:
   - **The sun:** movable, flagged as the atmosphere's light, at a real 100 000 to 120 000 lux, with the sun's real disc angle (0.53 degrees). Its direction stays the tuning's.
   - **The sky:** a sky atmosphere, and a movable sky light with real-time capture on.
   - **Fog:** exponential height fog. Volumetric fog behind a switch, off unless its measured cost is small. Read the unit of every fog number in the engine's source first: one is divided by 1000 inside the engine.
   - **Clouds:** volumetric clouds behind a switch, off by default.
   - **Exposure:** one unbound post-process volume. Manual exposure with the physical camera setting, one EV100 from tuning. Auto exposure and local exposure off, so two runs match. Lumen for global illumination and for reflections named on the volume, not left to the default.
   - **Shadows:** virtual shadow maps, the project's default. Read back that they are what the level uses.
   - **Ray tracing:** read which Lumen mode runs (`r.Lumen.HardwareRayTracing`), and record it.
   - **MegaLights:** not used. Read back that it is off.
   - Every number in `tuning.py`. None in the step.
3. **Calibrate once on the real level,** at most 3 rounds. The sun and the sky keep physical values. Only the EV100 moves. Aim: sunlit ground not clipped, and detail readable in the gorge's shadow.
4. **Checks.**
   - `s2sue check` gets a light line, judged when the level holds things tagged by `step_light`: one sun flagged for the atmosphere at tuning's lux, a sky light with real-time capture, the fog, and one unbound volume with manual exposure at tuning's EV100.
   - `s2sue frames` uses the new capture for the lit mode, and fails a frame when more than 2% of its pixels are pure white or more than 20% are pure black. Both limits live in `s2sue.json`.
   - One true PASS and one true FAIL for each: a level with the volume's exposure left on auto fails the light line, and a frame from the old route fails the clipping rule.
   - The read-back passes with lane 2b's numbers: heights and weights do not move.
   - The gate: `python tools/gate.py`.
5. **Measure video memory.** Sample `nvidia-smi` once a second through a whole frames run: before Unreal starts, with the level loaded, and the peak while capturing. For three builds:
   - the plain sun, as on main
   - the new light with software Lumen
   - the new light with hardware ray tracing
   - and one more each for volumetric fog and clouds, if they were built.
   Record seconds per settled frame too. It is not a frame time, and the note says so.
6. **Frames for the owner,** 1280 x 720, in `.runs/2c/frames/`:
   - all 15 poses, each as `<pose>__before.png` (the plain sun through the old capture, which is what main shows) and `<pose>__light.png`.
   - one new pose, `gorge_floor`: eye height on the gorge's floor, looking along it, where only the sky and bounce light reach. Read its place off the package's height data.
   - `rock_wall` and `terrain_gorge` with hardware ray tracing off and on, if both ran.
   - one pair each for volumetric fog and for clouds, off and on, from `start_view`.
   - a verdict per frame, "Works" or "Not yet", from looking at it.

## Decided by

Fixed before the run.

- The fixture's three proofs pass, each with its true FAIL.
- The frames, by the owner: shadows have fill, and rock on the gorge walls can be judged.
- The read-back is unchanged.
- **Video memory:** the default build peaks under 7.0 GB of the 8.0 on the card. If hardware ray tracing does not fit, the default is software Lumen and the note gives both numbers.

## Not in this lane

- The sun from a real date and place. It is a queued experiment with no go. One thing the lane does not fix: today's sun direction, from the north-west at 35 degrees up, never happens at this latitude.
- MegaLights, path tracing, weather classes, seasons.
- Scatter, trees, water, material blending.
- The frame cost in a play session. The kit's editor draws no viewport, so there is nothing to read it from.
- Any change to `ue/Config` or the project file. If the light needs a project setting, set it on the level or stop and say which.

## Reuse check

- The engine's default sky set (`Template_Default`: a directional light, height fog, a sky atmosphere, a sky light, a volumetric cloud). Copy the set, not the map.
- For the capture: read how the engine's own capture tool and Movie Render Queue warm up before writing a loop. If the 5.9 toolset already has a capture that keeps state, use it and write only the glue.
- Open simulators render their cameras with scene capture components. Route A is that route.

## What it changes in the owner's project

One new step file and its tuning numbers in the build plugin, a new capture route in the kit, and the check lines. The generated level changes only when it is rebuilt after the merge. Nothing in `ue/Config`.

## Eyes before merge

Light is something seen. The lane stays on its branch until the owner has looked at the frames. The builder works in its worktree, on a copy of the installed surfaces and a scratch copy of the package.

## Stop clause

Stop and report after 180 minutes, or if neither capture route shows Lumen's bounce on the fixture after 75 minutes, if video memory passes 7.8 GB or the engine logs that it ran out, if the read-back fails and the reason is not found in 20 minutes, if a write to the data drive fails, or if an Unreal process appears that the builder did not start.

## Result

Run 2026-11-28 on UE 5.9.0 in the `.wt/2c` worktree, real GPU (8018 MB), never `-nullrhi`. Package: a scratch copy of `sites/hocking_hills` under `.runs/2c/pkg/`. Surfaces: a copy of the installed `ue/Content/Fab`. About 75 minutes of the 180.

**Step 1, the capture (route A, about 35 minutes).** Route A worked on its first try, so route B was not started.
- The kit now captures through named routes, one file each: `verify_kit/route_toolset.py` (the engine's `SceneCaptureToolset.Capture`, as before) and `verify_kit/route_view_state.py` (new). A new tool, `capture_frame`, takes a route by name. `capture_pose` keeps its old arguments and runs the toolset route, so the smoke is unchanged.
- The view state route spawns a transient `SceneCapture2D` with `always_persist_rendering_state` on, renders it `capture_settle_frames` times (64, in `tools/ue-kit.json`) with an editor tick every 8 renders, and writes the render target to a PNG (`SCS_FINAL_COLOR_LDR` into an RGBA8 target, alpha 255). A set EV100 goes on the component's own post-process settings: manual, physical camera, f/8, ISO 100, the shutter from the engine's formula. EV100 0 keeps the level's own exposure.
- The fixture is `tools/ue-kit/probes/light_fixture.py`: a grey floor, a white wall, a red wall 6 m from it in full sun, a 100 000 lux sun, no sky light. The proofs are `tools/ue-kit/probes/light_proof.py`, with regions and margins in `light_proof.json`, fixed before the run. The pure judgments are in `verify_kit/rules.py` and `pixels.py`, tested in `tools/ue-kit/tests/test_light_rules.py` (five runs green).

| Proof | Check | Line |
|---|---|---|
| exposure is held | EV100 13 and 15, floor strip | PASS: luminance falls by 3.14x (want 2.5 to 5), means 139 and 65, no clipping |
| | true FAIL, the old route twice | FAIL: 92.2% pure white both times, falls by 1.00x |
| bounce is shown | the white wall's shaded face, Lumen on and off, EV100 10 | PASS: 18 000x as bright, red over green 2.48 against 1.00 |
| | true FAIL, the old route as "on" | FAIL: 1.00x, red over green 1.00 against 1.00 |
| it settles | two renders in a row after 64 | PASS: 0.18% apart (limit 1%) |
| | true FAIL, 1 settle frame | FAIL: 2.20% apart |

`PASS light_proof (71.9s)`, and again after the settle count moved into config, `PASS light_proof (82.4s)` with the same numbers.

Settle sweep on the fixture's shaded face (640 x 360, seconds are the route's own):

| Settle frames | Two in a row differ | Mean of 255 | Seconds |
|---|---|---|---|
| 1 | 2.20% | 131.9 | 0.14 |
| 2 | 0.70% | 137.5 | 0.16 |
| 4 | 1.43% | 143.1 | 0.18 |
| 8 | 0.80% | 157.2 | 0.25 |
| 16 | 0.44% | 169.4 | 0.30 |
| 32 | 0.23% | 179.3 | 0.40 |
| 64 | 0.18% | 183.5 | 0.61 |
| 128 | 0.18% | 184.0 | 1.08 |

The note's settle rule (two in a row under 1%) is weak: it passes at 2 frames while the frame is still brightening. The mean is what settles: 64 frames is within 0.3% of 128. So the count is 64.

**Step 2, the light step.** `step_light.py`, one file in the sky slot. `DEFAULT_STEPS` is now terrain, light, start, ground material. `step_sun` is unchanged except one line: both sky modules name the other in `REPLACES`, and the runner clears what the other made, so a level never holds two suns.
- The step applies one preset, `LIGHT_PRESETS["clear_day"]` in `tuning.py`. Each part is its own small function with its own switch: sun (110 000 lux, 0.53 degree disc, flagged for the atmosphere, the tuning's direction), sky atmosphere, sky light (movable, real-time capture, intensity 1), height fog, clouds (off), and one unbound post-process volume (manual, physical camera, f/8, ISO 100, the shutter for the preset's EV100, local exposure contrast 1, bloom and vignette 0, Lumen named for GI and reflections).
- Fog units read in the source: `SceneCore.cpp:404-405` divides both the density and the height falloff by 1000. `light_rules.py` turns the preset's 30 km visibility (Koschmieder, 3.912 extinctions) into density 0.001304, and a 1 km scale height into falloff 0.01. The fog's base is `build.json`'s start ground height.
- Read back at build and at check: `r.Lumen.HardwareRayTracing 1`, `r.RayTracing 1`, `r.Shadow.Virtual.Enable 1` (virtual shadow maps), `r.MegaLights.EnableForProject 0`, GI method 1 and reflection method 1 (Lumen). The step sets none of them.

**Step 3, calibration (3 rounds, only the EV100 moved).**
- EV100 15 (sunny 16) with the 110 000 lux sun left this level near black: `terrain_gorge` mean 0.8 of 255, 13 of 16 frames over 20% pure black.
- Round 1, EV100 12, 12.5 and 13 on six poses. Round 2, 11, 11.5 and 12 on seven. At 11 the gravel reads pale (mean 208), at 12 the gorge's shadow is near black.
- Picked 11.5: no pure white in any frame, the brightest (gravel) at mean 190.
- Why so far from 15: the ground's surfaces are dark leaf litter and soil, and the shadow fill is weak (see below). The sun and sky keep their physical values.

**Step 4, checks.**

| Run | Line |
|---|---|
| the level as left, default steps | `PASS s2sue check (65.6s) - light: sun 110000 lux for the atmosphere, sky light real-time, 1 fog, manual ev100 11.5, material M_s2s_ground compiled clean, 7/7 surfaces read their 4 textures, 28 textures on 0 own samplers, player start 2.00 m above the ground, merged 100/100 heights within 2 steps (worst 0.000 cm, 0.00 steps), trace 100/100 heights within 2 steps (worst 0.082 cm, 0.42 steps), 140 weights within 2 of 255 (worst 0.00)` |
| true FAIL of the light line, the volume set to auto exposure and saved | `FAIL s2sue check (54.3s) - 1 post-process volumes, 0 unbound with manual physical exposure, want 1` |
| clip rule, true PASS | `PASS s2sue frames (91.2s) - 2 frames ... by route view_state: terrain_gorge mean 93, rock_wall mean 128` |
| clip rule, true FAIL, the old route on the lit level | `FAIL s2sue frames (86.5s) - terrain_gorge looks blank; terrain_gorge is 100.0% pure white, the limit is 2%; rock_wall ...` |
| all 16 light frames | `FAIL s2sue frames (170.0s) - eye_grass is 20.8% pure black, the limit is 20%` |
| the gate | `PASS gate all (117.7s) - 423 tests, 8 skipped, lint clean` |

Heights and weights match lane 2b's numbers exactly. The light line is judged only when the level holds things tagged `s2s.step_light`, so a `step_sun` level still checks clean (`PASS s2sue check (48.9s)`, without the light line). Frames with a view mode other than Lit (the collision pose) go through the route `frame_mode_route` in `s2sue.json` names, and are held to the blank rule only.

**Step 5, video memory** (`nvidia-smi` about once a second into `.runs/2c/vram_*.csv`, about 950 MiB before Unreal starts):

| Run | Peak MiB |
|---|---|
| the plain sun, old route, 16 frames | 4305 |
| the new light, software Lumen, 16 frames | 5118 |
| the new light, hardware ray tracing on the capture, 2 frames | 4849 |
| volumetric fog off, on, off (start_view, one editor) | 5083, 5131, 5087 |
| clouds on, off (start_view, one editor) | 5113, 5110 |

The default peaks at 5.1 GB, under the 7.0 GB bound. No out-of-memory line in the editor log. Fog and clouds were switched in a running editor, not built as their own levels. Volumetric fog at this density costs about 45 MiB and moves the frame's mean by 0.5 of 255. The clouds did not show in the capture at all (identical frames). Not investigated.

**Speed, before and after** (same machine, same package):

| Verb | Before (plain sun, old route) | After (light step, view state route) |
|---|---|---|
| `s2sue build`, on an existing level | 130.0 s | 130.4 s (other runs 131.5 and 155.0 s) |
| `s2sue build`, a new level | 79.6 s | not run |
| `s2sue check` | 48.9 s | 53.6 to 65.6 s |
| `s2sue frames`, 16 poses | 147.5 s | 170.0 s |

- The light step itself takes 0.02 s. The spread between builds is the engine's, not the step's.
- The new capture makes a frames run slower: 22.5 s more for 16 poses, about 1.4 s per pose. Each pose is captured twice (warm up, then for real), and a capture call takes 2.55 s against 2.05 s before. Of the 2.55 s, the 64 settle renders are 0.5 to 0.9 s at 1280 x 720 on this level. The rest is reading the PNG's pixel statistics in Python.
- The settle count is `capture_settle_frames` in `tools/ue-kit.json` (the kit's default) and `frame_settle_frames` in `s2sue.json` (the frames verb). On the fixture a render costs about 0.008 s, so 32 instead of 64 saves about 0.2 s a capture and leaves the mean 2% short of settled.
- Hardware ray tracing on the capture: 3.1 s per capture against 2.55 s. Its frames differ from software Lumen's by 0.01% (`terrain_gorge`) and 0.04% (`rock_wall`) of the range.

**Step 6, frames** in `.runs/2c/frames/` at 1280 x 720: `<pose>__before.png` (step_sun's level through the old route, which is what main shows), `<pose>__light.png`, `rock_wall` and `terrain_gorge` as `__light_rt` and `__light_oldroute`, and `start_view__ev11.5_vfog_off/on` and `__clouds_on/off`. The new pose `gorge_floor` is in `poses/hocking_hills_ground.json`, read off the package's height image. Verdicts on the light frames, from looking at each:

| Pose | Verdict |
|---|---|
| `terrain_gorge` | Not yet. Sunlit ground reads, and the gorge walls in shadow now have a blue sky fill and show their shape, but not their rock. Close to `__before`. |
| `terrain_lake` | Works. The lake bed, the shore and the slopes, with soft shading. |
| `terrain_car_parks` | Works for the layout. The gorge in front is black shadow. |
| `terrain_site` | Works. The whole site under a blue sky, the gorges in blue shadow. |
| `terrain_gorge_collision` | Works. The collision view, unchanged (old route). |
| `start_view` | Works. Clear, with haze over distance. |
| `eye_forest_floor` | Works. Leaf litter in sun under a pale blue sky. |
| `eye_grass` | Not yet. Two thirds of the frame is a slope facing away from the sun, pure black. It fails the clip rule at 20.8%. |
| `eye_bare_soil` | Not yet. The sunlit soil reads, the slope behind is black. |
| `eye_rock` | Works. Rock b with leaves on it, lit, surface detail readable. |
| `eye_gravel` | Works. Stones at their size. The far hills wash pale in the haze. |
| `eye_asphalt` | Works. The road between leaf banks, and the gorge's rock wall on the right, partly lit, partly in a dark but not black shadow. |
| `eye_water_bed` | Works for the surface. Even mud, lit. |
| `blend_grass_asphalt` | Works. |
| `rock_wall` | Works. The rock and the leaf litter above it read in sun. |
| `gorge_floor` | Not yet as a test. The pose landed on a wide sunlit valley floor, not a shaded one. The wall on the left is in shadow with little detail. |

The frames most worth the owner's eyes: `terrain_gorge__before` next to `terrain_gorge__light`, `eye_grass__light`, `rock_wall__light`, `eye_asphalt__light`, `terrain_site__light`.

**What the engine proved different from what was read:**
- A scene capture turns Lumen off unless its own settings name it (`SceneCaptureRendering.cpp:821-823`), and Lumen needs a view state (`Lumen.cpp:247`). The route sets both.
- The sky light's real-time capture skips scene captures (`ReflectionEnvironmentRealTimeCapture.cpp`, `if (MainView.bIsSceneCapture ...) return`). So in the kit's editor, which draws no main view, the sky light holds whatever capture the editor made some other way. Measured on `eye_grass` at EV100 12: sky light intensity 0, 1 and 10 give 74%, 41% and 1% pure black. So it holds a capture, and it is dim: the shade under it sits about 5 stops under sunlit ground. Neither a still capture (`recapture_sky`) nor the engine's daylight cubemap changed it. Where the capture comes from, and whether it is right, is not known.
- The Lumen scene view (`r.Lumen.Visualize 1`) shows the landscape in the surface cache, lit. With Lumen on the shade is darker than with it off (occlusion), and longer settling (512 renders, a tick each) does not change it.
- Sunny 16 does not fit this level: EV100 11.5, not 15.
- A transient spawn leaves no dirty package, so frames runs still quit cleanly.
- Hardware ray tracing on the capture changes nothing measurable. Whether Lumen really traced in hardware there is not verified.

**What is swappable:**
- A row of data: the light preset (`LIGHT_PRESETS` in `tuning.py`, picked by `LIGHT_PRESET`), each sky part's on switch, the EV100, the fog's visibility and scale height. The capture route by name (`capture_route` in `tools/ue-kit.json`, `frame_route` and `frame_mode_route` in `s2sue.json`). The settle count (`capture_settle_frames`, `frame_settle_frames`). The clip limits (`frame_white_limit`, `frame_black_limit`). The fixture's regions and margins (`light_proof.json`).
- One file: `step_light.py` and `step_sun.py` (the sky slot, with `REPLACES`), `route_toolset.py` and `route_view_state.py` (the capture slot). Adding a route is a file `route_<name>.py` with an async `capture(...)` and its name in config. Dropping one is deleting the file.
- What a later idea replaces: an overcast look or a real date's sun is a new preset, or a new source for `rotation_deg`, not a new step. A Movie Render Queue capture would be `route_mrq.py`. A fix for the sky fill is a capture route or a change to the view state route, not to the light step.

**Not verified:**
- Shadow fill on the real level: whether the sky light's capture in the kit's editor is right, and what a play session shows. The frames do not prove the light a player sees in the shade.
- Volumetric clouds in a capture (they did not render), and their cost.
- That hardware ray tracing really ran in the capture.
- Speed numbers are one run each, and builds varied by 25 s between runs.
- Video memory with the level loaded, apart from the peak. The samples are in the csv files.
- Anything in the owner's project. All of this ran in the worktree.

Run records: `.runs/20261128T070853Z-s2sue-frames` (before), `20261128T073742Z-s2sue-frames` (light), `20261128T074050Z-s2sue-frames` (hardware ray tracing), `20261128T074234Z-s2sue-frames` (old route true FAIL), `20261128T075502Z-s2sue-check` (the level as left). Fixture proofs: `.runs/2c/proof1/`, `.runs/2c/proof2/`. Calibration frames: `.runs/2c/cal/`, `.runs/2c/cal2/`.

## Fix round: the sky's fill

Run 2026-11-28 in the `.wt/2c` worktree, UE 5.9.0, real GPU, never `-nullrhi`. About 150 minutes against a 90 minute box. The overrun went to the full 16-frame run, the rebuild and the proofs.

**The reference frame (route a, worked first, about 10 minutes).** The kit's detached editor does have a level viewport that is shown (`ListEditorViewports`: 1085 x 870, visible). The engine toolset's `CaptureEditorViewport` forces one `Viewport->Draw()` and reads it back. That is a main view, so the engine refreshes the sky light's real-time capture for it. On `eye_grass` it showed green grass in the shade where the view state route shows black. Routes b (game mode) and c (Movie Render Queue) were not needed.

**What the engine did, measured on `eye_grass`:**
- Drawing the main view first does not fix the scene capture. After 17 viewport draws the view state route still gave 20.8% pure black, the same as before. So "draw first" is not the fix.
- It is not the sky capture's freshness alone. With Lumen off in the viewport (`r.Lumen.DiffuseIndirect.Allow 0`) the shade still has its fill. With Lumen off in the scene capture the shade is still near black: its sky part measured 0.0035 against 0.47 in sun (1/133). Turning off the scene capture's distance field AO and screen space AO changed nothing. Why a scene capture sees so much less sky light is not found. Both read the same scene sky data (`IndirectLightRendering.cpp`, `SceneRendering.cpp`).
- So the fix is a new route that renders the main view.

**The fix: a new capture route, `route_main_view.py`.** A transient `CameraActor` at the pose, with the pose's field of view and no aspect lock, is piloted in the level viewport with game view on. The engine's `HighResShot WxH filename=...`, with `r.HighResScreenshotDelay` set to the settle count, renders it at the asked size after that many run-up frames (`UnrealClient.cpp`, `FViewport::HighResScreenshot`). The detached editor only draws when asked, so one `CaptureEditorViewport` call forces the draw, and the screenshot happens inside it. The route waits for the PNG to end on its IEND chunk, then ejects the pilot, restores the game view and the delay, and destroys the camera. A set EV100 goes on the camera's own post-process settings (the shared `post.py`, which `route_view_state.py` now uses too).
- Config: `frame_route` in `s2sue.json` and `capture_route` in `tools/ue-kit.json` are now `main_view`. The settle count is still `frame_settle_frames` and `capture_settle_frames` (64).
- No route was deleted. `view_state` and `toolset` still run by name. The hocking level stays clean after main view captures (checked with the dirty package list).

**The proof, on a second fixture.** `tools/ue-kit/probes/light_fixture_sky.py`: a grey floor (0.5), the preset's sun (110 000 lux, 35 degrees up, flagged for the atmosphere), a sky atmosphere, a real-time sky light at 1, and a 3 m panel 6 m up whose shadow on the floor is open shade. An unbound volume turns the tone curve off, so codes stay linear in the scene's light. Seen from 15 m straight up at EV100 14.5. Regions and the range (1/11 to 1/3) were fixed in `light_proof.json` before the run. The judgment is `rules.fill_fails`, tested in `tools/ue-kit/tests/test_fill_rules.py` (10 tests, five runs green).

| Proof | Check | Line |
|---|---|---|
| the sky fills the shade | main_view route, shade over sun | PASS: 1/8.6 (want 1/3 to 1/11), 3.1 stops |
| | true FAIL, view_state route as on `e21a6f8` | FAIL: shade over sun is 1/106.4 |
| exposure is held | as before | PASS: 3.14x, true FAIL 92.2% white |
| bounce is shown | as before | PASS: 18 228x, red over green 2.48 against 1.00, true FAIL 1.00x |
| it settles | as before | PASS: 0.18%, true FAIL 2.20% |

`PASS light_proof (125.1s) - exposure PASS and its true FAIL fails, bounce PASS and its true FAIL fails, settle PASS and its true FAIL fails, fill PASS and its true FAIL fails`. The 1/8.6 sits where the hand estimate put clear-day open shade (1.5 to 3.5 stops).

**Recalibration, 2 rounds, only the EV100 moved.** Through the main view route on 6 and then 7 poses at 11.5, 12, 12.5 and 13. At 11.5 the gravel washes pale (mean 222), at 13 the slot floor goes 13% black. Picked **EV100 12.5**: gravel mean 193 with its stones readable, the gorge walls in blue fill. One stop closer to sunny 16 than before, as expected once the shade has its sky.

**Checks on the level as left** (rebuilt with the default steps and EV100 12.5):

| Run | Line |
|---|---|
| check | `PASS s2sue check (60.6s) - light: sun 110000 lux for the atmosphere, sky light real-time, 1 fog, manual ev100 12.5, material M_s2s_ground compiled clean, 7/7 surfaces read their 4 textures, 28 textures on 0 own samplers, player start 2.00 m above the ground, merged 100/100 heights within 2 steps (worst 0.000 cm, 0.00 steps), trace 100/100 heights within 2 steps (worst 0.082 cm, 0.42 steps), 140 weights within 2 of 255 (worst 0.00)` |
| 16 frames | `PASS s2sue frames (223.4s) - 16 frames ... by route main_view+toolset`. `eye_grass` 0.14% pure black (was 20.8%), `gorge_floor` 6.5% |
| gate | `PASS gate all (106.2s) - 433 tests, 8 skipped, lint clean` |

**`gorge_floor` moved.** Read off `unreal/height.png`: for every vertex, the shortest width across which both opposite sides rise 12 m, on flat floor. The narrowest is 9 m wide at x 12 300, y 65 800 cm, with the walls 21 to 25 m high within 15 m. The pose stands 1.7 m above it and looks 20 m along the slot (yaw 90).

**Frames** in `.runs/2c/frames/` as `<pose>__light.png`. The first builder's light frames are in `.runs/2c/frames_before_fill/`. Calibration frames in `.runs/2c/cal_fill/`, the reference experiments in `.runs/2c/fill/`.

| Pose | Verdict |
|---|---|
| `terrain_gorge` | Works. The gorge walls sit in blue sky light with their ledges and shape readable. Rock texture is too far to judge from here |
| `terrain_lake` | Works. Soft shading on the slopes, nothing black |
| `terrain_car_parks` | Works. The gorge in front is now blue shade with its floor visible, not black |
| `terrain_site` | Works. All the gorges in blue shade under a blue sky |
| `terrain_gorge_collision` | Works. The collision view, unchanged (toolset route) |
| `start_view` | Works. Haze in the distance, the gorge on the left in fill |
| `eye_forest_floor` | Works. Leaf litter in sun, every leaf readable |
| `eye_grass` | Works. The grass in the slot's shade is dark green with blades visible, no longer black, and it passes the clip rule. Still dark: it is the floor of a narrow cut |
| `eye_bare_soil` | Works for the soil. The slope behind in shadow is dark blue grey, not black |
| `eye_rock` | Works. Rock with leaves on it, lit, detail readable |
| `eye_gravel` | Works. Stones readable, no longer washed out |
| `eye_asphalt` | Works. The gorge's rock wall on the right shows its faces in sun and in fill |
| `eye_water_bed` | Works. Even mud |
| `blend_grass_asphalt` | Works |
| `rock_wall` | Works. Rock and leaf litter read in sun |
| `gorge_floor` | Not yet for judging rock. It is now a real 9 m slot: the far floor is lit green by the sky and the right walls show fill, but the near floor and the left wall are near black (6.5% pure black). A slot this deep and narrow is that dark at an exposure set for open ground |

Most worth the owner's eyes: `terrain_gorge__light`, `eye_grass__light` next to `frames_before_fill/eye_grass__light`, `gorge_floor__light`, `eye_asphalt__light`, `terrain_car_parks__light`.

**Speed** (same machine, same package, one run each):

| | Before (view_state) | After (main_view) |
|---|---|---|
| one capture call, as the frames verb times it | 2.55 s | 4.28 s (mean of 32) |
| the route's own seconds per frame | 0.5 to 0.9 s | 1.37 s (1.23 to 1.51) |
| `s2sue frames`, 16 poses | 170.0 s | 223.4 s |

The main view is slower. The 64 run-up frames go through the engine's screenshot path, which flushes the renderer every frame, and the forced draw also reads back the 1085 x 870 viewport. About 1.7 s more per call is spent outside the route and is not found: the PNGs are the same format as before. The settle count (64) is a config value and the first lever. It was not swept for this route, only one settle line (`eye_grass` again after 64: 0.69% apart).

**What is swappable now:** the route by name (`main_view`, `view_state`, `toolset`) in `capture_route` and `frame_route`. The settle count in config. The exposure helper in `post.py`. The fill range, regions and EV100 in `light_proof.json`. `light_proof.py --proofs` runs any of the four.

**Not verified:**
- Why a scene capture gets so little sky light. The view state route stays, as the true FAIL and by name.
- The main view route with the editor window hidden or minimized. `CaptureEditorViewport` refuses a viewport that is not shown, so such a run would fail with that error.
- Hardware ray tracing through the main view route (`ray_tracing` is ignored there).
- What a play session shows. The editor's main view is the nearest thing measured.
- The settle count for this route: 64 was kept from the view state route.
- Where the extra 1.7 s per capture call goes.
- One session on the sky fixture left its level dirty after captures. The hocking level stayed clean. Not traced.

Run records: `.runs/20261128T083623Z-s2sue-frames` (the 16 frames), `.runs/2c/proof3/` (all four proofs), `.runs/2c/proof_fill1/` (the first fill proof), `.runs/2c/fix_chain.log` (build, check, frames).
