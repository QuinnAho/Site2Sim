---
updated: 2026-11-29
type: research
source: a research agent on 2026-11-29, from vendor pages, docs, source files and forum threads fetched through a summarising tool. Nothing was run. Asked for by D-040
---
# Geo plugin prior art, and free Quixel in a paid plugin

Builds on [[Buy vs Build]] and [[Enterprise Prior Art and Standards]]. Not repeated here: the buy-or-build verdict.

## Takeaways

Three ideas worth taking:
1. **Rule tables the user edits.** Landscaping System maps a land-use class (`fclass`) to a paint layer by checkbox, and a shape class to a mesh, spline or Blueprint. We hard-code that mapping. Make it a JSON rule file read by the land cover and placement modules. Goes in the land cover stage and the asset slot.
2. **Grow the world, don't redo it.** TopoFetch anchors the first import and puts later imports at "its true real-world offset". Our site package already has a site-centred frame, so add an optional shared anchor to the manifest, so two sites tile side by side. Goes in the package manifest and [[Georeferencing and Frames]].
3. **Vector features as a vegetation fallback and as buildings.** Real World Terrain makes trees and grass from OpenStreetMap, and TopoFetch makes OSM building blockouts with estimated heights and facade variants. We use only the canopy model for trees and have no buildings yet. Add an OSM tree and wood module for sites with no canopy model, and a footprint-extrusion module. Goes in the vectors stage ([[Geodata Vectors]]) and [[UE 5.9 Buildings and Roads]].

License, in two lines: the Fab Standard License lets a user ship free Megascans inside their own commercial project, and bans redistributing the assets on their own. Bundling Quixel files inside a paid plugin is likely not allowed, and a plugin that has each user fetch them with their own Fab account fits the text but no Epic wording confirms it. Ask Epic in writing before building the product on it.

## 1. How each tool does it

### Landscaping System (Ludic Drive)
Opened: the docs repo's `automation.md`, `landcover.md`, `landscapingvectorinterface.md` (raw files at github.com/ludicdrive/landscaping-system-docs, `docs/`). Nothing run.
- **Terrain and scale:** DTM files merge, 1 px per m by default, changeable in the DTM options before import. World Partition tiles, default max 8192 m (per [[Buy vs Build]]).
- **Land use to materials:** "The `Landuse Types` are read from the flcass [sic] attribute of the shapes." Each material layer ticks its land-use types. One layer takes several types, one type goes to one layer. A layer with the same name as the type is pre-ticked. "Weightmaps will only be created for those landuses, which are assigned to a Material Layer." The rest falls to a Default Layer. An optional noise texture varies the blend (`landcover.md`).
- **Vegetation:** two routes, a PCG graph (`automation_create_pcg()` with `graph_asset`, `tile_indices`, `spawn_content`, example graph `PCG_Forest`) or a Blueprint placed per tile (`BP_Tree`). The docs I read say nothing on density, species or data source. So the rules are the user's graph (`automation.md`).
- **Roads and buildings:** per shape, the plugin spawns a user Blueprint at the first point and calls `OnVectorData` with the points, `GeometryName` and attributes. Roads, rivers and "buildings etc." are whatever the Blueprint builds. The only example places a point light (`landscapingvectorinterface.md`). `automation_create_blueprints()` takes `spline_mesh`, `shape_f_class`, `start_width`, `crop_to_bounds`, `max_entities`.
- **Georeferencing:** a projected metre CRS is required, geographic is refused (`automation.md`).
- **User:** import panel, or Python. Results carry `tiles_processed` and `needs_save`: "success means the operation completed, not that it changed anything".

### Cesium for Unreal
Opened: quickstart page https://cesium.com/learn/unreal/unreal-quickstart/, `CesiumGeoreference.h` and `LICENSE` in github.com/CesiumGS/cesium-unreal.
- **Terrain:** a 3D Tiles tileset actor streamed from Cesium ion, not a Landscape. World Terrain has no buildings, so OSM Buildings is a second tileset.
- **Materials and vegetation:** none from land cover. Imagery is draped. No vegetation placement in what I read.
- **Georeferencing:** a `CesiumGeoreference` actor sets lat, lon and height of the level origin on an ellipsoid, with functions between Earth-centred Earth-fixed and Unreal coordinates. The quickstart says far from the origin is normal, so turn off the World Bounds Checks.
- **User:** add tileset from the panel, set origin, press Play.
- **License:** Apache 2.0 plugin.

### TopoFetch
Opened: https://topofetch.com. Not scriptable (see [[Buy vs Build]]).
- **Terrain:** 1:1 on all three axes, sea level at zero, resolutions 1017 to 8129, World Partition, Nanite landscape on by default.
- **Materials:** 8 PBR layers: ground, road, water bed, snow, gravel, scree, rock, vegetation. Painted automatically, snow from the aerial image. How the rest is decided is not on the page.
- **Vegetation:** none. "You supply the PCG graph and scene assets." Layer weights are there for PCG to read, as ours are.
- **Roads and buildings:** roads as landscape splines with widths and gaps at bridges and rivers, bridge blockouts since 1.0.9. OSM footprints as a combined mesh with estimated heights, varied facades and roofs, 20 textures and 24 material variants.
- **Georeferencing:** the first import anchors the project (World Capture).
- **User:** Tools menu tab, search or GPS, drag a square, pick a resolution, Import.

### Real World Terrain (Infinity Code, Unity)
Opened: http://infinity-code.com/assets/real-world-terrain and the Asset Store search summary.
- **Terrain:** elevation from Bing (to 10 m), Mapbox, SRTM 90 m and 30 m. Imagery to 0.25 m per pixel. Any number of terrains, textures to 26624 px.
- **Materials:** terrain layers from Mapbox vector tile data. No land-cover rules shown.
- **Vegetation:** trees and grass from OpenStreetMap data. Species and density not stated. v4.12 adds Mapbox and Geoapify vector tiles as tree and grass sources (search summary).
- **Roads, buildings, rivers:** hand-off to EasyRoads3D, Road Architect, BuildR or a built-in building engine. Rivers as meshes.
- **User:** an editor window, no script surface seen.

### Houdini heightfields (SideFX)
Opened: https://www.sidefx.com/docs/houdini/heightfields/index.html. It covers the heightfield model only: a 2D grid, a `height` layer, a `mask` layer that limits each node. It did not cover GIS import or scatter, so I say nothing on those. Mask-driven nodes are the same idea as our masks. Houdini Engine runs it as an HDA in Unreal (only mentioned, see [[Buy vs Build]]).

## 2. Them and us

| Topic | Them | Us |
|---|---|---|
| Tree placement | A user graph or Blueprint (Landscaping, TopoFetch), OSM points (RWT) | Every tree from a canopy model, real heights, 47,870 on the site |
| Ground layers | Class to layer table in the UI (Landscaping), fixed 8 layers (TopoFetch) | 7 layers from land cover masks, rules in code |
| Rule file the user edits | Yes, Landscaping | No |
| Roads and buildings | Splines, footprint blockouts, hooks | Not built, masks planned |
| Multi-region growth | Yes, TopoFetch | No, one site per package |
| Checks | Honest result struct (Landscaping), nothing else seen | Centimetre checks, gate, provenance manifest |
| Scriptable and offline | Landscaping scripts, local files. Others online or UI-only | Yes, headless with a GPU |
| Georeference | Ellipsoid and ECEF (Cesium), projected CRS (Landscaping) | Site-centred transverse Mercator, replayed from lat, lon, alt |
| Assets | User's own (Landscaping, TopoFetch) | Free Megascans and Megaplants |

I did not find any tool that places trees one by one from a measured canopy height model. That is a claim from what I opened, not a survey.

## 3. Product side

| Tool | Price | License | Ships assets or data |
|---|---|---|---|
| Landscaping System | $49.99, Fab listing (from [[Buy vs Build]]) | Fab, terms unread | No data. Assets not stated |
| TopoFetch | Base price not shown, 30% sale to 1 Dec | "Licensed for commercial projects", data under each source's terms | Prebuilt plugin, no assets or data. User needs a free OpenTopography key |
| Cesium for Unreal | Plugin free. ion Community free but non-commercial. Commercial $149 per month individual, $524 team (https://cesium.com/platform/cesium-ion/pricing/) | Apache 2.0 | Data streamed from ion |
| Real World Terrain | $90 per seat (Unity Asset Store) | Store terms, not stated on the page | No assets, data fetched from providers |
| Houdini | Not checked | Not checked | Not checked |

Pattern: none of the four ships vegetation or materials. The user brings the PCG graph, trees and surfaces (TopoFetch: "You supply the PCG graph and scene assets"). That is the gap a generator with a bundled look would fill, and it is exactly what the license in section 4 limits.

## 4. Free Quixel in a paid plugin

Context: the full Megascans library went free on Fab, announced 5 Nov 2026, and Megaplants went free in July 2026 (twirl.tools summary, not an Epic page). Free Fab content sits under the Fab Standard License.

**Text I opened.** The Fab license summary page, https://www.fab.com/eula ("Fab Standard License"), "You may": "Use the assets commercially or privately"; "Use the assets with any compatible tools (usage is not limited to Unreal Engine)"; "Commercially distribute your Projects with the Fab assets incorporated into it". "You may not": "Resell or redistribute the asset for free on a standalone basis or allow others to do the same". The page says the summary is for convenience and the full Fab EULA binds. Quotes come through a summarising fetch tool, so check the wording on the page.

**Clear:**
- A user may ship a finished project containing free Megascans commercially.
- Standalone redistribution of the assets is banned, free or paid.
- Each user gets a Personal or Professional tier by revenue, line at $100,000 over 12 months (twirl.tools, unconfirmed on Epic's page).
- Fab needs an Epic account sign-in even for free items.

**Not clear:**
- **Bundling in a plugin.** A plugin zip that carries Quixel files is "redistribution", and the closest reading says it is banned. A Fab support article titled "Can I use Quixel Megascans content in my Fab product?" is reported by a search summary to say Megascans cannot be resold or redistributed as part of a Fab product. I could not open it (certificate error). A forum thread (https://forums.unrealengine.com/t/can-i-use-quixel-megascans-plants-in-my-scene-for-fab-marketplace-upload/2672665) shows two readers disagree on the same text, and no staff reply is in it. The full EULA's Section 4 was named there and not quoted, and I could not fetch the full EULA (403).
- **Each user fetches their own copy.** Fits the text, since each user is the licensee and nothing is redistributed. But I found no Epic statement on a third-party tool that triggers the download, and no public Fab download API (not searched for). The Fab-in-Launcher sign-in is a manual step as far as I read.
- **A generated level handed to others.** The "Projects" clause suggests yes. The full text on how much of the asset may be recoverable from a distributed project is unread.
- **Free-listing terms** can change per listing, and Megaplants has a separate seller. Read each listing.

**Read:** the safe product shape is a generator that ships zero Quixel files, names the free listings it needs, and checks the user has them. Get an Epic answer in writing before charging for it. This is not legal advice.

## Not verified:
- The full Fab EULA (epicgames.com fab-eula returned 403), its Section 4, and the Epic Content License page (403).
- The Fab support article on Megascans in a Fab product (certificate error), seen only as a search summary.
- Landscaping System's PCG docs page (404), its Fab listing license, and any vegetation density or species rules.
- TopoFetch base price, and how it maps classes to its 8 layers.
- Cesium: georeferencing and tileset pages beyond the quickstart (two doc URLs 404), and whether OSM Buildings is in the commercial plan.
- Real World Terrain: tree species and density rules, the license text, and the 2026 price and version beyond a search summary.
- Houdini GIS import and scatter pages (not covered by the page opened). ArcGIS Maps SDK was not studied.
- The $100,000 tier line and the July and November 2026 dates come from one blog (twirl.tools) and a trade article, not Epic.

## Seen on Fab, 2026-11-29: Pine Forest - PCG Biome

Shown by the owner. Read from the listing through a summarising fetch, nothing bought or run. https://www.fab.com/listings/ba535154-8bb1-40cb-8d96-e46180ee4dc2
- A PCG forest generator by EasyBiomes, $55.99. Scanned conifers, ground cover and rocks of unnamed source. Claims Nanite, World Partition with HLOD, proxy meshes for distance, wind, fixed seeds, presets in Data Table rows, spline roads and paths, editor or runtime generation. Frame times quoted for UE 5.6.
- No license text on the listing, and its flag says "Allows usage with AI: No".
- Not for the default path: paid and third party (D-040), and its trees are scattered by rules on the terrain, not placed from measured data.
- Worth taking later: HLOD and distance proxies for our trees, since nobody has measured the frame cost of 47,870 trees on the 8 GB card. Conifers come from the free Norway spruce in the Fab install queue instead.
