---
updated: 2026-11-27
lane: x2b
branch: none. it changes no tracked file
worktree: none. it runs in the owner's project
status: scope written. waits for the Unreal slot, which the owner's editor holds
---
# Experiment x2b: assets, second pass

**The ask:** the owner allowed an asset step to save what it imports under `ue/Content/Fab` (D-020). The first pass ([[x2 fab assets]]) lost its two scans when the editor closed, and picked a ground asset that was a patch of leaves, not a tiling surface.

**The questions:** does a saved scan survive an editor restart, and which library surfaces can stand behind the seven paint layers of the first site?

## What exists

- **The install recipe, run in x2:** a Megascans scan installs as `gltf`. The first call answers "choose a file" with four sizes, and a second call with the file's id starts the import. The scans land under `/Game/Fab/Megascans/3D/` in the editor's memory only. Fab's master materials are already on disk under `ue/Content/Fab` (68 files, about 10 MB). The raw replies are in `.runs/x2-fab/` on the dev PC.
- **The two scans:** the sandstone cliff, listing `5245eca2-3aa4-4262-92c6-a02efbbc62b8`, and the leaf patch, listing `aa7eda4e-e4fe-4f23-977d-60ffb9bde91e`. Both were taken at the `mid` size.
- **The seven paint layers** in `build.json`: `forest_floor`, `grass`, `bare_soil`, `rock`, `gravel`, `asphalt`, `water_bed` ([[1c package]]).
- **The library's materials, read from x2's saved reply and not run again:** 24 titles on the first page, and the reply carries a cursor for a next page that x2 did not follow. So 24 is a floor, not the count. By title, the 24 are volcanic ground and rock from Iceland (13), mossy and plain forest rock (7), one granite, one rocky cave dirt, two tree barks, and two packs of master materials. None is a leaf-covered forest floor, a grass, a gravel or an asphalt.

## Steps

1. **The whole library.** Open the owner's project through the kit and page through the library with the cursor until it ends, for every listing type. Keep the raw replies. Count the listings by type.
2. **The two scans again, saved.** Install both at the `mid` size, wait until the content folder stops changing, then save only the new packages under `/Game/Fab`. Stop the editor, start it again, and check that each scan loads with its mesh, its material and its three textures. Record the bytes on disk.
3. **A surface table for the seven paint layers.** For each layer, up to three candidates from the owner's library, by title and thumbnail. For a layer with no fit, search Fab's public listings for free Megascans surfaces and list up to three, each with its id, title, price and license line. Nothing is added to the owner's library: that is the owner's account.
4. **A look, if it is cheap.** Install the best library candidate for each layer that has one, save it under `/Game/Fab`, and take one frame of each surface tiled on a flat 20 m plane from one fixed pose. If the first surface does not land as a usable material in 20 minutes, skip this step and say so.

## Decided by

Fixed before the run.

- A saved scan loads with its parts after a restart: yes or no, for each of the two.
- The surface table has a library candidate or the word "gap" for each of the seven layers, and public candidates for every gap.

## Not in this pass

The ground material itself, placing anything on the terrain, PCG, adding listings to the owner's library, and any change to a file git tracks.

## What it changes in the owner's project

New saved assets under `ue/Content/Fab`, which git ignores (D-020). Nothing else is saved. If the editor rewrites the tracked `ue/Config/DefaultEditor.ini` with a preview profile, the file is restored.

## Stop clause

Stop and report if the toolset asks for a sign-in again, if an install needs a click, if one download passes 2 GB, if an Unreal process appears that the builder did not start, or after 60 minutes.
