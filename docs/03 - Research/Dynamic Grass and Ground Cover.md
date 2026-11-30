---
updated: 2026-11-30
type: research
source: Epic pages read 2026-11-30 (PCG GPU processing, PCG generation modes, runtime hierarchical generation, Nanite Foliage, 5.7 forum release post), a forum thread on runtime PCG cost, a Kodeco grass tutorial, search summaries of the GDC talks. In-repo notes read first. Nothing was run, no Unreal started
---
# Dynamic grass and ground cover (UE 5.9)

Read, not run. Ground cover that moves, how shipped games did it, what it costs. Feeds lane gp (pick 1, route A).

## The routes in 5.9

| Route | Density and reach | Wind | Status | Read |
|---|---|---|---|---|
| Landscape Grass Type | In-repo recipe: 10 to 40 per 10 m2, end cull 3000 to 6000 cm ([[Landscape Material Grass and Water]]) | Static mesh WPO in the material | Old, stable | Engine makes it near the camera, stores nothing. Page body for grass settings would not load, so cvars are unread |
| PCG runtime, CPU | Grid cells made around a generation source. Radius per grid size | Whatever the mesh has | PCG framework production-ready since 5.7 [DigitalProduction](https://digitalproduction.com/2025/11/12/unreal-engine-5-7-foliage-pcg-and-in-editor-ai/) | 16 m, 32 m, 64 m cells seen in one forum report. Small grid for "grass, flowers, stones" [Epic generation modes](https://dev.epicgames.com/documentation/unreal-engine/using-pcg-generation-modes-in-unreal-engine) |
| PCG GPU runtime grass | In-repo: ~128 m cells, 10 candidates per m2, 1 ms frame budget | Static mesh only | GPU processing page says **Beta**. GPU instancing path and FastGeo **Experimental** [Epic GPU page](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-pcg-with-gpu-processing-in-unreal-engine) | Samples landscape grass maps on the GPU. Instances live only in GPU memory: no collision, no nav, no ray tracing, no distance field, no baked light, no HLOD |
| Nanite Foliage (assemblies, voxels, skinning) | Assemblies hold up to 65k part instances. Voxels take over at distance | Skinning bones, not WPO. About 100,000 bones in ~0.1 ms GPU | **Experimental**, project setting off by default [Epic Nanite Foliage](https://dev.epicgames.com/documentation/unreal-engine/nanite-foliage) | Built for trees and shrubs, from PVE meshes. The page gives no ground cover or grass guidance and no card-plant guidance |

Notes:
- The GPU page says Landscape height can be read from collision, from a runtime virtual texture (fastest, but needs the texture populated), or from a Generate Landscape Textures node (no CPU, no RVT). Skip Readback to CPU gives "significant" gains when only the GPU reads the maps. No number given.
- Epic's Witcher 4 demo (State of Unreal 2025) was shown with Nanite Foliage. The only text I could open was a forum post, not Epic's words. Nothing on ground cover [forum](https://forums.unrealengine.com/t/the-witcher-4-ue-5-6-tech-demo-state-of-unreal-2025/2610425).

## Dynamic: wind and interaction

| Need | How | Limit |
|---|---|---|
| Wind on trees and PVE plants | Dynamic Wind plugin, bones in simulation groups, skinned instances [Epic Nanite Foliage](https://dev.epicgames.com/documentation/unreal-engine/nanite-foliage) | Experimental. Global direction only. No near-field sim. **No collision with players or objects**. Needs JSON import |
| Wind on grass cards and blades | Vertex shader sway in the material (WPO): height mask from vertex colour or UV, noise panned along one wind vector | Tied to static meshes. No engine-made gusts, you author them |
| Gusts across a field | Ghost of Tsushima: one authored wind vector, strength varied by time-varying Perlin noise over the map. Gusts show on big fields [Game Developer](https://gamedeveloper.com/design/using-vorticles-to-simulate-wind-in-i-ghost-of-tsushima-i-) | Gives the look of wind travelling |
| Bend under a body or downwash | Scene capture of a trail or particles into a render target of direction colours (value x 0.5 + 0.5), read once in the grass material's WPO. Scales better than one sphere mask per actor [Kodeco](https://www.kodeco.com/6314-creating-interactive-grass-in-unreal-engine-4) | UE4 tutorial, small field, no cost figure. Not tested on Landscape grass |

For a drone: one downwash cone as a render target brush under the drone, grass samples it. The Dynamic Wind force component (cone, radial) in [[PVE and Wind]] covers skinned plants only, and the Epic page says it has no collision.

## Tricks from shipped games

Most primary talks were gated or too large to open. Only what a page said is listed.

| Trick | Where | Verified |
|---|---|---|
| Grass blades generated on the GPU, each with its own look and motion. Talk covers memory limits and making thousands of blades read as a natural field | Ghost of Tsushima, GDC 2021 [vault page](https://gdcvault.com/play/1027214/contactUs) | Description read. Slides not read |
| Noise groups blades into clumps and varies height, colour, direction. Wider blades, fewer of them at distance. Blades stretched in view space | Same talk, via third-party write-ups (search summaries) | **Not verified** |
| About 83,000 blades on screen in ~2.5 ms | A blog teaser, no source | **Not verified** |
| Data-driven placement. Ecotopes set asset type, distribution and colour. All inputs are 2D maps streamed in sections. 500+ asset types, 100,000+ objects, ~250 us GPU average | Horizon Zero Dawn, GDC 2017 (van Muijden) (search summary of the PDF, which was too big to open) | Summary only |
| Cull distance steps by plant size. Ferns 10,000 to 20,000 cm (or 12,800 to 25,600), seedlings 12,800 to 25,600, dead leaves 6,400 to 12,800. Ground cover scale 0.3 to 0.66, density filter off a single `ClutterDensity` | Epic Electric Dreams, dump read in [[Electric Dreams PCG Graphs]] | Read in repo |
| Alpha-masked cards cost overdraw and a mask function. Epic's own reason for Nanite Foliage | [Epic Nanite Foliage](https://dev.epicgames.com/documentation/unreal-engine/nanite-foliage) | Read |

Common practice, not confirmed by a source I opened: colour variation by noise and a data mask, normals pulled toward terrain on cards, density falloff with distance, cards for low cover and geometry for hero plants. RDR2, Forbidden West and Valley of the Ancient: no usable primary page found.

## Costs on an 8 GB card

No measurement for 8 GB exists in anything I read. Epic's GPU page gives no instance counts or timings.

| Item | Number | Source |
|---|---|---|
| PCG runtime cell cost | Spikes ~1 ms after the 5.7 runtime update. CPU budget 500 us. Up to one third of time in `GetDependenciesCRC`. Epic said scheduler and GPU gains come in 5.8 | [forum thread](https://forums.unrealengine.com/t/runtime-cost-in-pcg-hierarchical-generation/2708776) |
| Default PCG frame budget | `pcg.FrameTime` 16.667 ms. 16 components generate in parallel | [Epic generation modes](https://dev.epicgames.com/documentation/unreal-engine/using-pcg-generation-modes-in-unreal-engine) |
| Epic tips for runtime | Turn off the PCG cache, load shared GPU data once at Unbounded, trim GPU attributes, cap concurrent generation, try FastGeo | same forum thread |
| Nanite Foliage memory | One demo tree 36 MB to 2.7 MB streamed. Asset 3.5 GB to 29 MB | [Epic Nanite Foliage](https://dev.epicgames.com/documentation/unreal-engine/nanite-foliage) |

## Recommendation for this site (5 lines)

1. Keep route A from the lane note: Landscape Grass Types for low dense cover (grass, sedge, clover, moss), over the whole site, stored nothing.
2. Put ferns and forbs in the existing PCG branch on placed instances, near the camera, with Electric Dreams style steps: weight mix, cull 10,000 to 20,000 cm, scale 0.3 to 0.66 for small cover.
3. Make grass wind a material job: one world wind vector (the same one the trees use), gusts from a scrolling noise.
4. For drone downwash, build one render-target brush under the drone, read in the grass WPO. Prove it on a small fixture first.
5. Hold PCG GPU runtime grass until a measured test on the 8 GB card says it beats grass types. Do not use Nanite Foliage for ground cover.

## Not verified

- Every number is read, none measured. No frame cost on the 8 GB card.
- No 5.9 grass feature found. 5.9 release notes did not load (empty page). The 5.7 and 5.8 forum posts were read, but from summaries by the fetcher.
- Landscape Grass Type doc page body would not load. Cvar names `grass.densityScale` and `grass.CullDistanceScale` were only seen as headings.
- Ghost of Tsushima, Horizon, RDR2, Forbidden West, Valley of the Ancient: slides and talks not read. Clump and normal tricks come from search summaries only.
- Epic's Witcher 4 words on voxels, assemblies and skinning were not read, only the Nanite Foliage page that describes the features.
- Whether grass bend by render target works with Landscape grass types is not shown by any source.
