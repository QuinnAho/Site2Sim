---
updated: 2026-12-05
type: approaches
source: four research notes of 2026-12-05, [[What Makes Ground Look Real]], [[Geometry Ground in UE 5.9]], [[Landscape Level Ground Cover (Engine)]] and [[Landscape Level Ground Cover (Practice)]]. Read, not run. Nothing was built or measured.
---
# Ground cover technique: approaches

The owner's steer (D-061 to D-064): the ground reads flat, no random spread, every region covered by a landscape-level technique, real ground is mostly geometry, somewhat physically based from the open data. The aerial image is a colour and contrast reference, never a texture.

## The short answer

1. Build the ground as geometry, not as a material.
2. Use the landscape's own grass system with Nanite patch meshes, one density map per region.
3. One patch is about 1 m across and holds many leaves or blades. That needs 1.5 to 3 instances per m2, not 20 to 60.
4. Lawn blades go the same way, as solid clump meshes.
5. Parallax is for the far field only. First step is one small fixture, a geometry check and a measured frame cost.

## What the first version got wrong

It led with parallax leaves. That is a flat material: no outline, no shadow.
The numbers now say:
- Today's ground (about 0.8 tufts per m2) is two to four orders under real. A closed oak-hickory floor has 100 to 250 readable leaves per m2. A lawn has 6,000 to 15,000 blades.
- Nobody draws every piece. Shipped floors are thin (Electric Dreams: 0.32 dead leaves per m2) and use patch meshes, where one instance carries 0.25 to 1 m2.
- Geometry shows only out to a point (2 pixels at 1080p, 90 degrees). A blade to 1.4 m, a twig to 2.4 m, a leaf to 48 m, a tuft to 96 m. Past that only mean colour shows.

## What the ground needs

Counts are mostly estimates (E) from the research.

| Region | Pieces per m2 | Relief | Shows out to | Open data that sets the amount |
|---|---|---|---|---|
| Mown lawn | 6,000 to 15,000 blades | 0.5 to 1 cm | blade 1.4 m, 5 cm edge 24 m | NDVI, land cover, OSM grass |
| Rough grass | 1,000 to 3,000 stems | 40 to 120 cm | tuft 96 m | land cover, NDVI, canopy height under 1.5 m |
| Forest floor, closed | 100 to 250 leaves (maple 200 to 500), 35 small, 4 medium, 0.7 large twigs | 2 cm median, 5 cm at 90th | leaf 48 m, twig 1 to 3 m | FIA depth and twigs by county, canopy cover and LAI, forest type |
| Forest floor, gap | 50 to 150 leaves plus low plants | 10 to 60 cm | 48 m | canopy gap mask, FIA understory cover |
| Trail | 0 to 30 leaves, roots, stones | 1 to 10 cm | stone 24 m | OSM path, lidar terrain |
| Cliff foot, stream bed | 100 to 400 stones or cobbles | 3 to 50 cm | 24 to 190 m | slope, stream lines |

## Option: the forest floor

| Route | Read |
|---|---|
| 1. Grass system, Nanite litter patch varieties (leaf scans, twigs, stones) | Full geometric cover now. Nanite varieties accepted. One density channel drives many varieties. No limit on varieties. Recommended |
| 2. PCG GPU spawner on the same density maps | Plugin is not experimental, but its culling cells are. Python reach not tried. Second to try |
| 3. Nanite assembly litter tile, placed by the grass system | Assemblies are experimental and off. A tile has to be baked. Third |
| Real displacement of the surface | See below. Fine relief, no pieces |
| Parallax | Far field only, with its mean colour set to the geometry's average. No outline, no shadow, and the shadow pass never sees it |

## Option: the lawn

| Route | Read |
|---|---|
| 1. Grass system, three solid blade clump varieties at 10 per m2 | Cap is 10 per m2 per variety. So one clump stands for hundreds of blades. Recommended |
| 2. PCG GPU spawner, near range | Same maps. Not tried |
| 3. Displacement on a uniform-scale landscape | Fine relief only. Needs the scale call below |

## Option: real displacement

- The fault: the landscape actor is scaled (100, 100, 25), so a local unit moves a point by the scale. Flat ground moves 25 and a wall 100. That is the measured 4x.
- Fix 1: scale (100, 100, 100). Exact. Cost: the height step goes from 0.195 cm to 0.78 cm and the height encoding changes.
- Fix 2: keep Z 25, scale the magnitude by 1/25, mask walls by slope. Flat is exact only.
- The landscape's scale is how real heights are stored. Changing it is a call for the owner.
- Read from the shader. Not run.

## Option: colour and contrast agreement

| Route | Read |
|---|---|
| Runtime virtual texture colour read at the blade pivot, blended to the ground at the root | The route Epic staff advise. Grass only reads it, so it works. Faults: stretching at the edge, banding, range limit. Not measured |
| Aerial image as the reference (D-064) | Measured, never put on the ground. Absolute level from published reflectance. The image gives ratios between surfaces and the lawn's own contrast. Shadow pixels masked out |

## Budget on the 8 GB card

- Headroom: 7,987 MiB stop, 6,338 MiB peak seen, so about 1,240 MiB after a 25 percent margin.
- 48 bytes per instance in GPU Scene. 6.3 M resident instances is about 290 MiB. Memory is not the limit.
- The three real limits: 65,536 instances per component, one component created per frame, and 4.19 M visible Nanite clusters. Shadow cost too. None measured.
- A 1 m patch needs 1.5 to 3 instances per m2. At 2 per m2 and 100 m reach: 208,658 resident, 9.6 MiB.
- Over: 100 m reach at 60 per m2.

## The check: is this ground geometry

- Capture the ground at 20 degrees pitch with the Nanite mask view. Green share of ground pixels is high for geometry, red for a flat material.
- Fit a plane to each 64 x 64 depth tile. Geometry is well above 0 cm RMS. A flat material, even with a normal map, is about 0.
- Each check needs one true pass and one true fail. None has run. Grass cannot be tagged for custom depth, so use the windowed editor.

## Recommendation (mine, to be challenged)

1. The grass system with Nanite patch meshes for both forest floor and lawn, driven by the per-region density maps.
2. Prove it first on a small fixture with the geometry check and a measured frame cost.
3. Colour agreement next.
4. A displacement test on a fixture with an even scale, to learn what it gives, before anyone touches the real landscape's scale.
5. Parallax only as the far-field material.

Where the notes push back:
- The lawn route in the engine research is clump varieties at the 10 per m2 cap, not patches. A patch lawn is my extension and untested.
- Patches may float or sink on a lower landscape LOD, and co-planar patches may z-fight. Fixes are guesses until tried.
- Displacement is the weakest part: two fixes, both with a cost.

## The order, if the owner agrees

1. Fixture: one 126 m landscape, one grass type, one Nanite leaf patch at density 200. Proof: the Nanite mask and depth-fit checks, one pass and one fail.
2. Half-zero density map. Proof: green share follows the map.
3. Frame cost at 30, 60 and 100 m reach. Proof: GPU Scene MiB, `stat nanite` and `stat gpu` against the 48 byte figure.
4. Lawn blade clumps, then colour from the virtual texture. Proof: frames where blade and ground colour match the aerial ratios.
5. Displacement on an even-scale fixture. Proof: wall depth against the height read-back.

## Picks for the owner

1. **Forest floor and lawn:** grass system with Nanite patches (recommended), or PCG GPU spawner first.
2. **Landscape scale for displacement:** test on a fixture first (recommended), change the real landscape, or drop displacement.
3. **Parallax:** far field only (recommended), or drop it.
4. **Colour:** virtual texture colour, tuned to the aerial image (recommended), or by eye.
5. **Ferns, branches, rocks:** come back later as accents (recommended), or stay parked.

## Not verified

- Nothing was run.
- Counts marked E: blades per tiller, leaves per m2, twig lengths, trail, cliff and stream counts.
- Scan triangle counts, build time per grass cell, Lumen cost per Nanite instance, shadow raster time, live shadow pool size.
- `OverrideMaterial` on a Nanite landscape, Nanite against landscape z-fight, Python reach of PCG and assembly classes.
- RVT pool size at 2 km, and the far-field colour hand-off. No perception study of geometry against texture was found.
