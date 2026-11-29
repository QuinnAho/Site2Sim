---
updated: 2026-11-29
type: research
source: two research agents on 2026-11-29, one on published sources (Epic's docs, forum threads, a paper), one on the 5.9.0 source and the engine's sample growth files. The only thing run was a read-only Python script over the sample files' settings. No Unreal process was started
---
# PVE craft: how to get natural trees out of the Grower

> [!note] Orchestrator review, 2026-11-29
> - Asked for by the owner: how to use PVE for truly great results, and what to take from it. Builds on [[PVE Growth Data]], [[PVE Tree Variety]] and [[PVE and Wind]], and does not repeat them.
> - Checked in the source by the orchestrator: the gravity override on authored points (`PVGrower.cpp:2206-2231`), the load being cubed (`:2359-2367`), the three settings arrays the Grower writes under Quixel's names (`:244-279`), and Rotate Branches turning about the parent's axis (`PVRotateBranches.cpp:103-106`).
> - Corrected: the source pass said the leaf light cache is built only on a property change. It is also built on load (`PVGrowerSettings.cpp:50-66`) and for a new node (`:44`). A graph opened in the editor has its cache. Only a script that swaps the foliage mesh without the edit event keeps the old one.
> - The biggest finding: sag goes with gravity cubed. The Grower's default 9.8 against Quixel's 3.6 is about 20 times the bend per segment, not 2.7. That made gravity the first suspect for the drooping oaks of D-044. **Run in lane v1 part 2, 2026-11-29: it does not hold for the oak.** The English Oak graph's Grower already runs at 1.0, and all its fields equal the pack's preset ([[v1 pve variety]], part 2 result). 9.8 is only the engine default.

Paths: `P` = `Engine/Plugins/Experimental/ProceduralVegetationEditor/Source/ProceduralVegetation/Private`.

## Recipe for natural trees

Each line is something a script can do. Readings unless marked run.

1. **Gravity low, and in small steps.** Epic's own page says the Grower's gravity "makes results change drastically" ([Epic, PVE](https://dev.epicgames.com/documentation/unreal-engine/procedural-vegetation-editor-in-unreal-engine)). The load is cubed (`P/Implementations/PVGrower.cpp:2364`), so 9.8 sags about 20 times more than 3.6. Quixel's files run 1.3 to 5.35. Start at 3 to 4.
2. **Bend with the Gravity node, not the Grower.** Epic calls the node "lower quality" but "more predictable". Keep the Grower's gravity low and do the final bend in a node that runs once.
3. **Copy a whole Quixel row, never mixed ends of ranges.** The settings move together per variant file. The table below is the row a script copies onto a Grower.
4. **Grow on from an authored skeleton for a natural base.** Wire the Growth Data Loader into the Grower's `In` pin and grow 3 to 8 cycles. Set `GravityParams.InputReinforcement` 1 and `TrunkReinforcement` 1, so authored points take no gravity, and `AgeSenescence.bResetOnResumeGrowth` false, so authored wood keeps its stiffness. Set `PlantTargetLength` to about 1.1 times the authored height and `IncrementalRadius` to 0.001 to 0.003.
5. **For variety without regrowing, use Rotate Branches.** It turns each branch about its parent's axis and keeps its rise, so form stays natural and the silhouette changes. `Randomness` 0.3 to 0.6, `StartGeneration` 2, a seed per tree. Then Remove Branches by length at 0.1 to 0.2, then Scale 0.85 to 1.15.
6. **Apical dominance picks the habit.** Auxin decides a single leader (conifers) against a spreading crown (oaks, maples). That is Epic's description and the paper's: Palubicki et al. 2009 make wide, drooping, gnarled forms from strong downward tropism with light seeking, which is what our grown oaks show.
7. **Keep `IncrementalRadius` near the preset's.** It is one setting for all wood (`PVGrowerParams.h:319`), and thicker wood resists gravity. Run in lane v1 part 2: the English Oak's 0.0033 grows a natural tree, under 0.002 the limbs sag, and 0.0045 and up gives short limbs ([[v1 pve variety]]). A thicker trunk comes from more cycles, which is age, not from a bigger radius.
8. **Cycles are not years.** Epic says the sim emulates the result "rather than running 200+ cycles". Tune cycles with the seed fixed, then vary the seed.
9. **Fill the crown with the Foliage Distributor in its botanical mode**, which reads the growth data. Leave empty palette slots for bare patches.
10. **Cut cost before export:** Simplify the skeleton, Bone Reduction, and a shared trunk texture sheet. Epic says keeping Simplify low is generally better.
10. **Measure, never eyeball.** Judge every grown tree with lane tf's judge against the bands from Quixel's own trees ([[tf tree form]]). Main limbs rise 30 to 50 degrees and under a fifth of segments point down ([[PVE Growth Data]], Q1).

## Quixel's settings per species

Read from the `globalAttributes` of the 17 sample files (run, read only). No engine code applies these names: they are metadata. Grade A: the Grower writes the same array, in the same order, under the same name (`PVGrower.cpp:244-279`, checked). Grade B: matched by name, count or value. Grade C: weak. "T" is the trunk's field, "B" the branch field (needs `bBranch...SameAsTrunk` false, `PVGrowerParams.h:594,612`). Ranges are over the 4 or 5 files of each species.

| Grower field | Default | Hazel | Beech | Aspen | Maple | Grade |
|---|---|---|---|---|---|---|
| `GrowthCycles` | 1 | 8 to 30 | 28 to 40 | 15 to 40 | 25 to 45 | B |
| `GravityParams.GravitationalForce` | 9.8 | 1.30 to 2.48 | 4.29 to 4.52 | 2.60 to 3.61 | 2.04 to 5.35 | B |
| `TrunkGrowth.MaxGeneration` | 25 | none | 4 to 6 | 3 to 4 | 3 to 4 | B |
| `TrunkGrowth.PlantTargetLength` m | 5 | 1.74 to 6 | 15 to 30 | 15 | 15 | B |
| `TrunkGrowth.IncrementalRadius` m | 0.0033 | 0.0005 to 0.0018 | 0.0033 to 0.0045 | 0.0010 to 0.0024 | 0.0017 to 0.0035 | A |
| `GravityParams.TrunkReinforcement` | 0.5 | 0.5 | 0.5 to 0.74 | 0.5 to 1.1, clamp to 1 | 0.5 | A |
| `GravityParams.InputReinforcement` | 0.5 | 0 | 0 | 0 to 0.22 | 0 | A |
| `GravityParams.CellDevelopmentTime` | 5 | 5 | 5 to 17 | 5 | 5 | A |
| `GravityParams.BranchWeightBreakThreshold` | 0.33 | 0.07 to 0.67 | 0.45 to 0.67 | 0.39 to 0.67 | 0.67 | A |
| `AgeSenescence.SenescenceAge` | 20 | 36 to 50 | 11 to 20 | 14 to 34 | 19 to 37 | A |
| `LightSenescence.SenescenceThreshold` | 0.33 | 0.017 to 0.45 | 0.04 to 0.46 | 0.07 to 0.35 | 0.09 to 0.38 | A |
| T `Phototropism.Apical` | 0.25 | 0 to 0.56 | 0.15 to 0.25 | 0.21 to 0.35 | 0.25 | B |
| T `Phototropism.Axillary` | 0.1 | 0 to 0.62 | 0.21 to 0.43 | 0.10 to 0.62 | 0.215 | B |
| T `Phyllotaxy.Type` | Spiral | Alternate | Spiral | Spiral | Spiral | B |
| T `Phyllotaxy.AxilAngle` deg | 35 | 28.6 to 66 | 7.9 to 54 | 2.9 to 36.5 | 26 to 62.5 | B |
| T `Directional.AxillaryRandomAngle` deg | 0 | 0 to 12.8 | 0 to 4.9 | 0 to 8.3 | 5.13 | B |

- **Two traps in copying.** Quixel's `FoliageWeight` is 0.3 to 0.95 against a default of 0.05, and the engine multiplies it by 0.1 before use (`PVGrower.cpp:2249`). Whether Quixel's figure is already scaled is unknown, so copying it raw could load the limbs ten times more: keep 0.05 until a run says otherwise. Aspen's `TrunkReinforcement` of 1.1 would turn gravity negative (`1 - reinforcement`), so clamp it to 1.
- **Size and spacing.** `PlantTargetLength` runs 1.05 to 1.3 times the final height. `SegmentLength` does not match the files' point spacing (5 to 20 times larger), because the files were resampled after growth: use it as a ratio between species only.
- **The oak row is the pack's preset.** The engine ships rows for hazel, beech, aspen and maple only. The English Oak preset `PVE_Preset_English_Oak_Forest_01` holds the oak's: gravity 1.0, 50 cycles, cell development time 43, apical phototropism 0.45. Read in v1 part 2, 2026-11-29, table in [[v1 pve variety]].

## Nodes that change an authored tree without regrowing it

From the 26 node settings files (read). All take growth data in and give growth data out.

| Node | What it changes | Key settings (default) |
|---|---|---|
| Rotate Branches | Each branch's compass bearing about its parent, keeping its rise | `Rotation` 0, `Randomness` 0 to 1 (0), `StartGeneration` 1, `RandomSeed` 0 (`PVRotateBranches.h:25-53`) |
| Gravity | Bends branches. Thick wood and vertical segments barely move, twigs and level limbs most. Phototropic mode bends toward the stored light direction, not down | `Mode`, `Gravity` 0 to 10 (0), `AngleCorrection` 0 to 1 (`PVGravity.h:26-44`) |
| Remove Branches | Prunes by length, radius, light, age or generation | `Threshold` 0 to 1 (`PVRemoveBranches.h:11-17`) |
| Carve | Trims by height, length from the root or radius, and shortens limb tips | `Carve` 0 to 1 (`PVCarve.h:14-31`) |
| Slope | Leans the plant for a ground slope, the crown bending back toward vertical | `SlopeAngle`, `BendStrength` 2 (`PVSlope.h:23-37`) |
| Recompute Point Scale | Rewrites radii, for thicker or thinner limbs without moving them | `Mode`, `TrunkRadius`, `TaperProfile` |
| Graft Distributor | Sprouts smaller grown skeletons onto a host's attach points | `Mode`, `RandomSeed`, `bRecomputeLight` |
| Scale | Uniform size, geometry and skeleton | `Scale` 1 |

- The Growth Data Loader does not choose among variations: it has one output pin per variation and emits all of them. A different variation is a different pin.
- Slope fits n1's cliff trees: a lean set by the measured ground, with the crown turning back up, is what N1 asks for ([[n1 nature cliffs]]). A reading, not tried.
- There is no other bend, prune or trim node.

## Growing on from an authored skeleton (read)

- Input points are marked as input and ignore gravity breaks (`PVGrower.cpp:408-412`). Their buds, hormones, light and radius come from the data.
- Gravity reaches an authored point only when it lies on the path from a new shoot down to the root that cycle (`:2228-2231`, path at `:2036-2052`). On that path the force is scaled by `1 - InputReinforcement` (`:2206-2225`). So `InputReinforcement` 1 keeps every authored point still. The default 0.5 halves the force, and Quixel's files use 0.
- With `bResetOnResumeGrowth` true (the default) authored wood starts young again, and young wood is soft (`:2356-2358`). False keeps it stiff.
- Every point on a growing path thickens by `IncrementalRadius` per cycle (`:2069-2076`): 5 cycles at the default add 1.6 cm to every limb, against twigs of 0.5 to 2 cm. Use a smaller value.
- A tree already taller than `PlantTargetLength` sits at the end of its growth ramps (`:1140-1170`).
- Branch apical bias always reads the trunk's value on this path (`:~1502`), so a branch-only bias does nothing.

## What Epic and the forums add (read)

- **Workflow:** Grower, Mesh Builder, Foliage Distributor, Export. The Grower takes a seed, another Grower's output or any skeleton. The Growth Data Loader is "legacy" and meant for Megaplants data, so Epic expects new trees to start at the Grower. The Preset Loader was removed in 5.8.
- **Known faults:** packaged builds on 5.8.0 and 5.8.1 crashed loading PVE Nanite foliage (UE-386321, fixed for 5.8.2, [thread](https://forums.unrealengine.com/t/procedural-vegetation-nanite-foliage-meshes-crash-packaged-project/2730886)), and the fix's comments are in 5.9's `PVGrowerSettings.cpp:59-61`. Light detection runs every cycle even with phototropism unplugged ([thread](https://forums.unrealengine.com/t/bug-ue-5-8-1-procedural-vegetation-grower-node-crashes-editor-assertion-failed-point-pvgrower-cpp-1004-light-detection-resolves-only-2-points/2745117)). One unconfirmed report says PVE bones do not point along the branch the way Dynamic Wind assumes ([thread](https://forums.unrealengine.com/t/procedural-vegetation-editor-generates-incorrect-bone-orientations-causing-broken-dynamic-wind-animation/2742382)). One user calls bushes "nearly impossible" with the current tools.
- **Foliage and cost** ([Epic, Nanite Foliage](https://dev.epicgames.com/documentation/unreal-engine/nanite-foliage)): no alpha masking, assemblies for repeated parts, voxels only for a distant silhouette, Nanite skinning over world position offset. 100,000 bones update in about 0.1 ms on the GPU. Skinning stops under a screen size of 0.1 (`r.Skinning.DefaultAnimationMinScreenSize`). One tree fell from 3.5 GB to about 29 MB with assemblies. No figures for an 8 GB card.
- **No official numbers.** Epic's docs give no recommended value for any Grower setting, and no showcase with its settings was found. The only numbers are Quixel's files, above.

## What to take for Site2Sim

1. **Lane v1 part 2 gets two cases from this note** (taken in loop, 2026-11-29): grow-on with the authored points held still (recipe line 4), and the authored oak varied by Rotate Branches, Remove Branches and Scale, with no regrowth (line 5). The second is the cheapest route to the variety D-029 asked for.
2. **A fit instead of a guess.** Stava et al. 2014 fit a tree model's settings to a target tree ([abstract](https://diglib.eg.org/items/4c6abd53-959e-4336-af65-3eb719b9c1c3)). With lane tf's judge as the score, a script could search Grower settings until a grown tree's measures sit inside a Quixel species band. One grow and export takes 30 to 105 s here ([[v1 pve variety]]), so 40 tries is about an hour. It is how the species with no Quixel stand-in (hemlock, hickory, tulip poplar, sycamore) could be grown. A new lane, so it waits for the owner's go.
3. **Slope for cliff trees**, in n1's Unreal half, once the diagnosis shows grown trees are natural.

## Not verified

- Nothing ran in Unreal. Mapping grades B and C are inferences from names, counts and values.
- Whether Quixel's `FoliageWeight` is pre-scaled. The `leafGrowth`, `trunkGrowth` (past index 0), `phyllotaxy` (past index 4) and `branchingCondition` slots.
- Whether grow-on keeps authored points exactly in place, and whether our grown trees carry the light directions the Gravity node's phototropic mode needs.
- The 10 shipped presets' values. The English Oak preset's were read in v1 part 2.
- Epic's Python API page on gravity (seen only in a search summary) and the bone axis report.
