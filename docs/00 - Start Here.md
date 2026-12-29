---
updated: 2026-12-08
---
# Site2Sim: Start Here

This vault is the project's memory. Every session reads this note and [[Board]] first, and writes back what it learns. Open anything else only when the task touches it.

## Status right now (2026-11-30)

| | |
|---|---|
| What | One command turns a real site into a georeferenced Unreal 5.9 level. Spec: [[Spec Site2Sim]]. The spec's flight side is parked for now (D-016) |
| Phase | Stage 1, data in hand, is built on the first site: Hocking Hills, Ohio (D-016). The package holds terrain, layers, ground masks, trees and the engine's files, with 35 checks. Stage 2, the level, has five steps on main, all built in the owner's project: the real terrain ([[2a terrain level]]), the ground material from seven Megascans surfaces ([[2b ground material]]), the light with Lumen and a real sky ([[2c lighting]]), the ground scatter on a 256 m patch ([[2d scatter]]), and every tree of the site as a PVE oak ([[2e trees]]). Every paint weight and tree place reads back exactly. Order: [[Roadmap]]. On the pipeline since: nature rules for cliff trees ([[n1 nature cliffs]]), a shared world anchor ([[g1 world anchor]]) and a land-use rule file ([[r1 land use rules]]), species by landform behind a switch ([[n2 nature species]]), and a judge of tree form with bands from every Quixel tree ([[tf tree form]]). Since the night of 2026-11-30: four ground score layers ([[gp ground plants]], step 1) and one tree per crown from the canopy, 92,020 trees with a closed canopy ([[tc tree crowns]]) |
| Done | Two research passes: [[Research Index]]. The `uv` environment, the gate with CI, the Unreal kit, the frame maths, the flight log slot with its first reader, the fetch modules ([[1b fetch]]), and the site package with its validator and the first two validation rungs ([[1c package]]). Research on 2026-11-29 for nature's rules: [[Tree Form Rules]], [[Species by Landform]], [[Forest Structure Rules]], [[Gorge Walls and Recess Caves]], [[PVE Growth Data]], [[PVE Craft]]. Every free Quixel tree installed and its bones dumped: [[Quixel Tree Library]] |
| Design | The target: [[Architecture]]. The proof: [[Validation]]. Outside software: [[Third Party]] |
| Latest report | [[2026-12-08 Night Run]]: a realism look at the leaf level by measure, with the fixes built behind names and none run in Unreal yet. Before it, the Devlog of 2026-12-06: the ground work is on main, with the surface on by default and the leaf floor proven on a fixture. Its last entries are the site step of 2026-12-07, the leaf floor on a site level, and the grass step that reruns alone. Before it: the Devlog of 2026-11-30 and [[2026-11-29 Night Run]] |
| Example data | Two public flights in `data/` (not in git): `data/README.md` |
| Direction | Generation only for now, no flight stack (D-016). Landscape first: natural terrain before anything urban (D-007). Trees from PVE, other assets from Megascans through the Fab library (D-008, D-016) |
| Next | The Unreal queue of the realism look, once the one Unreal slot is free: the light, the floor's colour, then the understory, each with a frame read against real photos ([[rl realism look]], D-073). Ideas with no go are in [[Later]]. Before it: the owner's look at the leaf floor's level, `/Game/Sites/hocking_hills_leaf/hocking_hills_leaf` (D-072: the open tile of 11 parts with the pull by distance, placed from the package's leaf litter cover map, behind switches that are off by default, ten tuning names). The grass step reruns alone now, so a tweak is one command of about 110 s and a frame. Then tuning ([[gg geometry ground]]). Calls are on the [[Board]] |
| Unreal project | Blueprint-only, committed as a baseline. The real-size landscape builds from the package by one command ([[2a terrain level]]). The PVE and wind plugins and Nanite foliage are on (D-028). C++ returns as a plugin when the sim slice needs it (D-009) |
| Repo | Public. Push is allowed. Unreal project in `ue/`, vault in `docs/`, pipeline in `pipeline/` |
| Engine | UE 5.9.0 (CL 60738873), launcher build |
| Gate | `python tools/gate.py`. Unreal runs go through `python tools/ue-kit/uekit.py` |
| Try it | From `pipeline/`: `uv run python -m site2sim fetch ../examples/hocking_hills.json`, then `process` with the same file, then `validate ../sites/hocking_hills`, then `report ../sites/hocking_hills` and open `sites/hocking_hills/report/index.html`. The level, from the repo root with the editor closed: `python tools/site2sim-ue/s2sue.py build sites/hocking_hills --level /Game/Sites/hocking_hills/hocking_hills`, then the same with `check` |

## Map of the vault

- **01 - Spec**: [[Spec Site2Sim]] and [[Research Site2Sim]]. The owner's two documents.
- **02 - Design**: [[Architecture]] (the target), [[Roadmap]] (the order), [[Validation]] (the proof), [[Third Party]] (outside software), and [[Architecture - Approaches]] (the first calls and their state). [[Closer Layer - Approaches]] is the open pick on the layer after the height map, and [[Scatter Step - Approaches]] the open pick on the ground scatter, and [[Realistic Ground - Approaches]] the open picks on the whole ground layer, and [[Ground Cover Technique - Approaches]] the open picks on how the ground gets covered (D-062).
- **03 - Research**: one recipe note per topic. Start at [[Research Index]].
- **04 - Workflow**: [[How We Work]], the desk and loop modes, lanes and the gate.
- **05 - Log**: [[Decision Log]], [[Devlog]], lane notes, and reports for the owner under `Reports`.
- **06 - Tasks**: [[Board]], [[Experiments]] for the queued experiments, and [[Known]] for traps and what is not verified.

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
