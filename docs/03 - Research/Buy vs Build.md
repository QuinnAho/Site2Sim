---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Buy or build the import step?

> [!note] Orchestrator review, 2026-11-27
> - Orchestrator's read: skip the Landscaping System trial for now. The engine's own Python landscape API ([[UE 5.9 Landscape Import]]) covers the import step, which was the reason to buy. Revisit only for landscape splines, which stock 5.9 cannot script ([[UE 5.9 Buildings and Roads]]).


## Verdict
1. Build the import, and keep it thin. Python outside the engine does the data work; a small Unreal Python script builds the level.
2. Landscaping System ($49.99) is the only bought tool worth a trial. It has a Python automation API (opened in its docs). TopoFetch has no scripting at all, so it is out as the engine.
3. Neither tool lists UE 5.9. TopoFetch lists 5.6 to 5.8. Landscaping's changelog stops at 5.8.2. Cesium lists 5.6 to 5.8. Check 5.9 before paying.
4. Trial Landscaping System for 1 day, not 2 (plan at the end). If its `automation_*` calls run from a command-line editor session, buy it as the import step. If not, build and copy its design.

## Comparison
| Tool | Headless | Offline | UE 5.9 | Price | License | Verdict |
|---|---|---|---|---|---|---|
| TopoFetch | No (editor tab, no CLI mentioned) | No, needs OpenTopography key and fetches live | No (5.6-5.8) | Not shown on site, sold on Fab | Fab commercial license, data terms are the user's problem | Skip |
| Landscaping System | Python API in editor, commandlet use unproven | Yes for local GeoTIFF/HGT/ASCII, shapefile, GeoJSON | Not listed (changelog to 5.8.2) | $49.99 (Fab listing) | Fab license, not shown in listing | Trial |
| Cesium for Unreal | Plugin, tiles stream | Only with local/self-hosted tilesets | No (5.6-5.8, v2.31.0) | Plugin free, ion data is paid | Apache-style open source plugin (only mentioned) | Skip for the base level |
| Houdini Engine | Yes (HDA) | Yes | Not checked | Paid license | Not checked | Overkill, not checked |
| Gaea 2 | CLI exists (only mentioned) | Yes | n/a, exports files | Paid | Not checked | Maybe for erosion later |
| World Creator | Not checked | Yes | Not checked | Paid | Not checked | Skip |
| ArcGIS Maps SDK for Unreal | Not checked | Mostly online services | Not checked | Account/license | Not checked | Skip (online) |
| Blosm for Blender | Blender, not Unreal | Yes | n/a | Paid | Not checked | Skip |
| GeotiffLandscape (GitHub) | Plugin | Yes | No (UE5 up to 5.1, archived) | Free | MIT | Reference only |
| CARLA Digital Twin Tool | Editor widget | OSM file yes | Unknown | Free | Not checked | Reference only |

## 1. TopoFetch
Opened: https://topofetch.com/use-cases and https://topofetch.com
- What: an editor-only Unreal plugin. You open a tab from Tools in the editor. Prebuilt binaries, installed through the Epic launcher (Fab).
- Data: OpenTopography (free API key, stored locally) for height, OpenStreetMap for building blockouts, Esri for imagery. Needs net.
- Output: editable Landscape, 8 painted PBR layers, weight data PCG can sample, road landscape splines, optional building blockouts.
- UE: 5.6, 5.7, 5.8. Windows 64 only tested.
- Command line or scripting: not mentioned anywhere. It depends on the Python Editor Script plugin, but exposes no API as far as the pages show.
- Price: not on the pages. Site points to Fab. A 30% sale is on until 1 Dec.
- License: "licensed for commercial projects through Fab". Automated use not addressed. Output terms are the data owners' terms (OpenTopography, OSM, Esri).
- Verdict: a point-and-click tool. Fails the "headless, repeatable" need. Fails offline too.

## 2. Landscaping System (Ludic Drive)
Opened: Fab listing, and the raw docs repo https://github.com/ludicdrive/landscaping-system-docs (docs site itself is script-rendered and did not load, so I read the markdown files in `docs/`: automation, changelog, heights, landcover, landscapingvectorinterface).
- Terrain: DTM as GeoTIFF, ASCII, HGT, GeoPackage. Many files merge, mixed projections are aligned automatically (heights.md).
- Vector: Shapefile, GeoJSON, GeoPackage, OSM into splines, landscape splines, Blueprints, weightmaps, PCG graphs (listing).
- Weightmaps: landuse shapes map to paint layers via an `fclass` attribute. GeoJSON and GeoPackage work only if they carry `fclass` (landcover.md). Fits our GeoJSON masks if we write `fclass`.
- Speed: minutes for about 100 km2, hours for about 1000 km2 with many small areas (landcover.md).
- World Partition: yes. Needs Empty Open World template, Enable Streaming. Default max tile 8192 m. One 32768 m tile at 1 m/px needs 64 GB RAM (heights.md).
- Coordinates: Level must use a projected CRS in metres. Geographic CRS is refused (automation.md). Fine for us, we pick a UTM zone.
- Python API (automation.md, opened): `unreal.get_editor_subsystem(unreal.LandscapingManager)`, then `automation_import_files()` (kinds VECTOR, LANDUSE, SATELLITE, DTM), `automation_create_terrains()`, `automation_create_blueprints()`, `automation_create_pcg()`. Needs plugins Python Editor Script and Editor Scripting Utilities. Writes need the `Allow Automation Writes` setting on. Nothing is saved automatically, so the script must save.
- Gaps (automation.md): weightmap creation on its own is not scriptable, satellite from image files is not scriptable, the CRS confirmation prompt is not scriptable. Mapbox fetch above the warn limit opens a dialog that stalls unattended runs. Editor only, not packaged builds.
- Headless: the docs never say "headless" and the changelog does not either. The Fab listing says "headless Python imports". Whether it runs under `UnrealEditor-Cmd -ExecutePythonScript` is not proven. The CRS prompt gap is the likely blocker.
- UE 5.9: not listed. Changelog shows 8.3 for 5.7, 8.5 for 5.8, 8.6 for 5.8.2, 9.0 latest with no version. Listing promises "all upcoming 5.x".
- Price: $49.99 USD excluding tax (Fab listing). Offers "usage with AI".
- License: listing only shows "Select a license". Terms not opened. Automated internal use not confirmed. Ask the vendor or read the Fab EULA before paying.
- Offline: local files only, no net needed. Mapbox is the only online part.
- Note: the docs repo is a fork of `jorop/landscaping-docs`, 1 star. A one-person vendor. Plugin source is closed.

## 3. Cesium for Unreal
Opened: https://github.com/CesiumGS/cesium-unreal/releases (v2.31.0, UE 5.6 to 5.8 zips, no 5.9). Search results only for the rest (https://cesium.com/learn/unreal/unreal-faq/, community threads).
- Breaks: terrain is a 3D Tiles tileset actor, not a Landscape actor. No Landscape tools, no weightmaps, no landscape layers for PCG to sample. Collision and PCG on streamed tiles is weak (only mentioned).
- Online by default: Cesium World Terrain comes from Cesium ion. FAQ says offline access to ion content is still being evaluated (only mentioned).
- Works offline: local tilesets via file:/// URLs or a localhost server. ion can download tilesets, and a self-hosted ion exists (only mentioned, forum staff posts, undated).
- Good for: georeferencing (CesiumGeoreference), a useful reference for the lat/long to Unreal transform.
- Verdict: wrong tool for a Landscape + PCG level. Maybe use its georeference maths idea only.

## 4. Other contenders
Only mentioned, none opened, except GeotiffLandscape.
- Houdini Engine: powerful, scriptable, paid, heavy. Overkill for a solo build. Not checked.
- Gaea 2: terrain generator, good for erosion, wrong for real data. Not checked.
- World Creator: same class as Gaea. Not checked.
- ArcGIS Maps SDK for Unreal: cloud-service centred, likely online. Not checked.
- Blosm for Blender: Blender buildings and terrain, extra hop. Not checked.
- GitHub (the 3 most used, not found): search did not give star counts for a real top three.
  - iwer/GeotiffLandscape, opened: 81 stars, MIT, archived 4 May 2026, UE 4.27 and UE5 up to 5.1. Route: C++ editor module that adds GeoTIFF as a Landscape import file type.
  - Rodrigo-NH/UE4HmapsGenerator, only mentioned: Python scripts that turn DEM into tiled heightmaps for UE4. Stars and license unknown.
  - Cesium4Unreal wiki points to TerreSculptor, free heightmap converter (only mentioned).
  - So no maintained open source project automates UE5 Landscape from real elevation. That is the gap we would fill.
- Also seen, not opened: GeoTerragen on the forums (UE 5.7 to 5.8), a forum post with a Python plus C++ pipeline making .r16 heightmaps. Both unopened.

## 5. Prior art internals
(a) OpenTwinMap, arXiv 2511.21925 (opened abs and html v1).
- Python framework, Vanderbilt (Richardson, Sprinkle). Inputs LiDAR and OSM, outputs road mesh, terrain, buildings as meshes and textures.
- Code: paper links a tinyurl (https://tinyurl.com/ybvh43wr) described as the GitHub repo, early version under GPL. I did not resolve it. Paper CC BY 4.0 is for the paper only.
- Unreal import: a CARLA stub plugin (https://tinyurl.com/33sjzx6b) "directly loads the generated 3d assets and generates a CARLA map". Paper names no commandlet or file format. Early, preliminary.
- Lesson: same split as ours (Python makes assets, a thin engine-side plugin loads them). GPL means read it, do not copy code.

(b) CARLA Digital Twin Tool (opened https://carla.readthedocs.io/en/latest/adv_digital_twin/).
- Experimental, "not production ready". An editor utility widget (`UW_OnRoadMapGenerator` path `CarlaToolsContent/OnroadMapGenerator`) driven from the editor. OSM renderer is Linux-only (libosmcout), Windows needs a URL.
- Input: OSM or Overpass export under 1 GB. Roads, buildings, vegetation generated procedurally. Height from OSM.
- Time: about 10 min to generate 2x2 km, saving takes "over an hour, possibly several hours". The page gives no reason. Why is not verified. My guess, not a fact: it saves every generated actor at once.
- Lesson: avoid one giant save. Build from a package, save per tile or per chunk.

(c) Epic guide "An 8 km Open World from Survey Data".
- NOT READ. WebFetch returned only the title (page is script-rendered). A search gave no snippet of the guide, and I did not rely on one.
- Next step: the owner opens it in a browser and pastes the text, or save it as a page and hand me the file. Then extract the paint-layer and PCG steps.
- Meanwhile, Landscaping's own flow is a usable template: landuse `fclass` mapped to material layers, then PCG graph sampling those layers (opened docs).

## 6. Verdict and trial
Build with a bought tool as a reference. Reasons:
- The spec needs headless, repeatable, offline, UE 5.9. Nothing opened proves all four.
- The core is small: Python can already create a Landscape from a heightmap, and weight layers from masks. The engine step stays thin by design.
- Landscaping System at $49.99 is cheap enough to try. Industry standard for survey data into Landscape is this kind of plugin or Houdini, not Cesium.
- Alternative: buy outright if the trial passes. That removes the Landscape-import and spline code.

Trial plan, 1 day (cut from 2, two tools is no longer needed):
1. Day start. Read the Fab license text for "automated" and "internal use". Email the vendor: does it run under `UnrealEditor-Cmd -ExecutePythonScript`, and is 5.9 coming? Fail if no answer or a ban.
2. Install on a UE 5.9 project (the owner approves the buy). Fail at once if the plugin will not load or compile on 5.9.
3. One site, 4 km square, UTM CRS, local GeoTIFF plus GeoJSON with `fclass`. Run a Python script: import DTM, create terrain, import LANDUSE, create blueprints. Pass: runs from a command line with no window clicks, exit code 0, no dialog.
4. Run it twice. Pass: same result both times (landscape height checksum, weightmap hash) and a final save from the script.
5. Pull the network cable. Pass: still builds from the cached files.
6. Time the 4 km site. Pass: under 30 min. Fail: over 2 hours (weightmaps are the known slow part).
Pass 1 to 6 means buy as the import step. Any fail means build, keeping what we learned.

## Contradicts or sharpens the spec
- Spec says trial both tools. TopoFetch can be struck on paper: no command line, online fetch, no 5.9.
- Neither tool lists UE 5.9. The spec assumes it works.
- Landscaping's weightmap-only script, CRS prompt and satellite-from-file are listed as not yet scriptable.

## Verified by opening
- https://topofetch.com and /use-cases
- Fab listing 86a38d14... (via fetch summary)
- Landscaping docs repo tree and automation.md, changelog.md, heights.md, landcover.md, landscapingvectorinterface.md (raw GitHub)
- arxiv.org/abs/2511.21925 and /html/2511.21925v1
- CARLA Digital Twin docs
- cesium-unreal releases page
- github.com/iwer/GeotiffLandscape

Note: pages were read through a summarising fetch tool, not raw. Treat numbers as quoted from the summary.

## Not verified
- Epic 8 km guide, not read at all.
- Landscaping and TopoFetch license text, and TopoFetch price.
- Landscaping on UE 5.9, and unattended command-line run.
- OpenTwinMap repo contents (tinyurls not resolved), and the CARLA save slowness cause.
- Houdini, Gaea, World Creator, ArcGIS, Blosm facts (none opened). GitHub top-3 stars.
- Cesium license and the offline claims (forum posts, undated).
