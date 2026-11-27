---
updated: 2026-11-27
lane: x2
status: in progress. the owner signed in to Fab on 2026-11-27 in the afternoon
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
