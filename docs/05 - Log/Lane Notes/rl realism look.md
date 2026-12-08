---
updated: 2026-12-08
---
# Lane rl: the realism look

What the level still lacks beside a real forest, found by measure and by eye, then fixed in order of size.

## The ask

The owner flew the leaf level on 2026-12-08 and said it still lacks some realism, and asked to find out what it is. Then carry on with the plan. It was said before a night run, with leave to take assumptions when the work runs out (D-073).

## Branch

`geometry-ground` in `.wt/gg`, brought up to main on 2026-12-08. The fixes continue lane [[gg geometry ground]]'s block 3, so they share its branch, its package (`.wt/gg/sites/hocking_hills`) and its level, `/Game/Sites/hocking_hills_leaf/hocking_hills_leaf`. Unreal runs go from the main checkout on a local integration branch ([[Known]]).

## What exists (2026-12-08)

- The leaf level at its defaults, and its frames: `.wt/gg/.runs/gg/block3b/frames/leaf_eye__fix2.png` and `leaf_up10__fix2.png`.
- A judge that tells geometry from a flat material, a colour mix measure and a black check ([[gg geometry ground]]). None of them compares a frame with a real photo.
- Research on structure: [[Forest Structure Rules]], [[Understory from Inventory]], [[Leaf Litter Albedo]].
- A cure for dark surfaces and exposure that is built and off, since canopy shade went black with trees in ([[Board]]).

## The orchestrator's first look, before any measure

Seen in the two frames above and in `.runs/tc-level/cmp_forest_above_120m.png`. These are guesses to test, not findings.

1. **Light.** Shade is close to black and sunlit ground is pale. A real forest interior is lit by the sky and by light through the leaves, and a camera exposes for the shade.
2. **Too much sun on the floor.** Large sunlit patches reach the ground. Under a closed canopy the sun arrives as small flecks.
3. **Past the leaf tile the ground reads as sand.** The flat surface takes over at about 15 m, pale and pebbly.
4. **Green leaves lie on the floor.** In summer the floor is last autumn's brown litter.
5. **Bare poles.** Straight trunks at even spacing, one species, no root flare, nothing between the floor and the crowns: no shrubs, saplings or low branches.
6. **No air.** Far trunks are as crisp and dark as near ones. No haze, no shafts.
7. **From above** the canopy is dark olive with black gaps where a real one is bright and soft.

## Scope

1. **The reference.** 12 to 16 real photos with a free license, in `.runs/realism/ref/` with `sources.json` (not in git), and the numbers a forest of this kind is known by: [[Forest Realism Reference]].
2. **The facts.** What the build sets today for light, trees, ground and terrain, with file and line: `.runs/realism/facts.md` (not in git).
3. **The realism read.** A pure Python measure of a frame beside photos of the same view: how much is black or clipped, the stops between shade and sun, the share of sunlit floor, green at trunk height, the floor's colour, and how the darkest tones lift with distance. Per view it gives the photos' band, the frame's value and a ranked list of gaps. It is a crude judge: it sees tone and colour, not shape.
4. **The diagnosis.** The gaps in order, each with its cause in the build, its fix, the lane that owns the fix and whether that has a go. Written here and in the night's report.
5. **Fix passes** on the leaf level, one step alone and a frame each, read before and after. Every value is a tuning name, off or unchanged in the default build.
6. **The report**, with the frames to open.

## Checks

- `python tools/gate.py`, bare, in the worktree.
- The read's test file runs five times before it counts, and each check is seen to pass and to fail.
- A fix is proven by a frame at a held exposure and by the read's numbers, before and after.

## Not in this lane

- Anything on in the default build.
- Moving measured data: heights, tree places, sizes (D-022).
- The photos as textures. They are a reference to measure against, never a material (D-022).

## Seams

- A measure is one function in the read, and a view's band is data from the photo set. More photos is more rows in `sources.json`.
- A fix is a tuning name or a step file. Dropping one is one edit.

## Stop

- The pool under 2 GB, the card over 7,800 MiB, the same proof failing three times.
- An Unreal process this lane did not start: wait, check every 3 minutes, and do the work that needs no Unreal meanwhile.

## Run

Written as each part lands.
