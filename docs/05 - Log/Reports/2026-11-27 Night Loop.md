---
updated: 2026-11-27
type: report
---
# Night loop, 2026-11-27: what to look at

**In one line:** the foundations are built and proven, the Unreal recipe ran for the first time and works, the long-term design is written, and the next real step waits on one answer: the first site.

## Look at these, in this order

About 15 minutes.

1. **The two pictures below.** The first terrain built by a script, and the trap that was found on the way.
2. **[[Validation]]**: the ladder table and the injected-faults table. This is the design for the validation loop.
3. **[[Roadmap]]**: the stages table, and the one change it proposes to the spec's order.
4. **[[Architecture]]**: "Four contracts that stay stable" and the slot table.
5. **"Needs a word" below.** Eight questions, a few words each.

To run things yourself:

| Command | Expect |
|---|---|
| `python tools/gate.py` | `PASS gate all - 67 tests, lint clean` |
| `python tools/ue-kit/uekit.py run tools/ue-kit/probes/noop.py` | `PASS uekit run` in about 13 s |
| `python tools/ue-kit/uekit.py editor`, then open `/Game/Sites/_probe/x3_b` | the terrain in the first picture. `editor --stop` closes it |
| open `data/flights/gopro_karma/out/preview.html` | a real flight with its telemetry |

## The pictures

A script made a level, built a 127 m landscape from a 16-bit height image, saved it, and a second process read it back. Collision view, seen from the south-west. The ground rises 20 m to the north and has a 10 m bump in its east half.

Built by the commandlet with rendering allowed. This is the form to use:

![[x3 collision with rendering.png]]

Built by the plain commandlet from the same image. The data is saved, but the terrain is flat, and opening the level in the editor does not repair it:

![[x3 collision plain commandlet.png]]

## Needs a word

| # | Question | Options, recommended first |
|---|---|---|
| 1 | The first site | Hocking Hills, Ohio. Or Jackson Forest, California. Or Looking Glass Rock, North Carolina |
| 2 | The wind note: which was meant | PCG, the placement framework. Or PVE, the tree editor. The research covers both ([[PVE and Wind]]) |
| 3 | The trees and wind experiment (x4). It turns on two experimental plugins, on a branch | go, or later |
| 4 | The Android file server plugin stays off in the project file (D-012) | yes, or revert |
| 5 | Take the flight stack out of milestone 2 and give it its own track | yes, or keep the spec's order |
| 6 | Lanes 1b to 1d once the site is picked. Python only, so they can run on loop | go, or wait |
| 7 | Lane 0c, the MCP tools of our own | go, or wait |
| 8 | A Fab sign-in, two minutes at the editor's Fab tab | when convenient |

Not urgent: a license for the repo, and the installs for C++ and PX4 (Visual Studio 17.14, Linux or WSL2).

## What landed, with evidence

| What | Evidence |
|---|---|
| The Unreal kit (lane 0b) | Run by the orchestrator: one PASS and four deliberate FAILs (a script that raises, no sentinel, a timeout with no process left, a second run refused). Lines in [[0b unreal kit]] |
| The landscape recipe (experiment x3) | Rerun by the orchestrator: `PASS ... heights ok, masks ok, merged ok, collision ok` with rendering, `FAIL ... merged FAIL, collision FAIL` without. Heights exact at 9 points, traces within 1.6 cm. [[x3 landscape probe]] |
| The frame maths (lane 1a) | `PASS gate all - 67 tests, lint clean` on main |
| A README and CI | The gate has run green on a clean machine for every push so far |
| The design | [[Architecture]], [[Roadmap]], [[Validation]], [[Third Party]] |
| Research | Eleven more notes, 24 in all: [[Research Index]] |
| Decisions | D-012 to D-015 in the [[Decision Log]] |

## What the research changed

- **The landscape build has one right form.** The commandlet with `-AllowCommandletRendering`. The plain commandlet looks like it worked and saves a flat level. Research had pointed at the other two forms.
- **A north-up image needs no flip.** Guessed before, measured now: the flipped order was off by 20 m.
- **Wind only moves skinned instances.** So trees that sway are grown with PVE and placed by PCG's Skinned Mesh Spawner. A script can export them, but probably cannot set their height or seed ([[PVE and Wind]]).
- **Ground masks come from rules, not a model.** Aerial imagery, canopy height and terrain, with a 30 m vegetation map for the biome. No open 1 m model has weights that can ship ([[Land Cover Mapping]]).
- **Validation has an honest limit.** No open data can measure the true accuracy of 1 m lidar terrain. The checks catch gross errors (a wrong datum, feet for metres, a flip, a shift), and the accuracy figure is inherited from the source.
- **Mesh Terrain is for gaps only.** An overhang, a cave, a scan seam. Its useful routes need small C++ wrappers ([[Mesh Terrain Deep Dive]]).
- **The level has to carry labels from the first build.** A class id on every scatter mesh and a surface type on every ground layer, or the scatter gets baked twice ([[Sensors and Labels]]).
- **The sun is a pure function.** Its position for a date, time and place belongs in the pipeline with a test. Checked by hand ([[Sun Sky and Weather]]).
- **PX4 needs Linux or WSL2, and no AirSim fork lists 5.9.** The bridge is a small C++ plugin of our own, after a first spike on PX4's built-in physics ([[PX4 with Unreal]]).

## Calls taken on the loop

Logged as D-011 asked. Each is open to review.

- The Android file server plugin was turned off in the project file (D-012). It edits the owner's file, so it is question 4.
- The four design notes are working targets, not decisions (D-014, D-015).
- A README and CI were added.
- Three research passes were added to the seven planned: PVE and wind after the owner's note, then sky and sensors.
- In review of x3: the verify probe now fails its run when a check fails, `run` takes a watchdog limit, and the ignore rules name the folders World Partition writes to.

## Not verified

- A real-size landscape (2017 vertices), a landscape material, Nanite. Only the 127-vertex fixture ran.
- Every research note that touches Unreal was read from source, not run. The Python names in the material, grass, water, PVE, sky and sensor notes are inferred.
- The kit's refusal while an editor is open was shown by its builder and not rerun.
- The terms pages of four data sources ([[Third Party]]), and the asset terms on machine learning (D-008).
- The reading of the wind note (question 2).
- The cost of the agents was not tallied. The four runs with known totals used about 610 thousand tokens.

## Parked

- Experiment x2, assets through Fab: waits on the sign-in.
- Lanes 1b to 1d, 0c and 2, and experiments x4 to x9: each waits on a go ([[Board]]).
