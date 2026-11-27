---
updated: 2026-11-27
---
# Site2Sim: Start Here

This vault is the project's memory. Every session reads this note and [[Board]] first, and writes back what it learns. Open anything else only when the task touches it.

## Status right now (2026-11-27)

| | |
|---|---|
| What | One command turns a real site into a georeferenced Unreal 5.9 level a drone can fly in SITL. Spec: [[Spec Site2Sim]] |
| Phase | Setup is done on the Python side. Milestone 1 (data in hand) is next |
| Done | Research pass 1: [[Research Index]]. The `uv` environment, the gate, and the flight log slot with its first reader |
| Example data | Two public flights in `data/` (not in git): `data/README.md` |
| Direction | Landscape first: natural terrain before anything urban (D-007). Assets from Megascans through the Fab library (D-008) |
| Waiting | The exact first site, and a go for the next lanes: [[Board]] |
| Unreal project | Blueprint-only, committed as a baseline. C++ returns as a plugin when the sim slice needs it (D-009) |
| Repo | Public. Push is allowed. Unreal project in `Site2Sim/`, vault in `docs/`, pipeline in `pipeline/` |
| Engine | UE 5.9.0 (CL 60738873), launcher build |
| Gate | `python tools/gate.py` |

## Map of the vault

- **01 - Spec**: [[Spec Site2Sim]] and [[Research Site2Sim]]. The owner's two documents.
- **02 - Design**: [[Architecture - Approaches]], the recommended shape and the open calls.
- **03 - Research**: one recipe note per topic. Start at [[Research Index]].
- **04 - Workflow**: [[How We Work]], the desk and loop modes, lanes and the gate.
- **05 - Log**: [[Decision Log]], [[Devlog]].
- **06 - Tasks**: [[Board]].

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
