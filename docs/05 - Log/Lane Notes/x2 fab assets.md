---
updated: 2026-11-27
lane: x2
status: done on 2026-11-27. a pass with one gap: the two scans did not stay on disk
---
# Experiment x2: assets through Fab library search

**The ask:** go given by the owner on 2026-11-27. Megascans is the starting asset source, found through Fab library search (D-008).

**The question:** can an agent find and install the owner's Megascans assets with no hand clicking, and what does an installed tree, rock and ground surface look like on disk?

## What exists

Read from the engine on 2026-11-27, nothing run yet ([[Landscape Look]]):

- The Fab toolset exposes MCP tools on a running editor: `SearchFabMyLibrary`, `GetFabListingDetails`, `InstallFabListing`, `SearchFabListings`, `FabSignIn` (`Engine/Plugins/Fab/Source/FabToolset/Private/FabToolset.h`).
- The toolset was registered in this project's editor on 2026-11-27.
- `InstallFabListing` returns at once. The download finishes later, so a script has to watch the content folder.
- Generic imports land under `/Game/Fab`. Where a Megascans pack lands is not confirmed.

## Steps

1. The owner signs in to Fab once in the editor's Fab tab and accepts its license. Only a person can do this.
2. Open the editor through the kit's `editor` command, with the MCP server on, and call the Fab tools through the kit's `mcp` verb.
3. Search the library for three things that fit the first site, a hardwood forest park in Ohio: a broadleaf tree, a sandstone rock or boulder, a forest-floor ground surface. Keep the raw search results. (The first version of this note said a conifer, written before the site was picked.)
4. Install one of each. Poll `ue/Content/Fab` until the files stop changing.
5. Read what landed with editor Python: asset paths, classes, Nanite on or off, LOD count, material type, size on disk.
6. Add one ignore line per installed pack folder, with no trailing slash.

## Decided by

The listed files and their mesh settings. A pass is three assets installed with no hand clicking after the sign-in.

## Not in this experiment

Choosing the final asset set, the ground material, PCG placement.

## Stop clause

Stop and report if the toolset asks for a sign-in again, if an install needs a click, or if a download passes 2 GB.

## Result

Run on 2026-11-27 in the owner's project, through the kit's `editor` and `mcp` verbs. The raw replies are in `.runs/x2-fab/` on the dev PC.

**Verdict against "Decided by":** a pass, with one gap. Three listings were found and installed with no hand clicking, and the sign-in held across an editor restart. Two of the three did not stay on disk.

| | Rock | Ground | Tree |
|---|---|---|---|
| Title | Desert American Rock Cliff Sandstone Large 03 | Forest Mediterranean Ground Leafy Mixed Medium 01 | Megaplants: English Oak |
| Seller | Quixel Megascans | Quixel Megascans | Quixel Megaplants |
| Listing id | `5245eca2-3aa4-4262-92c6-a02efbbc62b8` | `aa7eda4e-e4fe-4f23-977d-60ffb9bde91e` | `83642c38-7661-4df1-8629-0422e1898d26` |
| Format asked for | `gltf`, then the file `ue_mid` | `gltf`, then the file `ue_mid` | `unreal-engine`, with `engineVersion` `UE_5.8` and `distributionMethod` `asset_pack` |
| Landed | under `/Game/Fab/Megascans/3D/` | under `/Game/Fab/Megascans/3D/` | `/Game/Megaplant_Library/Tree_English_Oak/`, not under `/Game/Fab` |
| On disk | no, in the editor's memory only | no, in memory only | yes, 57 files, 200,919,229 bytes |
| Seconds | about 110 | about 70 | about 30 |
| What it is | one static mesh, Nanite on, 1 LOD, 3,980 triangles, 60 x 35 x 90 m, one material instance with three 2048 textures | one static mesh, Nanite on, 3,610 triangles, 174 x 78 x 15 cm. A patch of debris, not a tiling surface | a Procedural Vegetation asset, a grower preset, a wind settings asset, and four whole trees as skeletal meshes of about 17 m with bark and foliage slots, Nanite on |

**How an install goes, found by trying:**

- A Megascans 3D scan has one install format, `gltf`. The first call answers "choose a file" with four sizes (raw, high, mid, low) and downloads nothing. A second call with the same arguments plus the file's id starts the import. The sizes in bytes are not stated anywhere, so `mid` was taken to stay far from the 2 GB stop.
- A Megaplants pack installs as `unreal-engine` and needs an engine version and a distribution method. Its listing names 5.8 only, and it installed in 5.9.0.
- The first install also brings Fab's own master materials: 68 files, about 10 MB, under `ue/Content/Fab`.

**What it means:**

- **The workflow works.** After one sign-in by the owner, an agent can search the library, install and inspect with no click.
- **The tree is the find.** The oak is a ready PVE asset with wind settings and four skeletal trees. That is the owner's first choice for trees (D-016), already grown. Experiment x4 can start from this pack instead of growing a tree by script.
- **Scans need a save step.** The two scans were imported into the editor's memory and were gone when it closed. This run was told to save nothing in the owner's project, so whether a save keeps them is not tried. It is the owner's call.
- **The ground pick was wrong for the job.** A landscape needs tiling surfaces, and this was a 3D patch of leaves. The library listed 24 materials: the right pick is among those, or has to be added to the library by the owner.
- **The library is small:** 24 materials and a few dozen models. Corrected by the second pass on 2026-11-27: that was one page. The library holds 1,698 listings, 53 of them materials ([[x2b assets second pass]]).

**Side effects, both handled:**

- The editor wrote a default asset-preview profile into the tracked `ue/Config/DefaultEditor.ini`. The file was restored. It will come back whenever an asset preview opens.
- The packs landed in `ue/Content/Fab` and `ue/Content/Megaplant_Library`. Both now have an ignore line.

**Not explained:** the first editor of the run exited cleanly between two calls, and the run started a second one. The log shows an ordinary exit and no cause.

**Not verified:** the trees' triangle counts and how they look (no frame was taken), whether a saved scan survives a restart, the high and raw file sizes, and whether Fab's master material works on a landscape.
