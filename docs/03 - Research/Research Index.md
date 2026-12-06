---
updated: 2026-11-29
---
# Research Index

Research passes on 2026-11-27: eleven notes at kickoff, two more that morning, eleven on the night loop, one that evening on the closer layer, and one on Epic's dense sample projects (D-024). The agents read the UE 5.9.0 source on disk and the web. **They ran nothing in Unreal**, so each note is evidence of what was read, and each ends with a "Not verified" list. The orchestrator's corrections sit in a review block at the top of each note.

| Note | The answer in one line | Checked by the orchestrator |
|---|---|---|
| [[UE 5.9 Landscape Import]] | Pure editor Python can create a landscape and import height and weight PNGs. Needs a real GPU, not `-nullrhi` | Yes, and run: experiment x3 proved it on a fixture and corrected three points |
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
| [[Enterprise Prior Art and Standards]] | The field splits into offline bakers and streamers. Site2Sim is a baker with a clean contract. Borrow a provenance record, hashes, source and license per layer, standard formats and a quality report | No |
| [[Validation Research]] | Six checks from terrain error up to a replayed flight, and five rules for keeping agent-built work honest. No standard says how close a sim must be | No. Half of it is thin |
| [[Mesh Terrain Deep Dive]] | Keep the base on Landscape. Mesh Terrain is for an overhang, a cave or a scan seam, and its useful routes need small C++ wrappers | No |
| [[Closer Layer from Drone and Car Imagery]] | Photogrammetry from the owner's own flights, placed by camera positions and a fit to the lidar terrain, joined as a Nanite mesh over a landscape hole. No open street imagery inside the first site. Many of the newer models have non-commercial weights | No. Read only. Options in [[Closer Layer - Approaches]] |
| [[PCG in Dense Sample Projects]] | Both samples bake in the editor. The old City Sample is Houdini and a rule processor, and the newer City Sample PCG level is real PCG on a 128 m grid with a forest step and Megaplants trees. Electric Dreams gives the assembly route and no numbers | No. Neither sample was opened |
| [[Electric Dreams PCG Graphs]] | The 18 sample graphs load clean in 5.9. Parameters live on actor blueprints, not on the graphs. Stored scatter: 0.007 tree and 0.125 clutter points per m2, 2.1 million instances in the full level | Run by experiment x10: loaded and dumped, nothing generated |
| [[PX4 with Unreal]] | PX4 as its own process, an Unreal C++ plugin on its simulator interface in lockstep. First spike on PX4's own physics. No AirSim fork lists 5.9 | No |
| [[Terrain Tools]] | numpy and WhiteboxTools for terrain derivatives, lidar read without PDAL, keyless USGS water. No invented detail on a site used for replay | No. Its live requests were run by the agent |
| [[Land Cover Mapping]] | Ground masks from rules on aerial imagery, canopy height and slope. A 30 m vegetation map gives the biome. No open 1 m model has weights that can ship | No. Its three live requests were run by the agent |
| [[Landscape Material Grass and Water]] | One material with 8 weight-blended layers on shared samplers. Grass types first, a water plane first, no collision on small scatter | No |
| [[Ground Blending State of the Art]] | Height blend already keeps the masks. Try macro noise after the blend, a noisy band shaped by w(1-w), then stochastic sampling on grass and leaves. Epic's Rural Australia uses a shared distant overlay | No |
| [[PVE Tree Variety]] | The PCG toolset's JSON setter very likely sets the Grower's seed, height and cycles with no C++. Engine ships 2 sample trees and 10 presets. Fab has maple, beech, aspen, hazel, spruce, no hemlock or hickory | No, nothing run |
| [[PVE and Wind]] | Trees grown in the engine can be exported by script. Wind only moves skinned instances. It guessed a script cannot set height or seed, and lane v1 set both | Partly, and run: experiment x4 placed the trees, exported one, set a height, and corrected several names |
| [[Sensors and Labels]] | Scene captures for camera and depth, a stencil value per scatter class, ground classes from a raster lookup, ranges by line trace. The engine has no fisheye lens | No |
| [[Sun Sky and Weather]] | The sun position is a pure function for the pipeline. Five sky actors, manual exposure, and keyless hourly airport weather for a past date | Yes: the worked sun position and the light rotation, by hand |
| [[Geo Plugin Prior Art]] | How Landscaping System, Cesium, TopoFetch and Real World Terrain do it, three ideas to take, and what Fab's license says about free Quixel in a paid plugin | No. Read only, the full Fab EULA was not fetched |
| [[NWIRO Prior Art]] | An editor AI agent with a real-elevation landscape tool. No source, resolution or checks named. Trees are scattered from the user's meshes by prompt. Take the place-name prompt and a user heightmap input | No. Read only, vendor claims |
| [[Nanite Displacement and Tessellation]] | 5.9 has no world-space option: displacement runs in local space, so walls of the 100/100/25 landscape get 4x. Mask by slope, turn fade on, keep gravel at 4 cm, others at 0. `r.Nanite.AllowTessellation` is not in the 5.9 source. Epic still calls it experimental | No, nothing run |
| [[PVE Growth Data]] | The engine's sample trees are plain JSON grown in Houdini, with their settings kept: gravity 2.5 to 4.3 against the Grower's 9.8. Python cannot read a growth data asset, so packs are read through their trees' bones | Yes: the gravity values, from the files |
| [[Quixel Tree Library]] | All 48 free Quixel tree listings installed: 216 skeletal trees in 39 Megaplants folders and 162 static meshes in 4 older packs, each tree's bones dumped. No black locust pack exists | Run, not read: installed and counted in the owner's project |
| [[Ground Plants Library]] | About 70 free Quixel listings for the ground layer: ferns, mosses, grasses, sedge, forbs, creepers, saplings. Gaps: Christmas and maidenhair fern, trillium, mayapple, spicebush, rhododendron | Read, not run: fab.com search pages, 4 listing pages opened |
| [[Dynamic Grass and Ground Cover]] | The 5.9 routes for dense cover (grass types, PCG GPU runtime in Beta, Nanite Foliage Experimental), wind and downwash bend, shipped-game tricks. Grass types plus our PCG branch for this site | Read, not run |
| [[Ground Surface Realism]] | Anti-tiling, macro and distance variation, wetness and moss as value changes, litter, talus and stream stones as meshes. Epic bug UE-367789 matches our Z-scale displacement fault. Black Hand Sandstone's colours | Read, not run |
| [[Ground Placement from Site Data]] | Light, wet, steep and open-ground scores from the layers we have, plus soils and wetlands as bounds. NAIP cannot see the floor under a closed canopy. No Hocking Hills cover numbers exist | Read, not run |
| [[Crown Delineation from Canopy Height]] | Marker watershed on a smoothed CHM with a saddle merge and a 0.25 h radius cap. scipy's `watershed_ift` floods on neighbour differences, so it fails on a CHM (tested on a synthetic grid): use scikit-image. The 2021 leaf-off QL1 lidar (about 17 points per m2) is on the EPT bucket | Read plus small synthetic runs. Nothing run on site data |
| [[PVE Craft]] | How to get natural trees from the Grower: gravity low (sag goes with its cube; the English Oak's own preset already runs at 1.0), copy a whole Quixel row, grow on with authored points held still, vary with Rotate Branches | Yes: four claims in the source, one corrected |
| [[Oak Crown Reference]] | Real stand-grown oak crowns: width over height 0.32 to 0.33 at DBH 25 cm and 0.36 to 0.39 at 35 cm (Bechtold 2003 widths, FVS NE heights), model crown ratios, and six licensed reference photos | Orchestrator checked one row by hand and looked at the photos |
| [[Tree Form Rules]] | T1 to T8, rules a real tree's skeleton follows. Only the pipe model has field numbers, so the Quixel trees set the bands | Yes: read through, one slip fixed in T1 |
| [[Species by Landform]] | Iverson's moisture index, built in southeast Ohio, sorts oak against yellow poplar by landform. Sort species inside each forest group by it. No per-species curves found | Yes: the weights checked against its table |
| [[Forest Structure Rules]] | S1 to S10 for stands: 378 trees per hectare in Ohio, snags, logs, talus under cliffs, gaps. Build the talus apron, snags and the sub-canopy first | Yes: the density checked against the code's 130 |
| [[Gorge Walls and Recess Caves]] | Leave the landscape as measured, dress walls with Quixel rock placed along wall lines and held within 0.5 m by a ray check, and cut named caves only, marked inferred | Read through. Nothing run |
| [[Tree Crown Detectors]] | Our NAIP is 0.3 m native, and the 1 m site raster throws that away. Every open detector is trained at 10 cm or finer. Conditional pick DeepForest (MIT code and weights) on the 0.3 m read, behind a hand-count gate. OAM-TCD weights are non-commercial, detectree2 has no Windows route | Read, not run. Live NAIP catalog query by the agent |
| [[Understory from Inventory]] | Under-canopy stems come from FIA plot tables pooled by forest type, not from TreeMap cells. Southeast Ohio oak-hickory holds about 1,290 stems per hectare under 28 cm, 63 to 79 percent of the small ones overtopped. About 405,000 stems on the site is the real cost question | Read, not run: the counts come from five small requests to the FIA estimate service |
| [[Tree Memory Budget]] | Per instance the engine holds a few hundred bytes and bone batches are per asset, so the measured 24 KiB per added tree is unexplained. Split memory by owner first with `stat SkinningSceneExtension`, `stat NaniteStreaming` and `rhi.DumpResourceMemory`. Then put under-canopy trees on static Nanite meshes with a cull distance | Read, not run: engine source and Epic's Nanite Foliage page |
| [[Grass and Plants by Cover Map]] | A density map can drive the grass pins and a PCG branch. Grass density is per 100 m2, not 10. A changed map needs `grass.FlushCache`. One texel sits on one vertex with LayerCoords at scale N and a pan of 0.5/N. Megaplants ship no static meshes. Python cannot bake grass maps or reach Dynamic Wind | Read, not run: the 5.9 engine source for landscape grass, PCG and Dynamic Wind |
| [[What Makes Ground Look Real]] | Real ground in numbers. A mown lawn has 6,000 to 15,000 blades per m2, a closed hardwood floor 100 to 250 leaves and about 35 small twigs per m2 with 2 cm of relief. In a 90 degree, 1920 pixel view a 3 mm blade is two pixels at 1.4 m and a 10 cm leaf at 48 m. Ohio forest inventory tables give litter depth and twig counts. One shipped sample holds 0.32 leaf instances per m2, so shipped floors lean on patch meshes | Read, not run, but for a tally of public Ohio inventory tables. Sources on lawn density disagree tenfold |
| [[Geometry Ground in UE 5.9]] | How to cover a region with real geometry on the 8 GB card. The landscape grass system with Nanite patch meshes as varieties leads for both the forest floor and the lawn. A 1 m scanned patch needs 1.5 to 3 instances per m2. Memory is not the limit (48 bytes per instance): the limits are 65,536 instances per component, one component made per frame, and the visible cluster cap. The displacement fault is the landscape's uneven actor scale | Read, not run: the 5.9 engine source and the project's own memory numbers |
| [[Landscape Level Ground Cover (Engine)]] | What 5.9 offers to cover a whole ground region with depth. Parallax occlusion works on a landscape but its relief shows only in the main view, not in shadows or Lumen, and pixel depth offset runs the ray march twice. A landscape layer blend drops Substrate slabs. No shell technique exists in the engine. Ranked: a parallax leaf layer, grass with a runtime virtual texture colour, a Substrate slab for moss and wet | Read, not run: the 5.9 engine source and shipped engine content |
| [[Landscape Level Ground Cover (Practice)]] | What shipped work does. No source was found where parallax alone carries a forest floor: every floor that could be opened puts small meshes over a material floor. Lawns read the ground's colour through a runtime virtual texture | Read, not run: forum threads, artist breakdowns and simulator docs. Many pages did not load |
| [[Parallax for the Far Field]] | Parallax pays only near. 2 to 5 cm of relief is under one pixel past 19 to 48 m for a person, and at every drone height from 30 m, so past about 50 m a normal map is enough. The ground step already uses the one-tap `BumpOffset`. Epic ships a march function and a Substrate parent in the BaseMaterial plugin. Seven layers march once on heights packed into two textures. A Nanite instance cuts hard at its end cull, so the landscape under the patches must carry the whole colour | Orchestrator traced six claims in the 5.9 source, all hold. Nothing run. The release notes did not load |
| [[Fab Asset Pull]] | The Fab toolset's full contract. Search gives category and a tiny thumbnail, details give tags, scan area, license and AI flags, and the first install call gives the scan id and tiers before any download. Picks can be ranked by numbers: albedo, colour distance, tiling score. A scout and pull tool shape | Read, not run: the toolset source, old run folders, a few web pages |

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

## Still open

- What 47,870 swaying trees cost on 8 GB, and proof that the wind call drives the sway. Experiment x4 could measure neither. It did show that a script sets a PVE tree's height through the graph's Scale nodes and cannot set its seed ([[x4 pve trees and wind]]).
- The real cost of about 1 million scatter instances on 8 GB.
- Every Python name in the material, grass, water and PVE notes is inferred from its C++ name.
- The terms pages of four data sources were not read ([[Third Party]]).
- No open flight with video over natural US terrain was found, so the image and replay checks wait for real flights.
- Epic's "8 km open world from survey data" guide would not load for an agent.
- The graphs of Epic's sample projects are unread. The Electric Dreams sample is on the dev PC in the launcher's download cache (D-026), and the City Sample PCG project is not. The City Sample PCG level's outer forest graph is the one most worth opening ([[PCG in Dense Sample Projects]]).
- The spec's slice 2 questions now have a first research note ([[Closer Layer from Drone and Car Imagery]]). Nothing in it is run: the capture tool on this PC, the registration error on real photos, and the join to the landscape are all open.
