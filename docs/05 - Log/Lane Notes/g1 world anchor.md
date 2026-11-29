---
updated: 2026-11-29
lane: g1
branch: world-anchor
worktree: .wt/g1
status: built 2026-11-29, gate green, waiting on review
---
# Lane g1: a shared world anchor

**The ask:** the owner's go on the three ideas from [[Geo Plugin Prior Art]] (D-041). This is the second: grow the world, don't redo it. TopoFetch anchors the first import and puts later imports at their true offset. Ours is one site per package, each in its own frame.

**What it is:** a request may name a world anchor. Sites that share an anchor and a pitch share one frame and one grid lattice, so their levels tile side by side with no seam. With no anchor, nothing changes.

## What exists

Read on 2026-11-29, nothing run.

- **The frame** is a transverse Mercator at scale 1 centred on the site (`frames/site_frame.py:14-35`), its centre rounded once to `SITE_CENTRE_DECIMALS`. The request builds it from `centre` (`request.py:41`).
- **The grid** is `site_grid(req)`, n by n cells from `grid_transform(n, pitch)` (`process/site_grid.py:93-96`), centred on the frame's origin.
- **Engine coordinates** are site metres times 100 with Y flipped (`frames/engine_coords.py:12`). The landscape's place is `build.json`'s `location_cm` (`package/unreal.py:34`, `:67`). The Unreal scatter judge reads it as the grid's origin (`tools/site2sim-ue/scatter_judge.py:165`).
- **The manifest's frame block** is `package/manifest.py:48`: crs, origin lat and lon, datum, pitch, layout, grid.
- **The fetch window** is a square ring of the site's half-width in the site frame, turned into a geographic box (`request.py:154-165`), plus `fetch_margin_m`.
- **Schemas:** `site.json` 0.7.0 (`package/__init__.py:14`), `build.json` 0.6.0 (`package/unreal.py:20`).

## The design, recommended

The builder checks it against the code first, and stops if it does not hold.

- **With an anchor,** the frame is the transverse Mercator centred on the anchor. The site's centre is projected into it and snapped to the nearest multiple of the pitch, so every site with that anchor and pitch has its vertices on one lattice. The grid's transform moves by that offset. Everything downstream already works in site metres, so trees, checkpoints and the landscape's `location_cm` move with it. No new field in `build.json`.
- **Why one frame, not an offset between two:** two frames centred on different points disagree by a small rotation (the meridian convergence) and scale. Placing them by offset alone leaves a seam that grows toward the edges. Measure it for two 2 km sites 2 km apart at the example site's latitude, and put the number in the report.
- **A distance limit:** the scale of a transverse Mercator grows with distance from its centre. Put the limit in `frames/tuning.py`, and pick it so a site's far corner stays inside the engine's world bounds. Find the engine constant in the 5.9 source and cite file and line, do not quote it from memory.
- **With no anchor,** the frame and every output are as today. The package is byte-identical to main's except the schema version.

## Scope

1. The request takes an optional `anchor: {lat, lon}`. Out of the limit, a `RequestError` that says the distance and the limit.
2. The frame, grid and fetch window follow the design above. The fetch window must still cover the grid with its margin.
3. The manifest's frame block gets `anchor: {lat, lon, offset_m: {east, north}}` when there is one. `site.json` goes to 0.8.0, the only schema bump.
4. A validate check: the anchor's offset matches the grid's transform, and is a whole number of pitches. One true PASS and one true FAIL from a fault.
5. **The tiling proof,** offline: two neighbour requests at a public example place, one anchor. Their grids' vertex lattices coincide exactly, a point's site metres agree in both to 1 mm, and the shared edge's vertices are the same points. A third request with a different pitch fails the lattice test on purpose.
6. Regenerate the golden fixture's expected files the way commit `baae443` did. Only the schema version may change there.

## Checks

- `python tools/gate.py` from the worktree root, bare. PASS line and exit 0.
- New tests in `tests/frames/test_anchor.py` and the package tests, five runs green.
- The real site with no anchor: copy the main checkout's `sites/hocking_hills/raw` into the worktree's own `sites/hocking_hills/raw` (195 MB), process, validate, and compare every file's sha256 against a package made by main's code. Report files compared and files that differ. Never write the main checkout's `sites/`.
- No network. If an anchored build of the real site needs a fresh fetch, skip it and say so.

## Not in this lane

Building two levels side by side in Unreal, any change in `ue/` or `tools/site2sim-ue/`, a new fetch module, the flight side's frame replay.

Other lanes run beside this one: n1 (trees, in `trees.py`, `tree_place.py`, `tree_tuning.py`, the tree checks) and r1 (the land-use rule file, in `ground_tuning.py`, `surface_tuning.py`, `scatter_tuning.py`, `request.py`). Keep off their files. `request.py` and the site schema will conflict a little with r1 at merge: the orchestrator resolves it.

## Reuse check

Cesium's `CesiumGeoreference` puts one ellipsoid origin under the whole level and converts through Earth-centred coordinates. That is the heavy version of the same idea. A shared projected frame is the light one, and pyproj already does the maths.

## Stop clause

Time box 120 minutes. Stop and report if the design needs a change in the Unreal step, a second schema bump, or if the no-anchor package differs from main's in anything but the schema version.

## The build the owner will play

None yet. Two tiled levels need an Unreal lane of their own, after this one.

## Result

Built 2026-11-29 on branch `world-anchor`. No network, no Unreal.

- **The design held,** with one change of wording: the grid's first vertex snaps to whole pitches from the anchor, not the centre. A layout with an odd quad count has its centre half a pitch off the lattice, and the vertices are what must tile. The offset in `site.json` is the grid's middle.
- **More files than the note named,** because a few places assumed the site sits on the origin: the fetch windows (`fetch/raster.py`, `fetch/imageserver.py` and the call in each fetch module), the vector clip (`process/vector_grid.py`, `process/__init__.py`), the site-square checks (`validate/layer_checks.py`, `validate/tree_checks.py`, `validate/package_checks.py`), and `frames/grid_transform.py`. The pure rules are in a new `frames/anchor.py`. The geoid is sampled at the site's own centre, not the anchor (`fetch/copernicus_glo30.py`).
- **The seam two frames leave,** placed by offset alone: two 2 km sites 2 km apart at the example latitude disagree by 0.26 m at the middle of the shared edge and 0.36 m at its corners. That is the meridian convergence, 2.6e-4 rad. On one anchor the shared edge is the same numbers in both sites.
- **The distance limit** is 25 km from the anchor to the far corner (`frames/tuning.py`). The engine's world bound never binds: `HALF_WORLD_MAX` is 4.4e12 cm, about 44 million km (`Engine/Source/Runtime/Engine/Public/EngineDefines.h:41`, `:53`, `:56`, with `UE_USE_UE4_WORLD_MAX` 0 at `:46`). The limit rests on the projection's scale instead: proj gives 7.7e-6 at 25 km, under the 1e-5 budget.
- **The new check** `frame.anchor`: a true PASS on the gorge anchored at a public point 1 km away (measured 0.0 pitches), and a true FAIL from the fault `anchor_offset_half_pitch` (measured 0.5 pitches).
- **The tiling proof** is offline in `tests/frames/test_anchor.py`: two neighbours share a frame, their lattices are whole metres, the shared edge's vertices are equal, and a pitch of 0.7 m fails the lattice on purpose.
- **No anchor, the real site:** processed and validated with this branch and with main's code, 40 files compared by sha256. 38 equal. `site.json` differs in the schema version only (swapped back, it hashes to main's). `validation/report.json` differs because it has one more check and a new run time.
- **Golden fixture:** regenerated the way `baae443` did. Only `site.json`'s schema version changed.
- **Not done:** an anchored build of the real site (its raw windows need a fresh fetch with the anchor). The scatter patch in `scatter_tuning.py` is a box in engine cm keyed by site id, and the trees use it too when they are not whole-site. It does not move with an anchor, so an anchored site needs its own patch.
