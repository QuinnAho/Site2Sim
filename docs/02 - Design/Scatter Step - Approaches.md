---
updated: 2026-11-27
status: pick 1 is B (D-035). grass G1 and the eight parameters are taken as recommended, not confirmed. trees first (T1) is still open. nothing here is built
---
# Scatter step: approaches

Written from experiment x10 ([[Electric Dreams PCG Graphs]]), for the owner's pick on how to build the ground scatter (D-032). The ground it sits on is lane [[2b ground material]].

## What the read found

1. **One big graph per area,** about 400 nodes. Its knobs are plain variables on the actor that runs it, read by name. The graphs have no parameters of their own.
2. **Only trees, rocks and clearings are sampled on the landscape.** The forest floor is not. Small clusters of plants and dead leaves are copied onto every tree point, then thinned by noise and one knob, `ClutterDensity`. The densest plant comes from a hand-made assembly copied onto a share of the tree points.
3. **Where things may go comes from hand-drawn splines and hand-made assemblies.** That is the part a site package replaces.
4. **Made in the editor and stored.** No runtime generation. No collision on forest plants. A cull distance per class: dead leaves 64 to 128 m, ferns 100 to 200 m, saplings 150 to 300 m, boulders 200 to 400 m, trees never.
5. **Density:** the forest test level stores 572,150 instances on about 26 ha, about 2.2 per m2. The top single meshes sit at 0.16 to 0.33 per m2.

Not in the read: the values the live forest actor runs with, the cluster tables, and what is inside the assemblies.

## What the site asks for

- 407 ha. Forest floor is 87.8% of it (357 ha), grass 4.7% (19 ha), and the other five layers 1 to 2% each.
- 47,870 trees whose places are fixed by the tree table. They are not sampled.
- At the sample's 2.2 per m2 the forest floor alone would store 7.8 million instances. The sample's whole 4 km level stores 2.1 million, and Epic's stated minimum for it is an 8 GB card, the card here. So the scatter needs a budget.
- Grass needs tens of blades or clumps per m2: millions on 19 ha. That does not fit stored instances.

## Pick 1: the graph

| | Approach | My read |
|---|---|---|
| A | **Adapt the sample's forest graph.** Copy it into the project, swap its meshes and its inputs | The proven look. But its 412 nodes are built around hand-drawn splines, sampled trees and its own assemblies and tables, and the site has none of those. Epic's sample content cannot go in a public repo, so every build would need the 54 GB sample on the PC. Editing a graph that size by script is not proven |
| B | **Our own small graph in the sample's shape, built by script.** About 50 nodes, made by the build step the way the ground material is | Takes the pattern, not the asset. Text in git, so an agent can change it and a diff shows what changed. The cost: it starts plainer than the sample, and it is proven only as far as a 3 node graph built by script (x10's fixture) |
| C | **Assemblies first.** Dress small patches, turn each into an assembly, scatter the assemblies | The richest look up close, and how the sample does its rocks and banks. But each assembly is made by hand or by an agent placing meshes, and x10 found a script cannot read what is inside one, so it cannot be checked. Better as a later module for rock piles and logs |
| D | **No graph. The engine's grass system for everything small** | The fewest parts, and it scales. But no clusters around trees, no named parameters in one place, little control per item. Right for grass, weak for a forest floor |

**Recommendation: B.** It is the only one that builds from the repo alone and keeps the sample's ideas.

What B takes from the sample:
- **Clusters hung on trees.** A small cluster of ferns, seedlings and leaf piles is copied onto the tree points from the package's tree table, thinned by noise and a clutter knob, and dropped onto the ground. This is how the sample's floor gets dense without sampling 357 ha.
- **A sampler per layer for what does not follow trees:** rocks on rock and bare soil, rubble at the edges of gravel and asphalt, reeds at the water's edge. With the sample's slope filter and spacing rule.
- **Weights, scale ranges and a cull distance per class,** and no collision on anything under 1 m.
- **Built at build time and stored,** in partition cells.

What B changes:
- **Bounds come from the landscape's own paint layers,** read as weights on each point. No splines. The package's masks decide where, the graph decides how (D-022).
- **Parameters live on the graph, with names,** and their values come from the package.

## Pick 2: grass

| | Approach | My read |
|---|---|---|
| G1 | **Grass types from the ground material.** The material says where grass is, the engine places it near the camera as it moves | Old and stable, thousands per patch, no stored instances, a density setting per variety. No collision, and less control per blade. Lane 2b's material gets one more output |
| G2 | **PCG runtime grass,** Epic's own 5.9 recipe on the GPU | The newest way, with any rule we like. More parts, some marked experimental, and it still needs the material's grass outputs |
| G3 | **Both on one patch,** side by side | Already queued as an experiment: frames and frame time from the same poses |

**Recommendation: G1 now,** and G3 later if the grass does not convince. Grass is its own small step, apart from the graph.

## Pick 3: the named parameters

A first set of eight. Each is a number in the package's build file, with a default in tuning data. The build step sets them on the graph. In the editor they can be turned on the actor to try a value.

| Name | What it turns |
|---|---|
| `Seed` | every random choice |
| `ClutterDensity` | how many forest floor plants survive around each tree, 0 to 1, as in the sample |
| `DebrisDensity` | branches and leaf piles around trees |
| `RockDensity` | stones and boulders on rock and bare soil |
| `RubbleDensity` | chips and chunks at the edges of gravel and asphalt |
| `WaterEdgeDensity` | reeds along the water bed's edge |
| `GrassDensity` | grass per m2, if grass goes through the same place |
| `CullScale` | one factor on every cull distance: the knob for the 8 GB card |

**The pick:** this set, or names to add or drop.

## Pick 4: trees first, or not

The forest floor hangs on tree points and cannot be judged in a frame with no trees. Trees stand on a flat test level only (x4). They are not a build step on the real terrain yet.

| | Order | My read |
|---|---|---|
| T1 | **A tree build step first,** then the scatter | Two lanes, each judged on its own frames. The tree step is small: x4's script, moved into a build step, on real heights |
| T2 | **Scatter first,** with posts where the trees are | Faster to the first scatter frames, but they will not read as a forest |
| T3 | **Both in one lane** | One wait, a bigger lane, harder to tell what went wrong |

**Recommendation: T1.** It needs its own go, because x4's second pass (frame cost and wind) is still open.

## How the first cut is judged

- **A 256 m patch first,** around the gorge car parks, which holds forest floor, grass, asphalt, gravel and rock. Then the whole site.
- **Frames** from fixed poses at eye height and from above, before and after.
- **Numbers:** stored instances per layer, seconds to build, size on disk, and video memory as far as the engine reports it.
- **A starting budget:** 2 million stored instances for the whole site, about 0.5 per m2 on the forest floor. Measured first, then changed.
- **Heights and paint weights read back unchanged.**

## Not known yet

- Whether a script in 5.9 can read paint layer weights onto points. Read about, not run.
- Whether a script can build a graph of 50 nodes with copy and filter nodes. 3 nodes are proven.
- Stored instances against the 8 GB card on this site. The sample gives a count, not a memory figure.
- The sample's live values. One more read of the sample would give them, if the defaults matter.

## How to answer

A few words do it, for example: `1B, G1, params ok, T1`.
