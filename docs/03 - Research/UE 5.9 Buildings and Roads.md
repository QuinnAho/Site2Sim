---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# UE 5.9: buildings and roads from GeoJSON (research, 2026-11-27)

> [!note] Orchestrator review, 2026-11-27
> - One change of plan from the orchestrator: roads v1 need no render target. The Python pipeline already writes one weight mask per surface, so paved and dirt roads are two more masks, imported with `ImportWeightmapFromFile` like the rest ([[UE 5.9 Landscape Import]]). The render-target route in this note is the fallback.


## Recommendations
1. Buildings v1: Python + Geometry Script. Per footprint, AppendSimpleExtrudePolygon; merge per ~250 m tile; save one static mesh per tile (CopyMeshToStaticMesh). Fallback: PCG (Create Polygon 2D -> Spline To Mesh with extrusion -> Save Dynamic Mesh To Asset).
2. Roads v1: no geometry. Python rasterises centrelines to a render target, pushes it into landscape weight layers (paved, dirt) with LandscapeImportWeightmapFromRenderTarget. Fallback: Geometry Script ribbons draped on terrain.
3. Landscape splines are not scriptable in 5.9: no Blueprint/Python API creates control points or segments (source shows only GetSplineMeshComponents). Skip them.
4. Biggest unknown: no node in the PCG source reads GeoJSON (not found). Python must bridge the data in: Geometry Script needs no bridge, PCG needs a data table or spline actors.

## Buildings: comparison (5,000 buildings, 2 km x 2 km)

| | (a) Geometry Script + static mesh assets | (b) PCG shape grammar + modular kit | (c) PCG polygon data / Spline To Mesh | (d) Dynamic mesh actors |
|---|---|---|---|---|
| Footprint + height in | Python reads GeoJSON, passes `PolygonVertices` (TArray<FVector2D>) and `Height` float | No file reader. Needs spline/points per footprint plus a height attribute (see data-in below) | Same data-in problem. Polygon 2D comes from points or splines (Create Polygon 2D) | Python reads GeoJSON, builds a UDynamicMesh per building |
| Python in 5.9 | Yes. `AppendSimpleExtrudePolygon` is BlueprintCallable, ScriptMethod: GeometryScript/MeshPrimitiveFunctions.h:522-533. `CopyMeshToStaticMesh`: MeshAssetFunctions.h:299-310. Plugin says "Blueprints and Python" (GeometryScripting.uplugin:6) | Graph is built in editor. Python can only trigger generation (PCGComponent UFUNCTIONs, PCGComponent.h:186-271). Graph authoring from Python: not found | Same as (b) | Yes, same Geometry Script calls, then assign to a DynamicMeshComponent |
| Output type | UStaticMesh asset | Spawned spline-mesh / static-mesh instances (shape grammar picks modules) | UPCGDynamicMeshData, then Spawn Dynamic Mesh component or Save Dynamic Mesh To Asset (static mesh) | Dynamic mesh component (runtime-style, not a baked asset) |
| Collision | Set in CopyMeshToStaticMesh options / static mesh asset (complex-as-simple is simplest for stand-ins). Per-option not read | Per module mesh asset | Dynamic mesh component collision, or on the saved asset. Not read | Dynamic mesh component collision, costly to cook. Not read |
| Nanite | Enable on the static mesh asset. Works for tile meshes | Yes via module meshes | Yes only after saving to a static mesh asset | No (dynamic mesh is not Nanite) |
| LOD / HLOD | Merge per tile. Tile actors can feed HLOD / World Partition. One LOD with Nanite is enough at 2-120 m | Instanced meshes, HLOD supported by PCG partition. Not read in detail | After save, same as (a) | Poor. No LOD, memory heavy |
| Cost, 5,000 | Cheapest. About 5,000 small extrudes, merged to ~64 tile meshes. No per-actor overhead. Run time: not measured | Needs a modular kit (wall, window, roof meshes). Highest art cost. Best look from 2 m | Medium. Flat-roof boxes only. Per-polygon thickness attribute override: unverified | 5,000 components. Heaviest at runtime |

Source facts for the table:
- Create Polygon 2D: PCG/Public/Elements/Polygon/PCGCreatePolygon2D.h:37-52. Takes points or splines. Closed by default (Automatic). Has hole-index and polygon-width attributes (:62-76). Output is `UPCGPolygon2DData` (Data/PCGPolygon2DData.h:70+, wraps FGeneralPolygon2d with holes).
- Spline To Mesh: PCGGeometryScriptInterop/Public/Elements/PCGSplineToMesh.h:11-60. "Converts a spline into a closed mesh, and optionally extrudes it" (PCGSplineToMesh.cpp:35). Input pin accepts Spline or Polygon2D (PCGSplineToMesh.cpp:47). `Thickness` and `ExtrusionVector` are PCG_Overridable (.h:38-43), so height could come from an attribute. Not tested.
- Create Surface From Polygon 2D (PCGSurfaceFromPolygon2D.h:27-28) makes a surface (spatial data for sampling), not a mesh. Create Surface From Spline (PCGCreateSurfaceFromSpline.h:23) is the same idea.
- Shape grammar nodes found: Subdivide Spline (PCGSubdivideSpline.h:29), Subdivide Segment, Select Grammar, Duplicate Cross Sections, Print Grammar, Spline To Segment (all in Elements/Grammar/). Module height can come from an attribute (`bModuleHeightAsAttribute`, PCGSubdivideSpline.h:44-52). Modules table carries Symbol, Size, Scalable, DebugColor (PCGSubdivisionBase.h:20-58). Grammar splits a footprint EDGE into wall bays. It does not build roofs or floors by itself.
- Other Geometry Script interop nodes: Spawn Dynamic Mesh, Save Dynamic Mesh To Asset (PCGSaveDynamicMeshToAsset.h:36-51), Merge Dynamic Meshes, Boolean Operation, Mesh Sampler, Append Meshes From Points, Dynamic Mesh Transform, a Blueprint-able geometry element (PCGGeometryBlueprintElement.h:18).
- Data-in options for PCG: (i) Load Data Table node (Elements/IO/PCGDataTableElement.h:14-38). Python can fill a DataTable from CSV or JSON: `FillDataTableFromCSVString` / `FillDataTableFromJSONString` (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183, 201). Row = one vertex with building id, vertex index, height. Then Create Polygon 2D groups by id. (ii) Python spawns one spline actor per footprint, PCG Get Actor Data reads spline components. Reading attributes from actor tags/properties onto spline data: not verified. (iii) External Data base class exists (PCGExternalData.h:17) but only DataTable and Alembic subclasses were found.
- PCG ships examples to copy: Plugins/Experimental/PCGPrimitives/Content/Examples/ (Buildings/, City/City_Generator_Steps_5_Buildings, Road/*, Basics_AssignRule_BuildingFacade, Basics_SpawnAssetsAlongASplineWithShapeGrammar). Not opened (uassets are binary).

## Roads: comparison

| | (a) Landscape splines from script | (b) PCG spline data -> spline meshes / decals | (c) Weight mask only (no geometry) | (d) Geometry Script ribbons on terrain |
|---|---|---|---|---|
| Data in | Would be Python creating control points + segments | Spline per centreline (Python spawns spline actors, or points via Create Spline PCGCreateSpline.h:32, `bClosedLoop` at :50) | Python rasterises centrelines (width by class) to image / render target | Python offsets the centreline by half width, samples terrain Z, builds a strip |
| Python in 5.9 | Not found. Control points and segments are `protected` arrays with plain `UPROPERTY(TextExportTransient)` (LandscapeSplinesComponent.h:145-149). Only callable: `GetSplineMeshComponents` (:168). Segment/point settings are EditAnywhere (LandscapeSplineControlPoint.h:56-172) but cannot be created | Graph by hand in editor, Generate from Python (PCGComponent.h:186-271) | Yes. `LandscapeImportWeightmapFromRenderTarget(RT, LayerName, EditLayerIndex)` BlueprintCallable, editor only (LandscapeProxy.h:1584-1585). Heightmap twin at :1577-1578 | Yes, Geometry Script (a mesh from polylines: only polygon/sweep calls verified. `AppendSweepPolygon` at MeshPrimitiveFunctions.h:577) |
| Terrain deformation | Yes, splines deform heightmap and paint layers (LandscapeDeformation properties, ControlPoint.h:100-108). Cannot script | None (mesh sits on terrain, z-fight risk) | None. Terrain already matches DEM. Roads read flat at 2 m | None |
| Layer painting | Yes (same spline settings) | Via Spline Sampler into landscape layer? Not verified | Yes, this is the whole method | Material only |
| Spline meshes | Yes (segment mesh entries, SegmentMeshEntry at LandscapeSplineSegment.h:136+) | Spawn Spline Mesh (PCGSpawnSplineMesh.h:38, descriptor :50-54) | No | No, it is a plain mesh |
| Dirt tracks | Layer + narrow width | Decal / mesh with dirt material | Dirt layer, width 2-3 m, easy | Strip with dirt material |
| Paved roads | Layer + mesh with markings | Mesh with markings, good at 2 m | Paved layer. Markings only by texture/material, no real kerb | Strip, markings via UV |
| Cost | Hand-only today | Medium. Needs graph + spline actors | Lowest. One image per layer. No actors | Medium. One mesh per tile, merge like buildings |

Notes on roads:
- Weight mask limit: layer resolution is the landscape weightmap (about 1 texel per landscape quad, often 1 m or more). A 3 m dirt track is only 3 texels wide. Check the project's landscape scale. Not measured.
- Bridges, tunnels, overpasses: a weight mask cannot do them. CARLA's tool lacks them too. Use (d) or (b) for flagged features.
- Python filling a render target from a raster: not verified. Options: render a UTexture2D with draw-to-render-target (RenderingLibrary), or import via a texture. Check before building.

## Prior art (opened)
- CARLA Digital Twin Tool (carla.readthedocs.io/en/latest/adv_digital_twin/): OSM file -> Editor Utility Widget `UW_OnRoadMainWidget`. Roads form the base, buildings fill between roads, OSM footprint + height drive building size, cladding (windows, doors, balconies) by style. About 10 min to generate 2 km x 2 km, saving can take hours. Experimental. Page does not say which engine mechanism builds the geometry (Landscape vs splines vs meshes). Lesson: same size of job as ours, takes minutes, so a bake step is fine.
- OpenTwinMap, arXiv 2511.21925: Python pipeline, OSM + LiDAR to OpenDRIVE, basic road meshes for Unreal. Buildings are future work. Says CARLA's tool has no bridges/overpasses and a small asset library.
- Epic: City Sample 5.8 page (unrealengine.com/learning/city-sample-gets-a-major-update-with-pcg-and-unreal-mcp-workflows) returned HTTP 403. Only the search snippet was seen: PCG roads + buildings, shape grammar definition assets, building subgraph in the PCG Primitives plugin. Unverified snippet.
- Epic talk "Procedural Roads and Buildings in PCG" (forum post): only a summary, no node list. Talk itself not watched.
- Third-party (vendor claims, not tested): Road Generator plugin (4 custom PCG nodes on landscape splines), GeoScape (extrudes OSM/GeoJSON footprints), Landscape Combinator (OGR filter node). All show the same split: footprint to extrude or grammar, roads to splines.
- No 2025-2026 write-up found that does GeoJSON -> PCG with only stock nodes.

## Recipe (v1)
1. Site package per tile of 250 m (about 64 tiles for 2 km x 2 km). Python assigns each building to the tile holding its centroid.
2. Python (editor, `-ExecutePythonScript`), for each tile: create a UDynamicMesh; for each building call `AppendSimpleExtrudePolygon(PolygonVertices=footprint in cm, Height=h_cm, Origin=Base, bCapped=True)` with `Transform` placing the base at ground Z + min_height. Holes (courtyards): single-ring call has no hole input, so skip or split. Hole support in this function: not found.
3. Fill missing heights: `height_m` else `levels * 3.2` else class default (house 6 m, other 9 m). Cap 3..120 m. Record which rule fired.
4. Create a UStaticMesh asset per tile, `CopyMeshToStaticMesh` (MeshAssetFunctions.h:299), set Nanite on and collision complex-as-simple, assign one material. Spawn one static mesh actor per tile at the tile origin.
5. Roads v1: Python draws centrelines into one 8-bit mask per layer (paved, dirt) at the landscape weightmap resolution, line width = `width_m`. Push with `LandscapeImportWeightmapFromRenderTarget(RT, "Road_Paved", 0)`. Add both layers to the landscape material.
6. Check: fly at 2 m and 120 m. Count tile meshes (about 64), triangle count, and mesh build time.
7. Fallback buildings: DataTable (CSV rows per vertex) -> Load Data Table -> Create Polygon 2D -> Spline To Mesh (Thickness from height) -> Save Dynamic Mesh To Asset. Fallback roads: Geometry Script ribbon per tile, vertices sampled to terrain Z + 0.05 m, merged.
8. Later look upgrade: PCG shape grammar on footprint edges with a small kit (wall bay, window bay, roof cap).

## Site package must carry
Buildings (per feature):
- `id` (stable string), polygon ring in local metres, outer CCW, holes listed separately
- `height_m` (nullable), `levels` (nullable), `min_height_m` (nullable), `height_source` (osm / levels / default)
- `roof_shape` (flat / gabled, optional), `building_class` (house / apartment / commercial / industrial, for the default height and material)
- `ground_z_m` (terrain Z at centroid, or per vertex min)
- `tile_id`

Roads (per feature):
- `id`, polyline in local metres with Z per vertex (terrain-sampled or null)
- `class` (motorway ... track, path), `surface` (asphalt / concrete / gravel / dirt / unpaved)
- `width_m` (measured or class default), `lanes`, `oneway`
- `bridge`, `tunnel`, `layer` (integer, for over/underpass)
- `tile_id`

Package level: CRS / origin offset, units (metres), landscape layer names to match (Road_Paved, Road_Dirt), landscape resolution, tile size.

## Sources (opened)
- D:\UnrealVersions\UE_5.9\Engine\Plugins\Runtime\GeometryScripting\Source\GeometryScriptingCore\Public\GeometryScript\MeshPrimitiveFunctions.h:522-533, 577
- ...\GeometryScript\MeshAssetFunctions.h:299-310
- D:\UnrealVersions\UE_5.9\Engine\Plugins\PCG\Source\PCG\Public\Elements\Polygon\PCGCreatePolygon2D.h, PCGSurfaceFromPolygon2D.h
- ...\PCG\Public\Elements\Grammar\PCGSubdivideSpline.h, PCGSubdivisionBase.h, PCGSelectGrammar.h
- ...\PCG\Public\Elements\IO\PCGDataTableElement.h, PCGExternalData.h
- ...\PCG\Public\Data\PCGPolygon2DData.h
- D:\UnrealVersions\UE_5.9\Engine\Plugins\PCGInterops\PCGGeometryScriptInterop\Source\...\Public\Elements\PCGSplineToMesh.h, PCGSaveDynamicMeshToAsset.h, PCGSpawnDynamicMesh.h; Private\Elements\PCGSplineToMesh.cpp:30-47
- D:\UnrealVersions\UE_5.9\Engine\Source\Runtime\Landscape\Classes\LandscapeSplinesComponent.h:145-168, LandscapeProxy.h:1577-1585, LandscapeSplineControlPoint.h:56-172
- D:\UnrealVersions\UE_5.9\Engine\Source\Runtime\Engine\Classes\Kismet\DataTableFunctionLibrary.h:183, 201
- D:\UnrealVersions\UE_5.9\Engine\Plugins\PCG\Skills\SKILL.md (runtime generation only, no offline authoring recipes)
- https://carla.readthedocs.io/en/latest/adv_digital_twin/
- https://arxiv.org/html/2511.21925v1
- https://forums.unrealengine.com/t/talks-and-demos-procedural-roads-and-buildings-in-pcg/2705285

## Verified by opening
- All file:line items above, read in the 5.9 source.
- CARLA docs page, OpenTwinMap paper page, Epic forum talk post (summary only).

## Not verified
- Whether any engine code reads GeoJSON (a full-engine grep was stopped before output; only PCG IO folder checked: no JSON/GeoJSON node).
- Hole support for Geometry Script extrude; any Geometry Script function that builds a mesh from an open polyline (road ribbon).
- Collision and Nanite option names in CopyMeshToStaticMesh options struct.
- Whether Python can fill a render target from a raster; weightmap resolution vs 3 m tracks.
- Python graph authoring for PCG; reading actor tags/properties as attributes on spline data.
- Timings for 5,000 buildings (nothing was run).
- City Sample 5.8 page (403), Epic PCG docs, the talk video, third-party plugin claims.
- PCGPrimitives example assets (binary).
