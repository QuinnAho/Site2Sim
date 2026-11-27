---
updated: 2026-11-27
---
# Decision Log

Newest last. A changed decision gets a new entry, and the old one is marked superseded, never deleted. Decisions are written in plain words. The owner's exact words are kept in private notes.

## D-001 Kickoff choices

- **Status:** decided by the owner, 2026-11-27.
- **What was decided:** build mode, with two session modes. On loop, agents build autonomously for rapid iteration. At the desk, the owner wants to understand how it is being built ([[How We Work]]). Commits are lowercase and casual with no co-author line. Push is allowed after a secrets scan. The vault is `docs/`, and the spec and research docs live in `docs/01 - Spec/`.
- **Challenged:** nothing.
- **Left out on purpose:** teach mode.
- **Fallback:** none needed.

## D-002 A generic verification loop, with MCP tools

- **Status:** required by the owner, 2026-11-27. The design is in [[Architecture - Approaches]].
- **What was decided:** the project gets a solid verification loop, and it is built generic enough to reuse in other Unreal projects. An extensive set of MCP tools is part of the loop, not an extra.
- **What it changes:** the gate is built before any feature, as a kit with no Site2Sim names in it. The project's own checks plug into it.
- **Challenged:** nothing.
- **Left out on purpose:** where the kit lives outside this repo.
- **Fallback:** lift the harness script from the owner's earlier Unreal project, DEEP.

## D-003 The language split is chosen for agent iteration

- **Status:** asked by the owner, 2026-11-27. A recommendation is written and the pick is open ([[Architecture - Approaches]], call 1).
- **What was decided:** Blueprint, C++ and Python are each given a job by how fast an agent can change, run and prove something in them, not by habit.
- **Challenged:** nothing yet.
- **Left out on purpose:** nothing.
- **Fallback:** none needed.

## D-004 Modular, so an idea is an MVP and then a decision

- **Status:** required by the owner, 2026-11-27.
- **What was decided:** the codebase stays modular enough that an idea can be built as a small MVP, verified, and then kept or dropped without tearing anything apart. Trying several implementations quickly is a deliberate use of agents.
- **What it changes:** every pipeline stage and every Unreal build step is a slot with swappable modules, one file each. A variant run changes one slot, the gate runs the same checks on both, and the owner picks on numbers and frames ([[Architecture - Approaches]], "Modules: slots and providers"). The [[Board]] keeps an experiments table.
- **Challenged:** nothing. One stated limit: the site package schema does not change casually, because it is the seam every module relies on.
- **Left out on purpose:** a plugin framework or automatic module discovery. A plain registry with one line per module is enough.
- **Fallback:** none needed.

## D-005 The repo is public and stays generic

- **Status:** decided by the owner, 2026-11-27.
- **What was decided:** nothing personal and no employer reference goes in the repo. The content stays generic.
- **What it changes:** the docs say "the owner". Decisions are paraphrased here and the exact words stay in private notes. Machine details, account names and local user paths are left out. Commits use a GitHub no-reply address. The first commit was rewritten before the first push, so the remote history never held the removed text. A local pre-push hook scans outgoing commits against a private term list.
- **Challenged:** nothing.
- **Left out on purpose:** making the repo private. That stays the owner's option.
- **Fallback:** make the repo private.

## D-006 Set up dependencies, and keep a real flight as example data

- **Status:** decided by the owner, 2026-11-27.
- **What was decided:** set up the project's dependencies, and add a data folder holding real drone footage with sensor data to use as an example.
- **What it changes:** `uv` manages the Python environment (call 3 of [[Architecture - Approaches]]). `data/` holds downloaded example flights and is ignored by git. Each example has a small manifest with its source and license.
- **Challenged:** nothing.
- **Left out on purpose:** updating Visual Studio. It is a large install on a nearly full system drive and was not named.
- **Fallback:** a plain venv with pip.
