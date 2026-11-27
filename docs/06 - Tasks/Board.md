---
updated: 2026-11-27
---
# Board

Open work only. A finished item moves to the [[Devlog]] in the same turn. Rules: [[How We Work]].

Phase: setup is done on the Python side (environment, gate, example data). Milestone 1 is next and waits on question 2.

## Waiting on the owner

Eight questions, asked 2026-11-27. The first option is the recommendation ([[Architecture - Approaches]]).

1. **The C++ module.** Park it so Unreal Python lanes can start now, or keep it and update Visual Studio to 17.14 first. It blocks every Unreal lane until one is done.
2. **The first site.** The place an example flight was filmed (public, can live in git), or a site the owner names (kept out of git). The Zurich flight is the stronger pick: a 2.3 km street flight with ground truth, and Switzerland publishes 0.5 m terrain, buildings and imagery as open data.
3. **The flight stack** for SITL and replay: PX4, ArduPilot, Betaflight, or not yet.
4. **The frame-rate target** with collision on. The spec leaves it blank and the perf check needs a limit.
5. **Public wording.** "The owner" and paraphrased decisions, as applied now, or a different rule.
6. **The verification kit's home.** A folder in this repo, or its own repo now.
7. **The kit's base.** Python on Epic's agent tools tried as an MVP first, or lift DEEP's `ue.ps1` straight away.
8. **The session modes** table in [[How We Work]]: confirm or reword.

Also the owner's call: whether to download the full Zurich dataset (29.8 GB). The sample has the whole flight's sensor logs but only the first 350 video frames.

Taken as recommended unless the owner objects: the language split (call 1), two plugins (call 2), the three tiers of MCP tools (call 6), no bought import tool (call 10).

## Next, not started (each needs a go)

| Lane | What | Unreal | Blocked by |
|---|---|---|---|
| 1a | Grid and frame maths as pure, tested functions | no | nothing |
| 1b | Four fetch modules in parallel: elevation, land cover, canopy, vectors | no | question 2 |
| 1c | Process, package, validator, golden fixture | no | 1a, 1b |
| 1d | Report page where the layers line up. Milestone 1 demo | no | 1c |
| 0b | Kit MVP: one headless run under agent mode with the mutex and run record, then 5 deliberate failures | yes | questions 1, 6, 7 |
| 0c | MCP: client, three VerifyKit tools, smoke check | yes | 0b |
| 2 | Milestone 2: the level from the package, with its checks and frames | yes | 0b, 1c |

## Experiments queued

| Idea | Slot | Decided by |
|---|---|---|
| A `zurich_mav` reader: GPS, pose and ground truth from the CSV logs, with the GPS track drawn against the ground truth | flight log | the same track checks as the GoPro reader |
| `telemetry-parser` as a reader that covers GoPro, DJI, Sony, Insta360 and Betaflight in one | flight log | the GoPro sample read both ways, same numbers |
| Which headless form keeps a landscape edit: `-ExecutePythonScript` or the commandlet with rendering allowed | the kit | the saved level's heights read back, lane 0b |
| Epic's agent tools as the kit base, against lifting DEEP's `ue.ps1` | the kit | the 5 deliberate failures, lane 0b |

## Known

- Nothing in the research notes was run. Every Unreal claim comes from reading the 5.9 source.
- The Unreal project cannot build yet: the game module lost its `IMPLEMENT_PRIMARY_GAME_MODULE` line, and the dev PC's Visual Studio is 17.11 where UE 5.9 needs 17.14.
- The Unreal project folder is not committed yet. It gets its first commit once a harness can build it.
- The gate covers the Python side only. Tests that need downloaded data skip when it is absent, and the verdict line then says how many skipped.
- The Zurich contact sheet and track plot were made by a one-off script outside the repo. The `zurich_mav` reader replaces it.
- `preview.py` carries a file-level lint exemption for its long embedded lines. Move it to the project's lint config when that file is next touched.
- The landscape Python API is marked experimental for 6.0. The engine stays at 5.9.0.
- One Unreal process at a time on the dev PC, and the level build needs the GPU.
- `Site2Sim/Config/DefaultEngine.ini` holds an Android file server token the editor wrote. Harmless here, but a secrets scan will flag it.
- The project has ray tracing on. The first shader compile was slow, and it costs video memory on an 8 GB card.
- Epic's "8 km open world from survey data" guide would not load for an agent.
- Slice 2 (scan patches) has had no research beyond what the native splat plugin can do.
