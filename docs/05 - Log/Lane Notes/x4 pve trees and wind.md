---
updated: 2026-11-27
lane: x4
branch: none yet
worktree: none yet
status: go given. waits for the Unreal slot, after lane 2a
---
# Experiment x4: PVE trees and wind

**The ask:** go given by the owner on 2026-11-27 (D-021). PVE is the owner's first choice for trees, for the control it gives and because wind can act on what it grows (D-016).

**The question:** can trees that sway in wind be placed by script at the scale of the first site, about 48,000 trees, on this PC, and how much of a PVE tree can a script control?

## What exists

- **A ready PVE oak**, installed by experiment x2 in the owner's project and ignored by git: `ue/Content/Megaplant_Library/Tree_English_Oak/`, 200 MB. It holds a Procedural Vegetation asset (`PVE_English_Oak_Forest_01`), a grower preset, a growth data asset, a wind settings asset (`English_Oak_Forest_WindSettings`) and four whole trees as skeletal meshes, `Tree_English_Oak_Forest_01_A` to `D`, about 17 m tall, Nanite on, with bark and foliage slots ([[x2 fab assets]]).
- **Where the trees go:** the package's `unreal/trees.csv`, 47,870 rows with a position in engine units, a height, a crown radius, a species and whether the tree was detected or filled. Heights run from about 13 to 26 m for most trees, up to 33 m ([[1c package]]).
- **The kit and its tools:** `uekit.py run`, `editor`, `mcp` and `smoke`, and VerifyKit's level summary, traces and frames ([[0c mcp tools]]).
- **Read from engine source and never run** ([[PVE and Wind]]): wind in 5.9 moves skinned instances only, through the DynamicWind plugin, which calls itself extremely experimental and needs DirectX 12. Both it and the Procedural Vegetation Editor plugin are off by default. One call sets the wind for a level: direction, speed in metres per second, amplitude. PCG has a Skinned Mesh Spawner. The PVE editor subsystem has script calls to copy, run and export a tree, and a tree's height and seed are probably not reachable from a script.

## Steps

1. **Set up on a branch.** Turn on the two plugins in that branch's project file, copy the oak pack into its content, and start the editor with DirectX 12. Record what the engine says it supports.
2. **Load:** the four trees and the wind settings load in a fresh editor, with their Nanite parts.
3. **Place by script,** as skinned instances, on a flat test level: 1,000 trees, then 10,000, then all 47,870 at the positions from `trees.csv`. Random yaw from a seed, the four variants in turn, and a scale from each row's height.
4. **Wind:** set 8 m/s from the west with amplitude 1. Prove the sway by frames, not by the call's return: two frames a fraction of a second apart must differ where the foliage is, and must not differ with the wind at zero. A short clip made of about 24 frames goes to the owner.
5. **Measure** at 1,000, 10,000 and 47,870 trees: frame time, the GPU's share, and video memory on the 8 GB card. Then the cheaper wind mode at the largest count.
6. **What a script controls:** run and export one tree from the PVE asset as a skeletal mesh with a save, restart the editor, and check the saved tree still loads with its parts. Then try to change its height and its seed from a script, by a scale node and by the grower's own settings, and record which works.
7. **Heights:** how far the 17 m oaks have to be scaled to cover the table's heights, and how many height bands that asks for if a tree should not be scaled by more than a quarter.

## Decided by

Fixed before the run. Numbers and frames, for the owner to judge.

- The pack's trees place as skinned instances by script: yes or no.
- Sway shown by frames with the wind on, and none with it off.
- The frame time at 1,000, 10,000 and 47,870 trees on this card. Recorded with no pass limit (D-010).
- A script can export a tree that survives a restart: yes or no. A script can set height: by which route. A script can set the seed: yes or no.

## Not in this experiment

A build step that places trees on the real terrain. Materials, levels of detail, the PCG bake per cell. Species other than the oak. Any change to the package.

## What it changes in the owner's project

Nothing on main. On its branch: two experimental plugins turned on in the project file, and a copy of the oak pack. Whether those plugins get turned on in the owner's project is a decision for after the numbers.

## Stop clause

Stop and report if the editor crashes twice on start with the plugins on, if the card runs out of memory at 1,000 trees, if an Unreal process appears that the builder did not start, or after 150 minutes.
