---
updated: 2026-11-27
lane: x2b
branch: none. it changes no tracked file
worktree: none. it runs in the owner's project
status: done on 2026-11-27. both scans survive a restart, and three of the seven paint layers have a library surface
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

## Result

Run on 2026-11-27 in the owner's project, through the kit's `editor` and `mcp` verbs, in about 14 minutes. The builder's own result and every raw reply are in `.runs/x2b/` on the dev PC. No tracked file changed.

**Verdict against "Decided by":**

- **A saved scan loads with its parts after a restart: yes for both.** The cliff and the leaf patch each load with their mesh, their material instance and their three textures after the editor was stopped and started again.
- **The surface table is filled.** Three of the seven paint layers have a surface in the owner's library. Four are gaps, each with free public candidates.

**The whole library:** 1,698 listings, read to the end of the cursor. 1,544 are 3D models, 53 are materials, and the rest are tools, examples and effects. The first pass read one page and called the library small. The 53 materials are mostly volcanic ground and rock, forest rock with and without moss, two barks, one gravel, one rocky dirt, one sand and one granite, and six material packs.

**Saving, found by trying:**

- An import does not touch the disk. Watching the content folder shows nothing, so the asset registry is the thing to watch.
- One save call left the two material instances unsaved. A second identical call cleared them. A save step has to save twice, or check what is still unsaved.
- On disk after the save: 5 files and about 18 MB for the cliff, 5 files and about 20 MB for the leaf patch.
- A material listing installs the same way as a scan and lands under `/Game/Fab/Megascans/Surfaces/` as a material instance with four 2k textures.

**The surface table:**

| Paint layer | In the owner's library | Free public candidates for a gap |
|---|---|---|
| `forest_floor` | gap. Only 3D patches, nothing that tiles | Forest Floor `95f47239-9d21-4b71-ab9f-c1b29b7c4399`, Moist Fallen Leaves `1eb8ff02-d0f9-4ac7-ac7b-bf6ded352635`, Mossy Forest Floor |
| `grass` | gap | Grass `2f4c8d27-9de0-43c4-ae85-1038b4eda16a`, Grass Cut `25b144b3-c2a4-4720-bfc0-1f062dc71eb1`, Uncut Grass |
| `bare_soil` | Cave African Ground Rocky Dirt Medium (framed), Forest Mediterranean Ground Sand Rough | |
| `rock` | Forest Nordic Rock Stone Rough 01 (framed), Rough 02, Grassland English Rock Granite Rough, and mossy rocks | |
| `gravel` | Desert American Ground Gravel Rough (framed) | |
| `asphalt` | gap | Asphalt Road `fc52e5d3-8c95-4e0e-af45-0763cbd3ffd9`, Asphalt `eb97ec51-1041-46a4-831d-78178efd2651`, Asphalt Fresh |
| `water_bed` | gap. The library's water pack is surface water, not a bed | Riverbed Growth `1c64729b-1fbe-45a4-b54a-40293b2ea1aa`, Wet Sand `f04cc2c7-7f74-4bf6-a1d5-18985120df92`, Moist Lakebed Growth |

The public candidates are all Megascans surfaces marked free. The search tool gives no price, only that flag. Whether they install before they are in the owner's library was not tried.

**Frames,** each surface tiled every 2 m on a flat 20 m plane, in `.runs/x2b/frames/`. The orchestrator looked at the rock and gravel frames and agrees with the builder's lines:

- `surface_bare_soil.png`: even rust-brown grit. Reads as dry clay. Faint repeat bands near the horizon.
- `surface_rock.png`: smooth pale tan, almost no relief. It reads as sand, not as rock.
- `surface_gravel.png`: orange-red crust with flat stones. The most convincing of the three, and the colour of a desert.

**What it means:** the workflow is whole now: search, install, save twice, restart, and the asset is there. But none of the three framed surfaces looks like an Ohio hardwood forest as it is. All are warm red or tan. The parent material has a tint, which may be enough for soil and gravel. The rock needs a different pick, and four layers need surfaces the library does not hold yet.

**Not verified:** the look of any library surface beyond the three frames, since thumbnails are small blurred spheres. Whether the library's master material works as a landscape layer: a plane is not a landscape. The real repeat size of each scan: the 2 m is the builder's choice. Why the first save leaves material instances unsaved. Why the cliff reads 2,555 triangles after the restart against 3,980 in the first pass.

**Corrected on 2026-11-27 (D-030).** The surface table above is too narrow, and the fault is in this note's scope, not in the catalog. It limited the search to the owner's library and treated the rest as something the owner would have to add by hand. The Fab tool installs a free listing straight from a marketplace search. The "gap" rows are not gaps in what can be used. A new pass, x2c, searches the whole free Megascans catalog for all seven layers. Its result is in `.runs/x2c/` on the dev PC and will be written up in its own note.
