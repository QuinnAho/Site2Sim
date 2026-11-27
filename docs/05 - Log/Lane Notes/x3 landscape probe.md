---
updated: 2026-11-27
lane: x3
branch: probe
worktree: .wt/probe
status: building
---
# Experiment x3: the landscape probe

**The ask:** part of lane 0b's go (D-010) and the night loop (D-011): which headless form keeps a landscape edit, decided by reading the saved level's heights back.

**Why it matters most:** the whole Unreal plan rests on one recipe that has only been read in source, never run: create a landscape from a script, import a heightmap and weight masks, save, and have the terrain still be there. This proves it or breaks it on a tiny fixture before anything is built on it.

## What exists

- The kit: `python tools/ue-kit/uekit.py run <script.py>` gives PASS or FAIL from the exit code, the engine's result file and the script's sentinel. A warm run takes about 13 s.
- The recipe as read from source: [[UE 5.9 Landscape Import]]. The calls are on `LandscapeEditorSubsystem`: create a landscape, add target layers and layer infos, import a heightmap and weightmaps from PNG files, and read height and weight data back.
- The research says edit layers only merge with a real renderer, that a commandlet may not get one, and that Epic recommends the commandlet form. The two claims pull in different directions, which is why this is an experiment.
- The frame maths: `pipeline/src/site2sim/frames/` encodes heights to 16-bit and gives the grid.

## Steps

1. A fixture made outside Unreal with the pipeline: a 127 x 127 height PNG (16-bit) that slopes up to the north with a bump in the east half, so orientation can be read off it, and two weight masks that split the square west and east.
2. A probe script that makes a new World Partition level, creates a 127-vertex landscape, adds two target layers with layer infos, imports the height and the two masks, saves, and writes what it read back to the sentinel.
3. A second script, run in a fresh process, that loads the saved level and reads it again: the stored heights, the merged heights if they can be read, and the collision height at 5 points by a trace.
4. Run both under three forms: the commandlet as the kit does it now, the commandlet with rendering allowed, and the editor form.
5. Two small kit flags to make that possible: extra engine switches, and values passed to the script.

## Decided by

For each form: does the reloaded level hold the fixture's heights within half an encoding step, are the masks there, and does a trace hit the ground at the right height. Plus which way is north: whether the image needs flipping.

## Files the builder may touch

`tools/ue-kit/uekit.py` (the two flags only), `tools/ue-kit/probes/`, and nothing else. Levels and assets the probe makes stay under `ue/Content/Sites/`, which git ignores.

## Not in this experiment

A real site, materials, PCG, anything C++.

## Stop clause

Stop and report if the landscape calls are not reachable from Python at all, if no form keeps the terrain after a reload, or if an Unreal process is left running.
