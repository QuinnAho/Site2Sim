---
updated: 2026-11-28
lane: 2c
branch: light
worktree: .wt/2c
status: go given (D-035). the note is written, the builder is not back yet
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
