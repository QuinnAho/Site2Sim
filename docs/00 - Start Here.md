---
updated: 2026-11-28
---
# Site2Sim: Start Here

This vault is the project's memory. Every session reads this note and [[Board]] first, and writes back what it learns. Open anything else only when the task touches it.

## Status right now (2026-11-28)

| | |
|---|---|
| What | One command turns a real site into a georeferenced Unreal 5.9 level. Spec: [[Spec Site2Sim]]. The spec's flight side is parked for now (D-016) |
| Phase | Stage 1, data in hand, is built on the first site: Hocking Hills, Ohio (D-016). The package holds terrain, layers, ground masks, trees and the engine's files, with 35 checks. Stage 2, the level, has two steps on main: the real terrain, built in the owner's project and read back exactly ([[2a terrain level]]), and the ground material from seven Megascans surfaces ([[2b ground material]]), built there too. Order: [[Roadmap]] |
| Done | Two research passes: [[Research Index]]. The `uv` environment, the gate with CI, the Unreal kit, the frame maths, the flight log slot with its first reader, the fetch modules ([[1b fetch]]), and the site package with its validator and the first two validation rungs ([[1c package]]) |
| Design | The target: [[Architecture]]. The proof: [[Validation]]. Outside software: [[Third Party]] |
| Latest report | [[2026-11-27 Stage 1]]: the data side built for the first site, with pictures. Before it: [[2026-11-27 Night Loop]] |
| Example data | Two public flights in `data/` (not in git): `data/README.md` |
| Direction | Generation only for now, no flight stack (D-016). Landscape first: natural terrain before anything urban (D-007). Trees from PVE, other assets from Megascans through the Fab library (D-008, D-016) |
| Waiting | The lighting step is built on branch `light` ([[2c lighting]]) and the scatter step on branch `scatter` ([[2d scatter]]). A fix to the landscape's merged paint weights runs on `scatter`, then both merge on the orchestrator's proof (D-037). Trees wait for a yes. The owner's call on trees before the scatter, a go or later on three follow-ups for the ground's look (D-034), and a few older calls: [[Board]] |
| Unreal project | Blueprint-only, committed as a baseline. The real-size landscape builds from the package by one command ([[2a terrain level]]). The PVE and wind plugins and Nanite foliage are on (D-028). C++ returns as a plugin when the sim slice needs it (D-009) |
| Repo | Public. Push is allowed. Unreal project in `ue/`, vault in `docs/`, pipeline in `pipeline/` |
| Engine | UE 5.9.0 (CL 60738873), launcher build |
| Gate | `python tools/gate.py`. Unreal runs go through `python tools/ue-kit/uekit.py` |
| Try it | From `pipeline/`: `uv run python -m site2sim fetch ../examples/hocking_hills.json`, then `process` with the same file, then `validate ../sites/hocking_hills`, then `report ../sites/hocking_hills` and open `sites/hocking_hills/report/index.html`. The level, from the repo root with the editor closed: `python tools/site2sim-ue/s2sue.py build sites/hocking_hills --level /Game/Sites/hocking_hills/hocking_hills`, then the same with `check` |

## Map of the vault

- **01 - Spec**: [[Spec Site2Sim]] and [[Research Site2Sim]]. The owner's two documents.
- **02 - Design**: [[Architecture]] (the target), [[Roadmap]] (the order), [[Validation]] (the proof), [[Third Party]] (outside software), and [[Architecture - Approaches]] (the first calls and their state). [[Closer Layer - Approaches]] is the open pick on the layer after the height map, and [[Scatter Step - Approaches]] the open pick on the ground scatter.
- **03 - Research**: one recipe note per topic. Start at [[Research Index]].
- **04 - Workflow**: [[How We Work]], the desk and loop modes, lanes and the gate.
- **05 - Log**: [[Decision Log]], [[Devlog]], lane notes, and reports for the owner under `Reports`.
- **06 - Tasks**: [[Board]], and [[Known]] for what is known and not verified.

## Rules for whoever writes here

- This repo is public. No personal names, employer names, emails, machine names or local user paths. Say "the owner".
- One fact, one place. Link to it instead of copying it.
- Absolute dates. Say what was run and what was only read.
- A decision goes in the [[Decision Log]], in plain words. A changed decision gets a new entry.
- The Board holds open work only. Finished items move to the Devlog in the same turn.
- No secrets, keys, or real site coordinates anywhere in the repo.

## Session start and end

1. Start: this note, then [[Board]].
2. End: update the Board, add a few Devlog lines, and fix the status table above if it changed.
