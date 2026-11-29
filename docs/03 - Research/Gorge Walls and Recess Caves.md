---
updated: 2026-11-29
type: research
source: a research agent read these sources and the UE 5.9.0 source on 2026-11-29 and ran nothing. Sources are listed under each question.
---
# Gorge walls and recess caves (research note)

> [!note] Orchestrator review, 2026-11-29
> - Asked for by the owner: research what is weak. Read through by the orchestrator. It keeps D-022: the landscape stays as measured, the wall pieces are held within 0.5 m of it by a ray check, and a recess cave is marked inferred, since lidar cannot see under a roof.
> - The 0.5 m band and the 2% limit are the researcher's picks, not sourced. No Megascans cliff asset was opened, so whether a free sandstone scan fits Black Hand sandstone is a frame question.

Why: D-034, the gorge walls do not look great. The board item is "Geometry detail added by hand". Builds on [[Nanite Displacement and Tessellation]], [[Mesh Terrain Deep Dive]], [[UE 5.9 Mesh Terrain and Splats]] and [[Closer Layer - Approaches]]. Rules: D-022, D-040. Nothing here was run.

## Recipe (try in this order, frames after each step)

1. **Leave the Landscape alone.** The 1 m measured height map stays the base. Every addition below is a separate actor or a separate edit layer, so the read-back of the measured layer cannot change.
2. **Find the walls from the data.** On the 1 m DEM, mask slope over 55 degrees, grow the mask by 2 cells (a 5x5 maximum), and keep cells whose local relief (max minus min in a 10x10 window) is at least 2 m and which sit within 1 m of open ground. These are the numbers of a published rock shelter finder at 1 m cells (Q2). Vectorise the mask to wall lines. Tag a wall by height: 15 to 45 m is the gorge case.
3. **Dress the wall with Nanite rock scans, placed by PCG.** Free Quixel sandstone and cliff scans only (D-040). Spline Sampler along each wall line, `Dimension = OnVertical` so points fill the face, mesh spawner with a weighted selector. Align to the Landscape normal. Sink each piece so its front face sits within 0.5 m of the measured surface. Big pieces (5 to 15 m) at the base and lip, smaller ones between. Spacing and scale ranges from the Electric Dreams cliff graphs ([[Electric Dreams PCG Graphs]]).
4. **Give the wall its strata in the material, not the geometry.** Horizontal banding every 0.5 to 3 m, a resistant cap band, a darker recess band, iron stain (red-orange) and manganese stain (near black) streaks, moss and seep lines under ledges. Blend by slope and by height inside the wall. This is the same slope-blend work as D-034 follow-up 2.
5. **Recess caves, a few named sites only.** Ash Cave, the two Old Man's caves, Cedar Falls, Cantwell and Rock House. At each: cut the Landscape with the visibility (hole) layer over the lip-to-floor footprint, and fill it with one Nanite recess mesh (kit-bashed from the scans). Keep the roof edge and the floor exactly on the measured heights. Mark the recess in the manifest as inferred (it is not in the lidar).
6. **Checks.** (a) Landscape read-back unchanged (hash of the heights and the weights, before and after). (b) Wall fit: from outside the wall, cast rays along the horizontal normal at 1 m spacing. Outside every cave footprint, the first hit on a cliff mesh must be within +/-0.5 m of the Landscape surface. Fail if more than 2 percent of rays miss that band. (c) Cave fit: the recess mesh may only lie behind the interpolated wall ramp, and the lip and floor heights must match the DEM within 0.1 m. (d) One true fail: move a rock piece 3 m out and see (b) fail.
7. **Frames.** Fixed poses, same time of day, switch off against on: a 50 m view of a 30 m wall, a 10 m view of the wall base, Ash Cave from the front at 40 m, one drone pass along the rim.
8. **Only after 1 to 7, try displacement on the rock layer** with the slope mask from [[Nanite Displacement and Tessellation]]. It adds the last few centimetres, not the form.

Recommendation: steps 1 to 4 first (no engine risk, no overhang). Step 5 as a small experiment on Ash Cave. Do not use Mesh Terrain for the base.

## Q1. What a Black Hand wall looks like

Opened and read:
- Ohio Geological Survey, Information Circular 8 (Hall, 1953), full text: https://dam.assets.ohio.gov/image/upload/ohiodnr.gov/documents/geology/IC8_Hall_1953.pdf
- Ohio Geological Survey, GeoFacts 38 (Hostetler, 2024): https://dam.assets.ohio.gov/image/upload/ohiodnr.gov/documents/geology/GF38_Hostetler_2024.pdf
- Marshall University note on sapping: https://www.marshall.edu/geology/?p=798
- A tourism site, for colour only: https://hockinghillsohio.org/blog/geology-of-hocking-hills.html
- The USGS Geolex page returned 403 and was not read.

What they say (units converted, feet in the source):
- **Three zones** (IC8 p.12). Upper zone: very resistant, firmly cemented, mostly flat bedded, slight cross-bedding. It caps every cliff and forms the lip of every cave. Middle zone: loosely cemented, with conglomerate lenses (thin layers of small white quartz pebbles), extremely cross-bedded. All the caves are cut in it. Lower zone: tight, resistant, slight cross-bedding. The unit is 160 to 200 ft (49 to 61 m) thick in the park area.
- **Colour.** Buff on fresh faces, shades of brown where iron cement weathers. Deep red and brown on weathered faces, pale green under moss and lichen (IC8, Rock House). Iron cement gives red-orange, manganese gives near black (GeoFacts 38). Iron oxide concentrates in long elliptical dark red-brown concretions on the face (IC8, Cantwell).
- **Texture.** Medium to coarse sand with pebble layers. Graded bedding. Liesegang bands (rings and bands of colour from groundwater minerals). Honeycomb weathering: an irregular patchy surface with pockets, from repeated wetting and drying (GeoFacts 38; IC8 sees it on fallen slump blocks at Cantwell). Ferns and trees root in the face, moss and lichen cover it.
- **Form.** The cap forms a flat-topped lip about 30 ft (9 m) thick at Cantwell. Below it the face steps back into the soft zone. Fallen blocks pile at the base. Joints cut the face vertically and open into narrow passages (Rockbridge, Fat Woman's Squeeze).
- **Seep and sapping.** Groundwater perched on a tight layer exits sideways, carries out fine sediment and undercuts the rock (Marshall). IC8 says spray from a plunge pool is the main undercutting at Ash Cave and the Lower Old Man's Cave.

Sizes (IC8, converted):

| Place | Size |
|---|---|
| Ash Cave | 700 ft (213 m) around the horseshoe, 100 ft (30 m) deep, over 90 ft (27 m) high. A stream drops over the lip |
| Upper Old Man's Cave | 200 ft (61 m) long, 50 ft (15 m) high, 75 ft (23 m) deep at most, set 75 ft (23 m) above the stream |
| Lower Old Man's Cave | 200 ft (61 m) long, 50 ft (15 m) wide, 40 to 50 ft (12 to 15 m) high. Cut in the shale below the resistant lower zone, which holds up the Lower Falls (30 to 40 ft, 9 to 12 m) |
| Cantwell Cliffs | horseshoe cliff 150 ft (46 m) high |
| Rock House | cliff 150 ft (46 m), a joint-guided passage 200 ft (61 m) long, 20 to 30 ft wide, with seven window openings |
| Upper Falls, Old Man's Creek | 30 to 40 ft (9 to 12 m), over the resistant cap |

So "real" here: a flat resistant cap, a face that steps back, a deep soft recess under the cap, buff to red-brown with black streaks, green at the seeps, honeycomb pockets, and a block field at the foot. At 50 m the eye reads the horizontal bands and the roof line. Up close it reads grain, pockets and stain.

Note IC8 is 1953. The three-zone naming is old but matches the 2024 survey sheet's "harder upper layers over softer layers".

## Q2. Overhangs and the lidar

Opened:
- Bongers et al., Remote Sensing 18(20), 3495 (CC BY 4.0), full text: https://doi.org/10.3390/rs18203495 (read from the PDF).
- Search snippet only, not opened: the ASPRS 2012 paper "LiDAR Bare-Earth Modeling of Overhanging Cliffs" (https://asprs.org/a/publications/proceedings/Sacramento2012/files/Pack.pdf returned 404). The rotation idea is snippet only.

What a 1 m height map does under an overhang:
- It stores one height per cell (2.5D). Under a roof, the airborne ground model keeps the roof's top edge and the floor beyond the drip line, and the cells between are interpolated into a steep ramp. The recess volume is lost. The paper says the same: a 2.5D raster limits "the direct representation of vertically complex or undercut overhangs".
- Whether a cave is in the point cloud at all depends on the beams reaching it. Airborne beams are near vertical, so a deep recess is mostly empty. Inferred, not measured here.
- Mixed tree and rock classification can delete cliff points near trees. The paper restores steep outcrop points after tree removal with a slope over 55 degrees.

How to find likely overhangs from the data (the paper's recipe, 1 m cells, drone lidar at 100 points per m2 or more):
- Slope over 55 degrees, then a 5x5 maximum to widen it.
- Relative height over 3 m above the 10x10 cell minimum.
- Vertical separation (max minus min per cell) at least 2 m.
- Shelter candidates are steep cells within 1 m of open ground (slope under 35 degrees), area 10 to 250 m2.
- The airborne variant used 3 m cells, 35 degrees, 7 m. 19 of 19 candidates they visited were shelters, but they picked those by eye. No precision or recall was measured. The thresholds were set for Blue Mountains sandstone and need a check on Ohio.
- Our data: 3DEP 1 m bare earth is public domain ([[Geodata Rasters]]). Its point density at the site was not checked. At 2 points per m2, a 5 m recess is thinly sampled. Expect misses.
- Named caves: Ash Cave, Old Man's Cave and others are named in public map data. Which database and what coordinate accuracy: not verified. The paper reports that its detections were more accurate than coordinates in online databases, so treat a database point as a hint and snap it to the nearest detected shelter zone.

What we can and cannot claim: the lip and the floor are measured. The recess behind and under is not. It must be marked inferred.

## Q3. Ways to put walls and overhangs in

"Readable" means the measured Landscape layer and its read-back stay unchanged.

| Way | Cost | Overhang | Measured surface readable |
|---|---|---|---|
| A. Nanite cliff and rock-wall scans, placed by PCG along wall lines | Low. Assets are free Quixel. Repeats show on a long wall, so use 6 or more pieces and random yaw and scale | Only if a piece has one | Yes, the Landscape is untouched. The mesh hides the Landscape, so the fit check (step 6b) is the proof |
| B. Nanite displacement on the Landscape material | Already proven, switch off by default. 4x too large on walls | No. Moves along the normal | Reads as measured plus a bounded offset. It cannot make a recess |
| C. Mesh Terrain (5.9) with Boolean subtract for caves | High. Experimental plugin, World Partition level, no Landscape conversion found, Python makes a flat rectangle only | Yes, real caves | The base would have to move. Use only for a cave patch |
| D. Landscape patch (second edit layer) | Medium. A height patch can add relief on a layer, the base layer stays | No, it is still a height field. Its visibility option cuts a hole | The base edit layer stays readable. Reading a flattened landscape would include the patch. Check how our read-back reads layers |
| E. Voxel or sculpted mesh patch | High, a new tool and a seam | Yes | A separate mesh, so yes |
| F. One hand-built recess mesh in a Landscape hole | Medium per cave | Yes | Outside the hole yes. Inside, the mesh stands in for unmeasured ramp |
| G. A scanned patch (drone photogrammetry) | Needs a flight | Yes, real | See [[Closer Layer - Approaches]] |

Pick: A for every wall, F for named caves, B last. C and E are not needed for the first site. D is for hand edits that must survive a rebuild (the board item), not for caves.

5.9 API names.

Found in source (read the header):
- PCG, `Engine/Plugins/PCG/Source/PCG/Public/`: `UPCGSplineSamplerSettings` (`Elements/PCGSplineSampler.h:265`), `EPCGSplineSamplingDimension { OnSpline, OnHorizontal, OnVertical, OnVolume, OnInterior }` (:43-50), `EPCGSplineSamplingMode { Subdivision, Distance, NumberOfSamples }` (:35). `UPCGSurfaceSamplerSettings` (`Elements/PCGSurfaceSampler.h:102`). `UPCGStaticMeshSpawnerSettings` (`Elements/PCGStaticMeshSpawner.h:27`). `UPCGMeshSelectorWeighted` (`MeshSelectors/PCGMeshSelectorWeighted.h:74`), `UPCGMeshSelectorWeightedByCategory` (`...ByCategory.h:38`). `UPCGProjectionSettings` (`Elements/PCGProjectionElement.h:16`). `UPCGTransformPointsSettings` (`Elements/PCGTransformPoints.h:13`). Driving graphs from Python: `UPCGEditorSubsystem` (`CreateGraph`, `AddNode`, `UpdateNode`, `ConnectNodePins`, `SpawnGraphInstance`), from [[UE 5.9 PCG Scatter]].
- Landscape patch, `Engine/Plugins/Editor/LandscapePatch/Source/LandscapePatch/Public/`: `ULandscapePatchComponent` (`LandscapePatchComponent.h:47`, with `AssignToLandscape(ALandscape*, FName edit layer)` :114, `SetPriority`, `SetIsEnabled`, `RequestLandscapeUpdate`). `ULandscapeTexturePatch` (`LandscapeTexturePatch.h:391`) with `SetHeightSourceMode`, `SetHeightTextureAsset`, `SetUnscaledCoverage`, `SetResolution`, `SetFalloff`, `SetBlendMode`. `ULandscapeWeightPatchTextureInfo::bEditVisibilityLayer` (:325, shown as "Affects Visibility Layer"). `ULandscapePatchEditLayer` (`LandscapePatchEditLayer.h:17`). The plugin is `Installed: false` and its `.uplugin` has no experimental flag in the lines I read.
- Landscape holes, `Engine/Source/Runtime/Landscape/Classes/`: `ALandscapeProxy::LandscapeHoleMaterial` (`LandscapeProxy.h:608`), `ULandscapeComponent::GetVisibilityLayer()` (`LandscapeComponent.h:1239`), `OverrideHoleMaterial` (:459), `IsLandscapeHoleMaterialValid` (:1234). `ALandscape::AffectsVisibilityLayer` (`Landscape.h:139`).
- Nanite on a static mesh: `UStaticMesh::GetNaniteSettings()` (`StaticMesh.h:874`), the type `FMeshNaniteSettings`. Build-time `DisplacementMaps` from [[Nanite Displacement and Tessellation]].
- Mesh Terrain (from earlier notes, not re-read today): `UMeshPartitionToolsetSubsystem.create_rectangle_mesh_partition`, the Boolean modifier `MeshPartitionBooleanModifier.h`, Mesh Project modifier, texture patch modifier.

Inferred, not found:
- That a hole cut with the visibility layer can be driven from Python without the editor tool. The weight patch has the flag, but I did not trace how a script paints it.
- That Python can place and set up PCG components in one call. The earlier note says `UPCGComponent.generate` is not exposed.
- Whether `EPCGSplineSamplingDimension::OnVertical` fills a vertical face the way a wall needs. The enum and its settings exist, the behaviour was not read.
- Python names for placing the mesh actors (`EditorActorSubsystem`, `StaticMeshActor`) are standard but were not checked in source here.

## Q4. How others do it

Opened:
- Epic, Valley of the Ancient sample page: https://dev.epicgames.com/documentation/en-us/unreal-engine/valley-of-the-ancient-sample-game-for-unreal-engine. About 90 percent of the assets are Megascans from Moab, Utah ("Canyons of Utah"). No traditional LODs, all Nanite, cliff faces of tens of millions of polygons render fine. They bent one cliff mesh with a Bend deformer to make variants without redoing UVs. Packed Level Instances build bigger "geoforms", and they set-dressed 4 km2 in a few weeks. The page does not say how the Landscape itself was made.
- Epic's Electric Dreams PCG graphs, from our own dump: [[Electric Dreams PCG Graphs]]. A cliff grid of 250 cm cells, large cliff pieces placed by points, slope filter, rocks sunk 50 to 100 cm, roll and pitch 20 degrees.

Snippet only (search results, not opened):
- Gaea: the Mesher node exports a height field as a mesh. A height field is 2.5D, so no overhangs survive. Stratify at low strength makes layered terraces. https://docs.quadspinner.com/Guide/Build/Export-Mesh.html
- Houdini: the SideFX Project Pegasus tutorial converts a height field to geometry, splits off cliff sections, subdivides and displaces them with maps, in tiles. https://www.sidefx.com/tutorials/project-pegasus-cliff-generation. Houdini Engine can send height fields to an Unreal Landscape. https://sidefx.com/docs/houdini/unreal/landscape/generate.html
- Moab Megascans scanning breakdown: https://beforesandafters.com/2021/12/03/heres-how-moab-canyons-and-rock-formations-were-scanned-for-megascans/ (the 2021 claim that the pack is free needs a check today).

What to take:
- Epic builds big rock scenes from scanned pieces, not from the terrain. Same as route A. The Landscape is the floor and the scans are the walls.
- Epic gets variety from bending and instancing a few large scans. Do the same.
- Gaea and World Machine make good form but are height fields, so they do not solve overhangs. Our data is already real form, so they would add nothing here except as a place to test strata looks.
- Houdini's cliff route (mesh the wall, subdivide, displace in tiles) is the closest to a "measured wall as a mesh" route. It is a heavy tool and outside the one-command rule. Idea to keep: turn the wall cells into a mesh and displace that, rather than the Landscape.
- Which Quixel pack fits Black Hand sandstone: Moab canyon sandstone is the nearest. Whether a free Nanite wall scan exists for it today: not verified. A Fab listing "Massive Scans - Desert Cliffs" (23 meshes, Nanite ready) exists but its price was not seen.

## Q5. Route and the check

Route in steps: see the recipe above. What each step proves:

| Step | Proof | Pass |
|---|---|---|
| 1 | Hash of the Landscape heights and weights before and after | identical |
| 2 | Detected wall mask against the named caves and the cliff list | each named cave inside a candidate. The false-positive count is a number to report, not a pass line, since the source has none |
| 3 | The wall fit ray check | 98 percent of rays within +/-0.5 m |
| 4 | Frames at 50 m and 10 m, fixed poses | the owner's eye. Bands read at 50 m |
| 5 | Cave fit check, then frames from the front, side, inside | lip and floor within 0.1 m. Owner's eye |
| 8 | The displacement bound from [[Nanite Displacement and Tessellation]] Q6 | within its bound |

The tolerance of 0.5 m is a pick, not from a source. It is half the 1 m cell. The 2 percent miss rate is also a pick.

Cost: step 3 is the main cost. Mesh count is the risk. A 3 km wall line at 8 m spacing is about 400 pieces per row. Nanite and a cull distance of 0 (as Epic does for cliffs) should hold, but nothing was measured.

## Not verified

- No Megascans asset was opened. Which free pieces fit sandstone, and whether they are Nanite, is open.
- Nothing was run: no PCG graph, no patch, no hole, no mesh.
- The USGS Geolex page (403), the ASPRS paper (404) and the Houdini and Gaea pages were not read in full.
- Old Man's Cave numbers come from a 1953 circular. Today's surveys may differ.
- The paper's thresholds are for Blue Mountains sandstone and 100 points per m2 lidar. Not tested on Ohio 1 m data or on its point density.
- How a database of named caves is accessed and how accurate it is.
- Whether our read-back reads the base edit layer or the flattened Landscape (matters for route D).
- The cost of 400 or more Nanite wall pieces on the 8 GB card.
