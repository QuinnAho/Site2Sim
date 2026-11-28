---
updated: 2026-11-27
lane: 2b
branch: ground
worktree: .wt/2b
status: written 2026-11-27. waits for the unreal slot, after x10
---
# Lane 2b: the ground material on the real landscape

**The ask:** the ground material from the six picked surfaces, blended by mask, with depth from their height maps, and the rock layer tested on a real slope (D-031). The picks have the owner's yes and the lane has its go (D-033).

**What it is:** the second step of stage 2. The level's landscape stops showing flat debug colours and shows real surfaces, each inside the bounds its paint layer sets. The aerial image is never put on the ground (D-022).

## What exists

Checked on 2026-11-27 by reading files. Nothing new was run.

- **The level builds by one command** and reads back exactly ([[2a terrain level]]). The steps are one file each in `ue/Plugins/Site2SimBuild/Content/Python/site2sim_build/`, listed in order in `__init__.py:9`.
- **A material built by script works.** `step_preview_material.py:39-58` makes a landscape layer blend node with one flat colour per layer, compiles it and sets it on the landscape. That proves the layer blend node, its layer array, the compile call and the landscape's material property in 5.9.
- **The build file** lists seven paint layers in order, each with a name, an image and a colour (`sites/hocking_hills/unreal/build.json`, schema 0.3.0). It names no surface.
- **The six picks** ([[x2c megascans ground surfaces]]), installed under `ue/Content/Fab/Megascans/Surfaces/`, ignored by git. Each folder ends in the scan's own id:

| Paint layer | Pick | Scan | Folder |
|---|---|---|---|
| `forest_floor` | Fallen Oak Leaves | 4 m | `forest_floor_a_ulzoadon` |
| `grass` | Uncut Grass | 1 m | `grass_b_oilpq0` |
| `bare_soil` | Soil Mud | 2 m | `bare_soil_c_sgekddoa` |
| `gravel` | Gravel Floor | 2 m | `gravel_b_tkbhfjyaw` |
| `asphalt` | Fine Asphalt | 2 m | `asphalt_b_tkjlddjcw` |
| `water_bed` | Soil Mud | 2 m | `water_bed_b_peDhI20` |

- **Rock has no pick.** Four candidates are installed (`rock_a_xfipfgn`, `rock_b_wgoradh`, `rock_c_se1mdg0a`, `rock_d_umelfhllw`). On a flat plane none read as a rock face.
- **Each installed surface holds three textures at 2K:** base colour (`_B`), normal (`_N`) and a packed one (`_ORM`), with one material instance. **No separate height texture is on disk.** They are the middle of four sizes that Fab offers per listing (raw, high, mid, low). Whether the middle size carries a height map, in a spare channel or not at all, is not known. It is this lane's first question.
- **Read and never run** ([[Landscape Material Grass and Water]]): the layer blend node has a height blend type with a height input per layer. Samplers set to shared wrap do not count against the limit of 16. A Nanite landscape with displacement is a material feature plus a landscape switch. Every Python name there is a guess from its C++ name.
- **Frames:** `s2sue.py frames` takes fixed poses from `tools/site2sim-ue/poses/hocking_hills.json` (gorge, lake, car parks, whole site, start view). The package's `unreal/checkpoints.json` holds a point at each paint layer's middle.
- **The light is poor for judging a surface.** The level has a sun and a sky light and no atmosphere, so shadows are black and sunlit ground washes out ([[2a terrain level]]).

## How depth can be done

Three routes, cheapest first. The lane builds the first as the default and tries the third behind a switch.

| Route | What it gives | Cost | Here |
|---|---|---|---|
| A. Blend by height map | Where two layers meet, the higher parts of one show through the other: gravel sits in the low spots of soil. No depth inside one layer. The usual way to blend landscape layers | one more texture read per layer | the default |
| B. Parallax in the shader | The look of depth up close, by stepping a ray through the height map | costly per pixel, and known to break at edges and on slopes | only if C fails |
| C. Displaced geometry on a Nanite landscape | Real relief of a few centimetres, with real silhouettes and shadows. Epic's current route | a Nanite build of the landscape, and video memory on an 8 GB card | behind a switch, off by default |

The rule from D-031 holds for C: the measured surface and the collision do not move. Displacement is centred on zero and limited to the scan's own relief, and the read-back check has to pass with the switch on.

## Steps

1. **Find the height maps.** Read the channels of one installed surface's textures and the parameters of its material instance. If the middle size has no height map, install the next size up for one pick, look again, and record its size on disk. Then bring all six picks to the smallest size that has a height map. Stop if the six would take more than 3 GB.
2. **The package names the surfaces.** A table in the pipeline's tuning data gives each paint layer its surface: the scan id, the title, the listing link, the scan size in metres, the license and the date. `process` writes a `surface` block per paint layer into `build.json` (schema 0.4.0, an optional field), and the manifest records source, date and license for each. A layer with no surface says so. A package check holds the table to the layers, with one fault that it catches.
3. **The build step.** `step_ground_material.py`: one file, after the terrain step. It reads only `build.json`. For each layer it finds the installed surface by its scan id and fails with the listing's link when it is not installed. It builds one landscape material:
   - every surface tiles at its real scan size, in metres, from world position. No stretch to fit.
   - base colour, normal, roughness and ambient occlusion per layer, blended by the paint weights with height blending (route A).
   - shared wrap samplers, with the sampler count read back and under 16.
   - a layer with no surface keeps its flat colour.
   - the preview material step stays, and is no longer in the default order.
4. **Light to judge by.** A sky atmosphere, a sky light that captures it, and a fixed exposure, in the sun step's tuning. Time box 20 minutes. The sun from a real date stays its own experiment.
5. **Rock on a real slope.** The rock layer projects along world axes, so a steep wall does not stretch. Frame the four installed candidates on the gorge wall from one pose, and name the best. If none reads as the site's sandstone, search the free catalog for up to 4 more sandstone cliff surfaces and frame those too (at most 150 MB).
6. **Depth as geometry, behind a switch.** Route C, off by default: the landscape as Nanite with displacement from the same height maps. Frames from the same close poses with it off and on. Time box 40 minutes. If it will not build or the card runs out of memory, drop it and say what the engine said.
7. **Checks.**
   - `s2sue check` passes with the same numbers as before: heights and weights do not move.
   - a new check line: the material compiled with no error, it is the landscape's material, every layer with a surface has its textures, and the sampler count.
   - one true PASS and one true FAIL for the new check (a scan id that is not installed must fail the build with its link).
   - the gate: `python tools/gate.py`.
8. **Frames for the owner,** at 1280 x 720, each pose once with the preview colours and once with the ground material:
   - the five poses that exist.
   - one new pose per paint layer at eye height, 1.7 m above that layer's middle checkpoint, looking along the ground.
   - one pose where grass meets asphalt at the car parks, for the blend.
   - the gorge wall pose, for rock.
9. **Measured and reported:** seconds for the build, the material's compile time and instruction and sampler counts as far as the engine reports them, the level's size on disk, and video memory as far as the engine reports it.

## Decided by

The frames, by the owner, and the numbers.

- The read-back check passes unchanged, with the displacement switch off and on.
- Each of the six layers shows its picked surface at its real size inside its mask, by the frames.
- A rock pick, or a plain "none of these", from frames on the real gorge wall.
- Depth: frames from the same close poses, route A against route C.

## Not in this lane

Scatter, grass meshes, trees, water. The georeference and the level's other checks. Hiding the repeat of a tiled surface seen from far away: the frames will show it, and the fix is a later step. Installing surfaces from inside the build: a missing surface fails the build with its link. Nanite as the default.

## Reuse check

The Megascans material that ships with the surfaces (`ue/Content/Fab/Materials/Standard`) and the engine's own landscape sample material `PCG_LandscapeLarge` in the PCG biome sample plugin. Read how each wires height blending and displacement before building, and copy the wiring, not the asset.

## What it changes in the owner's project

One new step file in the build plugin. Perhaps larger copies of the six surfaces under `ue/Content/Fab`, ignored by git. The generated level changes only when it is rebuilt after the merge.

## Eyes before merge

A material is something seen. The lane stays on its branch until the owner has looked at the frames. The builder works in its worktree, on a copy of the installed surfaces and a scratch copy of the package.

## Stop clause

Stop and report after 180 minutes, or if the material does not compile after 30 minutes of trying, if the read-back check fails and the reason is not found in 20 minutes, if a write to the data drive fails, if the surfaces would take more than 3 GB, or if an Unreal process appears that the builder did not start.

## Result

Not run yet.
