---
updated: 2026-11-27
status: for the owner's pick. nothing here is built
---
# Closer layer: approaches

The owner's direction (D-022): a recreation from a height map alone may not be good enough, and imagery from closer to the ground, from low drone flights and from cars, should make better recreations. This note lays out what that can mean, the options, and a recommendation. The research behind it is [[Closer Layer from Drone and Car Imagery]], read and not run.

## Why the height map runs out

The base world is one height per square metre, seen from above. That is good for the shape of the land and wrong for anything that folds over itself. The first site shows it: its gorge walls and rock shelters are overhangs, and a height map turns them into steep slopes. From 2 to 20 m above the ground, that is what the eye lands on.

## Three things "closer" can mean

They are different products, and they can be built in turn.

| | What it gives | What it costs | Fits the rule "maps set bounds" |
|---|---|---|---|
| 1. Scanned patches | Real geometry of chosen spots: a rock shelter, the slot of the gorge, a trailhead. A mesh made from photographs, placed at its true position and size | A flight per patch, a capture tool, a registration step, a seam with the landscape | The geometry does. Its texture comes from the photographs, see the question below |
| 2. Closer classes | Finer answers to "what is here": bare rock against leaf litter at 5 cm, trunks under the canopy, how dense the understory is. The world is then dressed with library assets as now | Imagery of the whole area, not just spots, and a way to label it | Fully |
| 3. Splats | A photoreal view of a spot for a camera to look at | No collision, no lighting that matches the level, its own renderer | It is imagery shown as imagery |

The recommendation is to start with 1, on one small patch, because it attacks the limit the height map cannot fix. 2 is the natural second step and honours the rule fully. 3 is a visual extra for later.

## Where the imagery comes from

- **The owner's own flights are the real source.** No open street-level imagery was found inside the first site's square. One open sequence sits just outside it, under a share-alike license, which keeps it out of a default package.
- **So the layer needs a place the owner can fly or drive.** Hocking Hills is the first site for the base world. It does not have to be the first site for a scan.
- **An open image set with ground truth can prove the method first,** before any flight: the tool runs unattended, the patch lands at the right place and size.

## Options for building a patch

| Option | Tool | Read |
|---|---|---|
| A. Epic's capture tool, driven from its command line | RealityScan | The recommendation. Free under a revenue line, runs headless on Windows, gives a metric textured mesh. It is an install with terms, so the owner decides. Its terms do not mention the command line |
| B. Open tools only | COLMAP for camera positions, and a meshing step written here | The fallback. Fully open (BSD). More work and a rougher mesh. The usual open meshers are AGPL and are left out |
| C. A newer reconstruction model | A feed-forward model with an Apache checkpoint | A fast preview and a starting guess for camera positions. No accuracy figure was found for any of them, and most of their weights are non-commercial |

## How a patch gets its place

Camera positions from the flight first, then a fit of the patch's open ground to the lidar terrain, then a check against points and one taped distance that the fit did not use. The transform and what is left over go in the manifest. A validation check for the layer follows the house rule: one true pass, and one true fail with the patch moved by a metre.

## How it joins the level

A Nanite mesh placed over a hole cut in the landscape, with its edge blended into the terrain over a few metres. This is the known route. Mesh Terrain and splats stay experiments.

## What needs the owner's pick

| # | Question | Options, recommended first |
|---|---|---|
| 1 | What "closer" should give first | scanned patches, or closer classes, or splats |
| 2 | A scan's own texture inside a scanned patch | keep it there, marked in the manifest as photographic, or geometry only and library materials on top. The second honours the rule fully and needs a way to label each surface |
| 3 | The capture tool | RealityScan, which is an install with terms tied to revenue, or open tools only |
| 4 | Where to prove it first | an open image set with ground truth, then the owner's own flight, or wait for a flight |
| 5 | When | after the base world has its materials and trees, or as a side experiment now |
| 6 | Whether the owner can fly or drive a site, and which | the owner's to say |

## The smallest steps, once picked

1. The tool on an open drone set with ground truth, unattended, scored in centimetres. It needs the install and the graphics card, so it shares the card with Unreal.
2. One real flight over one rock shelter, with a few surveyed targets, fitted to the lidar terrain.
3. That mesh in the level over a landscape hole, with collision and lighting checked.

## Not verified

Everything here is read, not run. The accuracy figures for flights with RTK come from search snippets. Coverage on two of the street-level services could not be checked without a key. The capture tool's speed on this PC, and how a landscape hole behaves in 5.9, are unknown.
