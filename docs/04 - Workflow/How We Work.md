---
updated: 2026-12-06
---
# How We Work

One orchestrator session plans, briefs, gates and merges. Fresh agents do the work, one task each. The general rules live in the owner's own Claude Code setup (skills named `orchestrate`, `dispatch` and `prove`). This note holds only what is specific to Site2Sim.

## Two modes

The owner wants building to run autonomously for rapid iteration, and wants to understand how it is being built when at the desk ([[Decision Log]], D-001).

| | Desk | Loop |
|---|---|---|
| When | The owner is talking in the session | The owner says run on loop |
| Aim | The owner understands how it is being built | Rapid iteration with nobody watching |
| Explaining | The why, the alternatives and the industry standard, in a few plain lines | None in chat. It goes in the lane note and the [[Devlog]] |
| Small calls | Offer a few-word choice | Take the recommended option, log it in the [[Decision Log]] as "taken in loop", keep going |
| Ask-first calls | Ask | Park under "Waiting on the owner" on the [[Board]] and work on something else |
| Pace | One step, then show the result | Tick through the Board until it is empty or blocked |
| Evidence | A command, a page or frames to open now | Run records, and one report when the owner is back |
| Anything visual | Frames to the owner before it merges | Stays on its lane branch with the frames ready |

The table is a first reading and the rows are not confirmed yet.

Ask-first calls: a new lane, a change of direction, an install, an engine or tool version change, a new remote, deleting human work, publishing, spending money.

## Lanes here

- A lane starts only on the owner's go, with a lane note in `docs/05 - Log/Lane Notes/<lane>.md`.
- Each builder works in `.wt/<lane>` on its own branch.
- **Python lanes can run in parallel.** They need no Unreal, so the pipeline is where most iteration happens.
- **Unreal lanes run one at a time.** The dev PC runs one Unreal process, and the level build needs the GPU. If the editor is open, the Unreal slot is taken.
- Binary assets (`.uasset`, `.umap`) have one writer at a time and go through Git LFS.
- Generated levels are build outputs. They are rebuilt from a site package and never committed.
- The owner judges a level by flying it. Hand over the project, the level, and a camera to Pilot that reaches the work.
- A fresh session per block of work, a handoff at each milestone, and agent effort no higher than the work needs.

## Experiments

An idea is tried as one new module in one slot, on its own branch. The gate runs the same checks on it and on the current module. The owner picks on the numbers and frames. Keeping it is changing a default, dropping it is deleting a file ([[Architecture - Approaches]], "Modules: slots and providers").

## The gate

`python tools/gate.py`, built first and proven with deliberate failures. Its layers are in [[Architecture - Approaches]].

A research note is evidence of what was read, not of what works. Its claims are traced in the source before anything is built on them.

**A mistake becomes a check (D-068).** When a mistake is found, the fix comes with a lint or a test that would have caught it, where one makes sense. It is trusted after one true PASS and one true FAIL. A mistake with no sensible check is named as one in the [[Devlog]].

## The run record

Every gate run writes one JSON record under `.runs/` (machine-local, not in git), and a summary goes in the [[Devlog]].
