---
updated: 2026-11-29
---
# Known

What is known, and what is not verified yet. It was a section of the [[Board]] until 2026-11-27 and moved here to keep the Board small. Open it when a task touches one of these. Delete a line when it stops being true.

- Research notes say what was read, not what was run. What has been run in Unreal so far: the kit's probes, a public Fab search over MCP, the landscape recipe on a 127-vertex fixture (x3), and the three VerifyKit tools with their smoke check (0c).
- Assets through Fab work with no click after the owner's sign-in (x2), and a saved scan survives a restart (x2b). An import stays in memory until it is saved, the save has to run twice, and only the asset registry shows when an import is done. The oak pack is on disk in the owner's project, ignored by git. The editor rewrites a tracked config file with a default preview profile whenever an asset preview opens: it was restored once, and will need the same again.
- The project file now names the kit's folder as a plugin folder and turns on the VerifyKit plugin, editor only. The owner's project was opened through the kit after the merge and lists the toolset.
- A fresh editor refuses tool calls for about 7 seconds after its port answers. The kit waits for it. A tool call takes about 1 s, of which the engine needs under 0.1 s: the rest is not explained yet.
- A level build runs as the commandlet with `-AllowCommandletRendering`. The plain commandlet saves the data but leaves the terrain flat, and opening the level later does not repair it.
- The first landscape build on a cold shader cache can sit silent for 5 minutes. Give that run `--no-progress-sec 900`. A warm start on a cold cache once sat over 15 minutes with idle workers and was stopped, and the second try passed. A frame capture can block on a shader compile the same way.
- The real-size terrain (2017 vertices) is built and read back in the owner's project ([[2a terrain level]]). A material from library surfaces is built and read back there too ([[2b ground material]]). A Nanite landscape with displacement is proven in a worktree only, behind its switch.
- A Megascans surface's 2K size has no height map. The 4K size has one, as its own texture. The build wants the 4K size and fails with the listing's link when it is missing.
- Landscape displacement runs in the landscape's own space, so its size is divided by the Z scale. On walls it still runs about 4 times too large.
- The editor warns that cached lighting in Lumen and the real-time sky capture will be clipped. Read in the engine source on 2026-11-29 (`PostProcessEyeAdaptation.cpp:202-275`): `r.EyeAdaptation.CachedLightingPreExposure` defaults to 4, which covers exposure up to 12, and lane 2c's real sun at EV100 12.5 sits just past it, so the brightest cached bounce and sky light get capped. The engine's own help says 8 covers the full physical range (-4 to 16). Set to 8 in `ue/Config/DefaultEngine.ini` on 2026-11-29 (D-050), and read back in a fresh editor as 8, `LastSetBy: ProjectSetting`. That the on-screen warning is gone was not seen.
- Other apps on the graphics card count toward a lane's video memory stop. On 2026-11-29 lane v1 part 4 stopped at 7,870 MiB on its first export while a game held memory: with no Unreal open the card still read 6,172 of 8,192 MiB (`nvidia-smi`). Past sessions with nothing else open peaked at 5,000 to 5,900. Read `nvidia-smi` before an editor session.
- The frame capture ignores exposure and its paths are relative to the editor's working folder, so `--out` has to be absolute. `s2sue frames` does not wait for the editor's slow tasks and can need a second try.
- A landscape material's own statistics read empty outside a landscape, so instruction and sampler counts are read from its nodes.
- The gate covers the Python side only, and CI runs it on every push. Tests that need downloaded data skip when it is absent, and the verdict line says how many skipped. CI has no data, so it always skips those.
- Nothing Unreal runs in CI. The kit's checks run on the dev PC only.
- Every Python name in the material, grass and water notes is inferred from its C++ name. The PVE and wind names were run in experiment x4, and its note says which exist ([[x4 pve trees and wind]]).
- From x4: the pack's trees need Nanite foliage, a project setting that is on since D-028, with the two plugins. The kit's editor is started detached and its level viewport does not draw, so a frame cost cannot be read in it. Python in 5.9 has no getter for a world subsystem. A saved PVE export rewrites foliage meshes inside the pack it came from. The fix that worked in v1: hash the pack before and after, export with save off, and save only the dirty packages under `/Game/Sites/_grown`. That is not enough on its own: the pack parts left dirty in memory get autosaved, and the next editor start restores them into the pack through its Restore Packages dialog. Two twig parts changed that way after part 1 (found 2026-11-29). Hash the pack before every start, not only after each export. Video memory climbs with every PVE export in one editor session (5,178 to 7,883 MiB over four exports in v1 part 3a, on the 8 GB card), so restart the editor every three exports.
- The engine's local shader cache lives on the system drive. It refused writes during x4, when that drive was nearly full (D-025). The drive has room again since 2026-11-27 (D-026). Launches keep their shaders now: the editor was warm in 32.8 s in v1 part 2 on 2026-11-29, against 1,771 s in part 1.
- The local pre-push hook finds its term list from a worktree since 2026-11-27. Before that it blocked every push from one.
- Each fetch module's terms were read by its builder and are in its record ([[Third Party]]). No terms page was found for LANDFIRE: its product metadata says no constraints. The Fab license text that could be read says nothing on machine learning (D-008).
- Not verified in the fetched data: the canopy map's no-data value and image dates, what the forest type map's value 0 means, and whether the imagery service resampled.
- Lane 1c is merged through step 4: the package, 35 checks, and rungs V1 and V2 of the ladder. On the real site 31 checks pass, one is over its starting value without gating (roads sit 1.6 m west of the imagery), and three say "no result" because their match is too weak to trust.
- Rung V1 is proven by four faults and does not gate. It had 46 open cells to compare here, and a site with no open ground gives it no result.
- No registration check gates yet. Two faults, a layer moved by 3 cells and vectors rotated by 2 degrees, are listed as not caught at gating strength. Tests show the measures move under them.
- Two checks, the ground shares and the tree stand, only print numbers. They compare nothing and still count as passed.
- The masks and the tree table are unmeasured: there are no labelled points and no lidar canopy yet, so the checks prove they are well formed, not that they are right.
- A third of the tree table is trees the canopy map really shows. Two thirds are filled in, marked as such.
- The canopy against the imagery gives no result: its best match, 2 m south, is too weak to trust (0.629 against 0.625 with no shift). So how well the canopy map registers is still unknown.
- All seven source windows for the first site are on disk ([[1b fetch]]). The square holds 107 m of relief, a slot gorge, a valley and a lake. It is a busy park, not empty: 41 buildings, about 33 km of roads and trails, a campground.
- The mapped streams and the lake outline come from the older national hydrography lines and sit tens of metres off the lidar terrain in places.
- The Overture release is pinned at 2026-11-18.0 in the fetch tuning. Its files are public for about 60 days, and the schema breaks on 2026-12-16, so the pin needs a new look before mid January 2027.
- The aerial imagery service refuses exports near its own stated limit, so the imagery comes in 16 chunks and takes a minute.
- A world anchor (lane g1) is proven offline on the golden fixture and by tests, not on a real anchored site, which needs a fresh fetch: raw windows are tied to the anchor by their site hash. The scatter patch (`scatter_tuning.PATCHES`) is in engine centimetres per site, so it does not follow a site that names an anchor.
- The tree csv from lane n1 keeps its old columns as they were, so today's Unreal step places a moved detected tree at its crown spot, upright. The trunk and lean columns wait for n1's Unreal half. No frame of a leaning tree exists yet.
- The terrain's grid is NAD83 and the site frame is WGS84. The default shift between them is good to about a metre. Lane 1c records what was applied, and rung V2 measures it.
- Acceptance data for [[Validation]] has no protected home yet. A worktree only hides it from a builder.
- The Zurich contact sheet and track plot were made by a one-off script outside the repo.
- `preview.py` carries a file-level lint exemption for its long embedded lines.
- The landscape Python API is marked experimental for 6.0. The engine stays at 5.9.0.
- One Unreal process at a time on the dev PC, and the level build needs the GPU.
- The project has ray tracing on. The first shader compile was slow, and it costs video memory on an 8 GB card.
- Slice 2, the closer layer, is being researched for the first time (D-022). Before that only the Mesh Terrain seam idea existed.
- The first terrain frames colour the ground by mask in flat colours. That is a debug view. The real ground material uses library surfaces chosen by mask, and the aerial image is never put on the ground (D-022).

- The data drive's free number cannot be trusted: it reports about 93 GB more room than the drive really has. When the real room ran out on 2026-11-27, writes failed while plenty showed as free. Prove room with a real write of about 1 GB.
- An Unreal run that hits a full drive leaves truncated files behind: the generated level, the asset scanner's cache in `ue/Intermediate`, and the editor's own per-project settings in `ue/Saved`. The next start then crashes in the asset scanner. The repair that worked: delete the generated level and that cache, and build again.
- Run one gate at a time while Unreal runs. With the CPU full, the kit step times out at 300 s and the gate fails. A rerun once the load drops passes.
- The check's repeat rules need a dump from an earlier build: `s2sue check ... --trees-repeat <dir>/trees_dump.json --scatter-repeat <dir>/scatter_dump.json`.
- The landscape is drawn as triangles, not as a bilinear surface. Anything placed on the ground reads it that way (`tree_place.py`).
- The first load of a Megaplants tree builds its Nanite data: 60 to 145 s for small ones, 5 to 12 minutes for big trees inside a long script. Every editor tool waits meanwhile. Time one load before a loop over many trees. Whether the bones can be read from the `_Skeleton` asset alone, without loading the mesh, is not tried.
- Fab installs and a long engine script cannot share the editor. An install call answers "running a slow task" until the script ends.
- A loop that loads every tree in one `execute_python` call keeps them all in memory. The skeleton dump of 2026-11-29 grew the editor to 43 GB private after 132 trees (about 0.3 GB each) on a 32 GB PC, paging hard and slowing tool calls from under 1 s to 28 s. A garbage collect frees none of it: 61.1 GB private before and after, at 145 trees, since the editor keeps loaded packages. Reading the `_Skeleton` asset instead of the mesh, or unloading each pack's packages (`EditorLoadingAndSavingUtils.unload_packages`) between chunks, are the routes left, neither tried yet.
- A Fab install can create a new top-level folder under `ue/Content/` that no ignore rule covers: the older Megascans packs made five on 2026-11-29 (ignored since `1f34896`). Run `git status` for untracked `ue/Content` after every install.
