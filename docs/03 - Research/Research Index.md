---
updated: 2026-11-27
---
# Research Index

Research pass 1, 2026-11-27. Eleven agents read the UE 5.9.0 source on disk and the web. **Nothing was run**, so each note is evidence of what was read, and each ends with a "Not verified" list. The orchestrator's corrections sit in a review block at the top of each note.

| Note | The answer in one line | Checked by the orchestrator |
|---|---|---|
| [[UE 5.9 Landscape Import]] | Pure editor Python can create a landscape and import height and weight PNGs. Needs a real GPU, not `-nullrhi` | Yes: the header, `CreateLandscape` and the render checks |
| [[UE 5.9 Mesh Terrain and Splats]] | Both are experimental with thin scripting. Spike later, slice 1 stays on Landscape | No |
| [[UE 5.9 PCG Scatter]] | One hand-made graph reads landscape layers. Python triggers it. A commandlet bakes it per 256 m cell | No |
| [[UE 5.9 Buildings and Roads]] | Buildings: Geometry Script extrusion per tile. Roads: weight masks. Landscape splines cannot be scripted | No |
| [[Georeferencing and Frames]] | A site-centred transverse Mercator, X east, Y south, EGM2008 heights. Replay logs from lat, lon, alt | The arithmetic only |
| [[Geodata Rasters]] | Keyless COGs on AWS: GLO-30, 3DEP, WorldCover, Meta canopy v2. Window reads, never whole tiles | No |
| [[Geodata Vectors]] | Overture first with a pinned release, OpenStreetMap from a Geofabrik file for dropped tags | No |
| [[Buy vs Build]] | Build. TopoFetch has no scripting. Landscaping System is the only tool worth a trial | No |
| [[Verification Loop Research]] | Layers from pytest up to package and smoke. About 60% of DEEP's harness is generic | Yes: DEEP's harness has no mutex |
| [[MCP Toolset Catalogue]] | Seven core toolsets cover most checks. Eight gaps need our own tools | Yes: the server and 83 toolsets are already on in this project |
| [[Agent Iteration and Custom Tools]] | MCP tools in pure Python. Epic ships agent tools and an agent mode. Warm editor for speed, cold run for proof | No |
| [[Flight Example Data]] | Zurich Urban MAV sample (frames, GPS, pose, IMU, 279 MB) for a real replay. GoPro Karma sample (4 MB) for a first parser test | The GoPro sample list and license, by API |
| [[Landscape Flights and Sites]] | Three first-site candidates with 1 m terrain (Ohio, California, North Carolina). A public PX4 forest flight log and a forest video with telemetry as replay examples. No open flight over natural terrain was found in the US | No |
| [[Landscape Look]] | 8 paint layers with masks baked from terrain rules, Megascans through the Fab toolset, PCG by layer weight with a runtime grass tier. An early report with gaps | Yes: the Fab toolset's search and install tools, and that it was registered in this project's editor |

## What changes the spec

The spec is the owner's ([[Spec Site2Sim]]). These are proposals, not edits.

- **Coordinate frame.** The spec says "one projected frame". Make it a transverse Mercator centred on the site. UTM costs up to 1 m at a 5 km edge.
- **"Whole-number origin"** is only a doc comment in the plugin. A site-centred frame has origin 0, 0 anyway.
- **TopoFetch** can be struck: no command line, live fetch, no 5.9 build. Neither bought tool lists 5.9.
- **OpenTopography** is not needed. The same data is keyless on AWS.
- **Canopy height v2** maps are CC BY 4.0. The DINOv3 license covers only the model weights.
- **Biome Core** has no scripting surface. Plain PCG does the job.
- **Unreal MCP** is on by default in 5.9.0, so it is a tool to use, not a feature to switch on.
- **Headless** needs a GPU. "Runs headless" holds, "runs without a graphics card" does not.

## Still open after pass 1

- Which headless form keeps a landscape edit: `-ExecutePythonScript`, or the commandlet with rendering allowed. The first Unreal experiment.
- Whether a north-up image needs `bFlipY`.
- The real cost of about 1 million scatter instances on 8 GB.
- Epic's "8 km open world from survey data" guide would not load for an agent.
- The spec's slice 2 questions (splat renderer, labels, lighting, registration, seams) were not researched.
