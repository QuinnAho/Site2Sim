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

## D-007 Landscape first, and the second round of answers

- **Status:** decided by the owner, 2026-11-27.
- **What was decided:**
  1. Start with mostly natural landscape. Houses and urban scenes are harder and come later.
  2. The C++ module is removed from the project for now.
  3. The verification kit is built on Epic's own agent tools.
  4. No flight stack yet. PX4 is the likely one.
  5. The desk and loop modes are confirmed as a standing rule.
  6. The full Zurich dataset is not downloaded. It is one flight through the same city streets, so it adds no new environment.
- **What it changes:** the first site is a natural US landscape with 1 m lidar terrain. Buildings and roads drop to simple stand-ins for a later slice. The Unreal project is Blueprint-only again and was committed as a baseline. Lane 0b is unblocked. The next flight log reader is PX4's log format.
- **Challenged:** nothing. The research points the same way ([[Architecture - Approaches]], "Landscape first").
- **Left out on purpose:** an urban first site, and the Zurich replay demo.
- **Fallback:** the Zurich sample stays in `data/` as an urban example for later.

## D-008 Assets come from Megascans, found through the Fab library

- **Status:** decided by the owner, 2026-11-27.
- **What was decided:** Megascans is the starting asset source, since the library is free to the owner, and Fab library search is the workflow for finding and adding assets.
- **What it changes:** assets are searched and installed through the engine's Fab toolset, which exposes library search and install as MCP tools on a running editor ([[Landscape Look]]). They land under `ue/Content/Fab`, which stays outside git like every third-party pack. Ground textures that must live in this public repo come from CC0 sources.
- **Challenged:** one point is flagged, not blocked. The Fab license text the research could read has no clause on machine learning or synthetic data. The claim that Megascans may be used to train AI models rests on a press quote of a vendor announcement. It matters only if rendered images are later used as training data.
- **Left out on purpose:** buying assets.
- **Fallback:** the engine's own sample trees from the Procedural Vegetation Editor, and CC0 assets.

## D-009 Where C++ comes back, and build tools

- **Status:** recommendation given on the owner's request, 2026-11-27. The owner is fine with setting up build tools.
- **What was decided:** C++ is worth it in three places only: runtime sim code (the drone, its sensors, the flight stack bridge), single engine gaps that Python cannot reach, and build-time hot loops that measuring shows are too slow. Everything else stays in Python ([[Architecture - Approaches]], call 1).
- **What it changes:** when the first of those arrives, C++ comes back as a plugin with a runtime module and a small editor module, not as a project game module. Visual Studio 2022 needs to be at 17.14 with the C++ game workload and the Windows 11 SDK 26100 before that.
- **Challenged:** nothing.
- **Left out on purpose:** doing the Visual Studio update now. Nothing in the landscape slice needs it.
- **Fallback:** none needed.

## D-010 Go on three lanes, and no frame-rate limit yet

- **Status:** decided by the owner, 2026-11-27.
- **What was decided:** a go for lane 1a (grid maths), lane 0b (the Unreal kit) and experiment x2 (assets through Fab). The owner asked why collision matters when the work is only an environment.
- **What it changes:** the frame-rate target is dropped as an open question. Frame time is measured and recorded with no pass or fail limit until the sim slice sets one. Collision stays as it comes: free on the landscape, a per-asset switch on scatter.
- **Challenged:** nothing.
- **Left out on purpose:** a perf gate.
- **Fallback:** none needed.

## D-011 A night on loop

- **Status:** decided by the owner, 2026-11-27, before going offline.
- **What was decided:** keep going unattended. Set the architecture up for the long term with good enterprise practice, think about how the project evolves, research what exists and what works for each stage (Mesh Terrain as a way to fill gaps, third-party software, the validation loop), use agents at fitting effort, and leave a note on what to look at.
- **What it changes:** loop mode for the night ([[How We Work]]). Inside the go: lanes 1a and 0b, the landscape probe that belongs to 0b, experiment x2 if the Fab toolset is already signed in, research, the long-term architecture, and repo setup that is documentation or checking (a README, continuous integration for the gate).
- **Challenged:** nothing.
- **Left out on purpose:** lanes 1b to 1d, 0c and 2, which wait for the first site and a go. Any install, the Visual Studio update, a license for the repo, anything that costs money.
- **Fallback:** none needed.
