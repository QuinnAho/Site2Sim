---
updated: 2026-11-29
lane: g1
branch: world-anchor
worktree: .wt/g1
status: dispatched 2026-11-29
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
