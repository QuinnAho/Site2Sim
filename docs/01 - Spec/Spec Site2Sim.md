# Spec: Site2Sim

Nov 26, 2026

Site2Sim turns any real-world site into a simulation-ready 3D environment with one command. Give it coordinates and photos, and it builds a georeferenced Unreal environment from open map data, procedural scatter and scanned patches. This spec covers the first layer, the drone case: terrain first, seen from low altitude.

**Status, November 26:** a personal project. Build the core first, milestones 1 to 4. The first niche is still open, and the drone layer in this spec is one option.

## Goals and non-goals

The goal is one command that turns a location into a level a drone can fly in SITL, with scanned detail added where a site must look exact.

Goals:

- **One command, no hand editing.** Coordinates and a radius go in, a loaded Unreal level comes out.
- **Georeferenced.** A real latitude and longitude maps to one point in the level, so real flight logs replay in place.
- **Right from low altitude.** Terrain shape, surface type, tree cover, buildings and roads look right from \[2 to 120 m\] above ground.
- **Scan patches.** Drone photos of a key site become an exact patch placed into the base world.
- **Repeatable.** The same request and seed produce the same level.
- **Runs offline.** Data is fetched once and cached, and a build needs no network.

Non-goals for this version:

- Lane-level road accuracy, traffic and signals. That is the car version.
- Exact replicas of every building. Buildings are plausible stand-ins unless scanned.
- Generated detail from satellite imagery. The research is not ready.
- A general product for other domains. The core stays domain-neutral, and only the drone layer is built.

## Reference architecture

Copy the pipeline shape from the car tools and swap the centre: they build outward from the road network, and the drone version builds outward from the terrain.

| Aspect | [CARLA Digital Twin Tool](https://carla.readthedocs.io/en/latest/adv_digital_twin/) | [OpenTwinMap](https://arxiv.org/html/2511.21925v1) | This spec |
| --- | --- | --- | --- |
| Starts from | OpenStreetMap, as a file or an Overpass URL | OpenStreetMap, LiDAR and elevation | Elevation, land cover, tree height, buildings, roads |
| Built around | The road network | The road network, as OpenDRIVE | The terrain surface |
| Where the logic runs | Inside the Unreal editor, behind a widget | Python outside the engine, with a thin Unreal import | Python outside the engine, with a thin Unreal build step |
| What fills the world | Procedural buildings between roads, styled by size, then vegetation on pavements | Object meshes and texture draping, both planned | PCG scatter driven by land cover and tree height, plus simple buildings |
| Real detail | None | LiDAR aligns the roads | Scan patches from drone photos |
| Known limits | Experimental. About 10 minutes to generate 2 by 2 km, then hours to save | Early stage. Junctions and full meshes are future work | To be found. See Open ends |

OpenTwinMap's criticism of the CARLA tool is the lesson to take: logic locked inside an Unreal plugin limits flexibility and customization. So the split here is strict. Python decides what the world contains, and Unreal only builds it.

## Architecture

&#91;embedded content: pipeline · two input lanes, one site package, one Unreal build\]

Everything above the site package is Python and runs outside the engine. The Unreal step only reads the package, so the data work can be tested without opening the editor and the engine side stays small.

## Stages

Seven stages: five build the base world and two add scan patches. Each one reads and writes files, so any stage can be rerun alone.

| Stage | Input | Output | Leverage | Slice |
| --- | --- | --- | --- | --- |
| Request | A centre point and radius, a seed, options | A site id and an empty site package | Our own command line | 1 |
| Fetch | The bounding box | Raw rasters and vectors in a cache: elevation, land cover, tree height, buildings, roads | OpenTopography, ESA WorldCover, Meta canopy height, Overture Maps, OpenStreetMap | 1 |
| Process | The cached data | A heightmap, one weight mask per surface type, a tree map, road splines and building footprints, all in one local frame | Python with standard geospatial libraries | 1 |
| Build in Unreal | The site package | A level with terrain, materials, PCG scatter, simple buildings, roads, collision and a georeference | Landscape import, PCG with [Biome Core](https://dev.epicgames.com/documentation/en-us/unreal-engine/procedural-content-generation-pcg-biome-core-and-sample-plugins-overview-guide-in-unreal-engine), Megascans, the [Georeferencing plugin](https://dev.epicgames.com/documentation/unreal-engine/georeferencing-a-level-in-unreal-engine). Try [TopoFetch](https://topofetch.com/use-cases) and [Landscaping System](https://www.fab.com/listings/86a38d14-bab9-4a62-83c5-dffad027684c) before writing an importer | 1 |
| Validate and export | The built level | A report, and the level as USD when needed | Our own SITL replay harness | 1 |
| Reconstruct | Drone photos or video of one site, with GNSS | Camera poses, a splat and a collision mesh | COLMAP or MapAnything, gsplat or Nerfstudio, the CTU recipe | 2 |
| Register | The scan and the site package | The patch placed in the site frame, with the base world cut and blended under it | GNSS first, then a fit against the base elevation | 2 |

Sources, licenses and alternatives for every tool named here are in [[Research Site2Sim]].

## Data contracts

The site package is the only thing the Unreal step reads: one folder with a manifest and georeferenced files.

```
site_<id>/
  site.json          manifest
  raw/               fetched data, untouched
  layers/
    height.tif       elevation in metres
    surface_*.tif    one weight mask per surface type
    trees.tif        tree height in metres
    roads.geojson
    buildings.geojson
  unreal/            heightmap and weight masks scaled for import
  patches/<id>/      splat, collision mesh, transform
  report/            checks and timings
```

| Manifest field | Holds |
| --- | --- |
| request | Centre, radius, seed and options, exactly as asked |
| origin | Latitude, longitude and altitude of the level origin |
| crs | The projected coordinate system used for the local frame |
| layers | For each layer: source, date, resolution, license and file |
| patches | For each scan patch: files, transform and registration error |
| build | Engine version and tool versions |
| checks | Results from the validate stage |

Coordinate frames:

- **Requests** use latitude and longitude in WGS84.
- **Processing** uses one projected frame in metres, and every layer shares the same grid origin and extent.
- **Unreal** uses centimetres in a left-handed frame. The [Georeferencing plugin](https://dev.epicgames.com/documentation/unreal-engine/georeferencing-a-level-in-unreal-engine) runs in Flat Planet mode with the level origin at the site centre, and it flips the Y axis during conversion.
- **Origin values** are whole numbers, which the plugin's documentation recommends to avoid rounding errors.

## Requirements

The numbers in brackets are placeholders to set with the team.

- **Build time.** A \[2 km by 2 km\] site builds unattended in under \[one hour\]. For comparison, the CARLA tool generates that area in about 10 minutes and then takes hours to save.
- **Frame rate.** The level runs in SITL at \[target fps\] with collision on.
- **Accuracy.** Terrain heights sit within \[1 m\] of the source elevation, and georeference error stays under \[2 m\] at the site edge.
- **Repeatable.** The same request, seed and data versions give the same level. The manifest records all three.
- **Offline.** After the fetch stage, a build needs no network.
- **Headless.** The whole pipeline runs from the command line. Unreal's [Python commandlet](https://dev.epicgames.com/documentation/unreal-engine/scripting-the-unreal-editor-using-python) runs scripts without opening the editor.
- **Licensing.** Every layer's license is recorded in the manifest, and no research-only code enters the pipeline.
- **Security.** Coordinates stay on our machines, and no cloud AI sits in the default path.
- **Engine.** One pinned engine version. Experimental features stay behind a switch: Mesh Terrain, native splat import, Biome Core and Unreal MCP.

## Milestones

Five steps, each ending in a demo that can be shown on its own.

1. **Data in hand.** Fetch and process one site into a site package. Demo: the layers line up in a map viewer.
2. **Base world.** The Unreal step builds terrain and materials from the package. Demo: fly it in SITL.
3. **Living world.** PCG scatter, buildings and roads from the masks. Demo: the sim view beside real flight video of the same place.
4. **One command.** Request to level with no hand editing, plus the report. Demo: a second site with no code changes.
5. **Scan patch.** Reconstruct one site from drone photos and register it into the base world. Demo: the measured seam.

Milestones 1 to 4 are slice 1. Milestone 5 opens slice 2 and gets its own decision.

## Open ends

Sixteen questions are still open. The first three decide how slice 1 is built, and the rest can be answered while building.

| Question | Why it matters | How to answer |
| --- | --- | --- |
| Which engine version and terrain type? | Mesh Terrain needs 5.8 and is experimental. Landscape is proven and holds any elevation data | Confirm the sim's engine version. Build slice 1 on Landscape and try a Mesh Terrain import on one scan |
| Buy or build the import step? | TopoFetch and Landscaping System already import real terrain, and Landscaping System scripts headless | Trial both on one site for two days. Check their licenses for automated internal use |
| Which elevation model gives bare earth? | The free global 30 m model is a surface model, so forests and buildings bulge the ground | Compare it with a terrain model and with US 3DEP on one forested site |
| Is 10 m land cover fine enough? | One pixel covers 100 m2, so paths and clearings vanish at drone altitude | Test finer masks made from aerial imagery against the 10 m map |
| How do tree heights become trees? | The canopy map gives height per metre, with 3 m mean error and no species | Find tree tops in the height map, pick species sets by region, and compare with photos |
| How plausible must buildings be? | Footprints and heights give boxes, and perception work may need facades | Start with blockouts, test Unreal's procedural building tools, and ask what the perception work needs |
| Where do wires, poles and fences come from? | They are the main hazards at low altitude and are thin in open data | Check OpenStreetMap coverage at the test site. Otherwise they arrive with scan patches |
| Does the Megascans license cover synthetic data? | The announcement allows AI training, and the license text was reported unchanged | Read the Fab license text |
| Which splat renderer works in the sim? | Native import and plugins differ in cost, camera models and fisheye support | Benchmark one scan with the sim's own camera setup |
| How do scans get labels? | Synthetic data needs depth and segmentation, and splats carry neither | Try labels rendered from the collision mesh, and survey semantic splat methods |
| How is scan lighting handled? | A scan keeps the light it was captured in, so time-of-day changes break the match | Test relightable splat plugins, and randomize lighting as the forest-flight paper did |
| How accurate is registration? | Consumer GNSS is metres off, and a misplaced patch shows at the seam | Measure against ground control points on one site, then test GNSS-anchored methods |
| How is the seam hidden? | Heights and colours differ where patch meets base | Prototype a cut, a height feather and a colour match, and view it along a flight path |
| What survives USD export? | Landscape, scatter instances and splats each export differently | Export one site and open it outside Unreal |
| How far does it scale? | Scatter over square kilometres and millions of Gaussians stress streaming | Profile 2 by 2 km, then 5 by 5 km |
| How close is close enough? | No standard measure exists for sim against reality | Define a replay comparison along a real flight path, plus pilot judgement |
