---
updated: 2026-11-29
type: research
source: a research agent on 2026-11-29, from NWIRO's own site, docs and changelog, two Fab listings, a forum thread and two sponsored articles, fetched through a summarising tool. Nothing was run, downloaded or bought
---
# NWIRO prior art

Builds on [[Geo Plugin Prior Art]]. Not repeated here: Landscaping System, Cesium, TopoFetch, Real World Terrain.

## Takeaways

The edge, in three lines:
1. NWIRO is a chat agent for the editor, and real-world terrain is one tool in it (3 landscape tools out of 224). We are a data pipeline with proof. They name no elevation source, resolution, or accuracy figure.
2. We place every tree from a measured canopy model with real heights. Their Biome Generator scatters meshes from the user's Content Browser, with density set by words like "make it denser".
3. We read back heights, weights and tree places to the centimetre and record source, date and license per layer. They show no check, and only say "data-source attribution" in v1.1.9 release notes.

Ideas to take (all small):
1. **A place name or coordinates as the request.** Their prompt is "Create me Lassen Peak landscape". Our request could take a place name and resolve it to a bounding box before the pipeline runs. Goes in the request and site-definition step, ahead of the data slot.
2. **Photo or existing heightmap as a terrain source.** v1.1.9 builds from a photo or a heightmap in the Content Browser. We could accept a user heightmap as a swappable terrain module, with the manifest marking it "user-supplied, not measured". Goes in the terrain slot.
3. **An in-editor tool surface for people.** Their MCP server on localhost shows demand for a chat route. We already have `uekit.py mcp call`. A thin wrapper that runs our pipeline from a prompt is possible, not core. Goes beside the request step.

Threat, plainly: low today. NWIRO is cheap ($24.99 kit, $0 to $144 a month credits), shipping, updated monthly, and has a "real elevation at 1:1" line a buyer would read as our pitch. If they add a named lidar source and tree placement, the gap narrows. Watch their changelog.

## 1. What NWIRO is

- Maker: Leartes Studios, which calls itself an Unreal Authorized Service Partner (Fab Integration Kit listing, https://www.fab.com/listings/278f28b3-69f5-44e8-bd4b-fff5e833e24f, primary page).
- Two products on Fab and Cosmos: **Nwiro AI Pro** (editor plugin, cloud service, credits) and the **Integration Kit** (one-time, runs on the user's Claude CLI, Codex CLI or a local model). Pro listing: https://www.fab.com/listings/22e3bc90-ed91-4154-8bea-21c33e6a51b7 (primary).
- Status: shipping. Forum alpha post 27 Feb 2026 (https://forums.unrealengine.com/t/leartes-studios-nwiro-your-ue-ai-assistant/2702668, primary). Kit forum listing 20 Apr 2026. Latest changelog entry 14 Oct 2026, Pro v1.1.13 and Kit v1.0.14 (https://docs.nwiro.ai/changelog, primary).
- Engines: Kit "5.5+", 5.8 added in both listings. Windows, macOS in progress. A few tools need 5.7 or newer (https://leartesstudios.com/nwiro, primary).
- Fab ratings: Pro 4.6 (117), Kit 4.7 (161). One company, no second NWIRO found.

## 2. Landscapes

- Claim: "Turn any place on Earth into terrain right inside Unreal Engine, built from real elevation data at true 1:1 scale." Prompt example "Create me Lassen Peak landscape" (https://nwiro.ai, primary, marketing claim).
- **Source, resolution, CRS: not named** on the site, the product page or the tools reference. I looked at all three.
- Output: "Native UE Landscape", "Fully Editable", heightmap saved to the Content Browser (https://nwiro.ai/nwiro-pro, primary). So it is a Landscape actor from a heightmap, not a mesh or Cesium tiles. World Partition and tiling are not mentioned.
- Timeline from the changelog (primary): v1.1.8, 2 Jul 2026, "pulls elevation data and builds a heightmap-based landscape". v1.1.9, 14 Jul, terrain from a photo, build from a Content Browser heightmap, better location matching, higher-resolution panels, source links. v1.1.13, 14 Oct, Landscape window and Library. Kit v1.0.14, 14 Oct, landscape for the Kit on credits, third-party data notices.
- Whether it is georeferenced (a stored lat, lon, origin) is not stated. "True 1:1" is a claim.
- AI is used to parse the prompt and call tools. The elevation is described as real, not generated. How "Photo to Terrain" works is not described anywhere I read.

## 3. Materials, vegetation, assets

- The tools reference lists Landscape as 3 tools: "heightmaps, layers, material assignment" (https://docs.nwiro.ai/reference/tools, primary). Another summary says create, set material, get info (search summary only).
- **Biome Generator** (Pro only): plans layers (canopy, understory, ground, accents), scans the user's Content Browser for static meshes matched by name, compiles a PCG graph. Aim for 4 to 8 meshes per layer. Density comes from prompt words. Constraints are keywords: around, near, avoid, clustered, scattered, along the spline (https://docs.nwiro.ai/nwiro-pro/biome-generator, primary).
- Whether it reads landscape paint layers: not stated. No land cover data is mentioned.
- Assets: the user's own, or a demo pack "Stylescape HD", 6 biomes, 224 meshes. Quixel is not mentioned. Generated 3D comes from Meshy and Tripo, textures from fal, HDRI and images from a model (https://leartesstudios.com/nwiro, primary).
- So real data covers the heightmap only. Placement and look are invented from words.

## 4. Automation

- A C++ dispatcher inside the editor process, "No Python bridge" (https://docs.nwiro.ai/reference/architecture, primary). Headless is not addressed, and it reads as needing a running editor.
- MCP: the Kit starts a server on `localhost:5353/mcp` with no authentication, for Claude Code, Codex, Cursor, Windsurf and VS Code (https://nwiro.ai and https://docs.nwiro.ai, primary).
- Claims: 224 tools in 37 areas plus 867 native tools (https://leartesstudios.com/nwiro, marketing claim).
- Pro chat goes to a cloud service. The Kit has no backend. Batch runs: not described.

## 5. Accuracy and checks

- No height accuracy, position error or validation is claimed on any page I read. There is a `get_landscape_info` tool, which reads a landscape back, but its output is not documented.
- Proof shown: none. "Clear data-source attribution & consent" is a v1.1.9 release-note line only.
- Users on the forum say it overpromised, and one reports it stopped working after an update (Aug 2026, forum thread, primary). The maker agreed it can not yet build interiors.

## 6. Business

- Pro plans: Free (5 one-time prompts), Starter $9 a month billed yearly ($12 monthly), Plus $36 ($48), Studio $144 ($192). 1 credit = $1 (https://nwiro.ai/pricing, primary).
- Kit: about $24.99 one-time per seat (Fab structured data). Pro plugin itself is free on Fab with a credit system.
- License text on both Fab listings: not shown.
- Target: UE5 creators and developers, mainly games and film-style scenes. No simulation, defence or digital twin claim seen.
- Funding: none stated. Two 80 Level articles are tagged sponsored (https://80.lv/articles/introducing-nwiro-ai-pro-the-ultimate-unreal-engine-copilot, 28 May 2026, and https://80.lv/articles/connect-your-favorite-ai-models-directly-into-unreal-engine-with-nwiro-integration-kit, 4 Jun 2026).

## 7. Them and us

| Topic | NWIRO | Us |
|---|---|---|
| Terrain data | "Real elevation", source and resolution unnamed | 1 m lidar, named, dated, licensed |
| Scale and position | "True 1:1" claim | Metric, site-centred frame, shared anchor |
| Engine form | Landscape from a heightmap | Landscape, weights, commandlet |
| Ground layers | Material assignment tool, details unseen | 7 layers from land cover masks |
| Trees | PCG scatter from user meshes, density by prompt | 47,870 from a canopy model, real heights, nature rules |
| Assets | User's own, demo pack, generated 3D | Free Megascans and Megaplants |
| Checks | None shown | Centimetre read-back, gate |
| Automation | Editor-bound MCP, chat | One command, headless with a GPU |
| Photo or user heightmap input | Yes | No |
| Price | $0 to $144 a month, $24.99 kit | Not a product |

## 8. Edge

- **Ahead:** named sources and licenses, measured tree placement, proof, a headless one-command path, tiling by anchor.
- **They are ahead:** a chat front end, a place-name prompt, photo and heightmap input, a polished shipping product with monthly releases and paying users.
- Keep investing in the checks and the manifest. That is what a buyer can not get from a prompt.

## Not verified:
- Which elevation provider, resolution, CRS and size limits their landscape tool uses. No page names them.
- Photo to Terrain method, and the full landscape tool parameters (the docs page returned none).
- Whether Biome Generator reads paint layers.
- Fab license text, Fab release dates, the Kit price beyond structured data.
- All claims are vendor claims. Nothing was run.
