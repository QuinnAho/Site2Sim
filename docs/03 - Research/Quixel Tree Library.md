---
updated: 2026-11-29
type: reference
source: run by the orchestrator on 2026-11-29 in the owner's project. Installed through the editor's Fab tool, counted from the asset registry and the skeleton dumps. Nothing was saved by a script except what each Fab install saved
---
# The Quixel tree library in the owner's project

Every free Quixel tree, shrub and plant, installed for D-045. 48 listings: 44 Megaplants (PVE assets, skeletal trees with wind) and 4 older Megascans packs built for 5.6 (static meshes). All of it sits in ignored folders of `ue/Content/` and never goes in git. A project with a Fab sign-in installs the same set with `.runs/fab-trees/install_all.py` (not in git either, since it names listing ids only for this run).

## What is there

216 skeletal trees in 39 Megaplants folders, and 162 static meshes in the 4 older packs. "Bone top" is the highest bone above the base, a little under the tree's real height since foliage sits above it. Every skeletal tree's bones are dumped in `.runs/fab-trees/skeletons/` (`s2s-tree-skeleton/1`), the source of lane tf's bands ([[tf tree form]]).

| Pack | Source | Skeletal trees | Static meshes | Bones | Bone top m | PVE graphs | Presets | Growth data |
|---|---|---|---|---|---|---|---|---|
| Plant Bilberry | Megaplants | 4 | 0 | 32 to 121 | 0.3 to 0.4 | 1 | 1 | 0 |
| Plant Bracken Fern | Megaplants | 4 | 0 | 12 to 15 | 0.4 to 1.0 | 1 | 0 | 0 |
| Plant Bulrush | Megaplants | 6 | 0 | 5 to 21 | 0.5 to 1.2 | 1 | 0 | 0 |
| Plant Dandelion | Megaplants | 18 | 0 | 23 to 262 | 0.0 to 0.2 | 1 | 0 | 1 |
| Plant Dry Common Reeds | Megaplants | 4 | 0 | 20 to 161 | 1.9 to 2.1 | 1 | 0 | 0 |
| Plant Lingonberry | Megaplants | 7 | 0 | 5 to 100 | 0.1 to 0.2 | 1 | 0 | 0 |
| Plant Sand Verbena | Megaplants | 6 | 0 | 16 to 242 | 0.5 to 0.7 | 1 | 0 | 0 |
| Plant Small Balsam | Megaplants | 5 | 0 | 9 to 130 | 0.3 to 0.7 | 1 | 0 | 0 |
| Plant Stinging Nettle | Megaplants | 6 | 0 | 6 to 44 | 0.2 to 0.9 | 1 | 0 | 0 |
| Plant Wood Anemone | Megaplants | 4 | 0 | 13 to 120 | 0.1 to 0.2 | 1 | 0 | 0 |
| Shrub Beach Rose | Megaplants | 4 | 0 | 257 to 551 | 0.6 to 1.0 | 1 | 1 | 1 |
| Shrub European Spindle | Megaplants | 4 | 0 | 611 to 3841 | 1.1 to 4.8 | 1 | 1 | 1 |
| Shrub Greasewood | Megaplants | 4 | 0 | 107 to 1644 | 0.5 to 1.5 | 1 | 1 | 1 |
| Shrub Heather | Megaplants | 6 | 0 | 38 to 250 | 0.1 to 0.3 | 1 | 1 | 0 |
| Shrub Huckleberry Oak | Megaplants | 4 | 0 | 68 to 219 | 0.4 to 0.9 | 2 | 2 | 0 |
| Shrub Japanese Knotweed | Megaplants | 7 | 0 | 61 to 2137 | 1.0 to 2.2 | 1 | 1 | 0 |
| Tree Aleppo Pine | Megaplants | 4 | 0 | 490 to 2688 | 7.0 to 12.9 | 1 | 1 | 1 |
| Tree Baltic Pine (with saplings) | Megaplants | 8 | 0 | 88 to 2035 | 0.9 to 28.7 | 2 | 2 | 2 |
| Tree Black Alder | Megaplants | 4 | 0 | 720 to 3726 | 10.8 to 16.7 | 1 | 1 | 1 |
| Tree Black Poplar | Megaplants | 4 | 0 | 1338 to 2324 | 17.6 to 31.8 | 1 | 3 | 0 |
| Tree Common Hazel | Megaplants | 4 | 0 | 83 to 1855 | 0.9 to 4.8 | 1 | 1 | 1 |
| Tree Dead Pine | Megaplants | 5 | 0 | 28 to 588 | 7.8 to 22.7 | 1 | 0 | 0 |
| Tree Elder | Megaplants | 4 | 0 | 615 to 7684 | 2.0 to 2.8 | 1 | 0 | 0 |
| Tree English Oak | Megaplants | 4 | 0 | 555 to 3948 | 8.1 to 17.1 | 1 | 1 | 1 |
| Tree European Aspen (with saplings) | Megaplants | 8 | 0 | 17 to 967 | 1.0 to 14.1 | 2 | 2 | 2 |
| Tree European Beech (with saplings) | Megaplants | 8 | 0 | 73 to 1321 | 0.9 to 23.8 | 2 | 2 | 2 |
| Tree Giant Bamboo | Megaplants | 4 | 0 | 343 to 543 | 13.6 to 18.8 | 1 | 1 | 1 |
| Tree Ginkgo | Megaplants | 4 | 0 | 299 to 792 | 5.6 to 12.9 | 1 | 1 | 0 |
| Tree Goat Willow | Megaplants | 4 | 0 | 1752 to 3846 | 2.0 to 8.5 | 1 | 1 | 1 |
| Tree Himalayan Cedar | Megaplants | 8 | 0 | 289 to 5635 | 0.9 to 17.9 | 1 | 1 | 0 |
| Tree Hornbeam | Megaplants | 4 | 0 | 2957 to 6242 | 10.5 to 15.4 | 1 | 1 | 1 |
| Tree Japanese Cypress | Megaplants | 7 | 0 | 44 to 959 | 3.1 to 28.1 | 1 | 2 | 0 |
| Tree Japanese Medlar | Megaplants | 4 | 0 | 274 to 1352 | 1.1 to 3.2 | 1 | 1 | 1 |
| Tree Norway Maple (with saplings) | Megaplants | 8 | 0 | 40 to 564 | 2.2 to 13.8 | 2 | 2 | 2 |
| Tree Norway Spruce | Megaplants | 4 | 0 | 509 to 1171 | 6.5 to 26.8 | 1 | 0 | 0 |
| Tree Rowan (with saplings) | Megaplants | 11 | 0 | 48 to 1440 | 1.4 to 9.9 | 2 | 2 | 1 |
| Tree Silver Birch | Megaplants | 4 | 0 | 1762 to 8678 | 7.2 to 14.9 | 1 | 1 | 1 |
| Tree Utah Juniper | Megaplants | 4 | 0 | 162 to 2009 | 2.1 to 4.6 | 1 | 0 | 0 |
| Tree Yoshino Cherry | Megaplants | 4 | 0 | 147 to 1731 | 2.1 to 6.9 | 1 | 1 | 1 |
| BlackAlder | Megascans 5.6 | 0 | 44 | | | 0 | 0 | 0 |
| CommonHazel | Megascans 5.6 | 0 | 30 | | | 0 | 0 | 0 |
| EuropeanBeech | Megascans 5.6 | 0 | 34 | | | 0 | 0 | 0 |
| EuropeanHornbeam | Megascans 5.6 | 0 | 54 | | | 0 | 0 | 0 |

- **Presets and growth data:** of the 39 Megaplants folders, 26 ship a grower preset and 19 ship growth data. 12 ship neither: the Norway spruce, the dead pine, the Utah juniper, the elder and eight small plants. Those can be re-exported but not regrown from their own settings.
- **The older Megascans packs** have no skeleton and no PVE graph. They are static meshes with foliage types, so no wind from Dynamic Wind and no tree form judge ([[PVE and Wind]], section 4).
- **Install times:** Megaplants listings took 3 to 72 s each. The older packs took 8 to 23 minutes each, and a 15 minute wait timed out on two that then finished.

## For the first site

The stand-in fits per Ohio species are in [[Species by Landform]], section 5, judged by form, not by opening the assets. Two corrections from the real list: there is no black locust pack among the 44 listings, so locust and the hickories have no stand-in. Silver birch, rowan, Yoshino cherry, Japanese medlar, hornbeam, goat willow, black poplar and Utah juniper are all installed, so every "fair" or "good" stand-in in that table now exists in the project.

## How the dumps were made (run)

- Loading a Megaplants tree's mesh the first time builds its Nanite data, 60 s to 12 minutes per tree. 145 trees were dumped that way, in one editor call that ran about 5 hours and grew the editor to 61 GB private memory, which a garbage collect did not free ([[Known]]).
- The other 71 came from the `_Skeleton` asset alone, which loads no mesh: 71 trees in about 5 minutes. A bone's parent is recovered from the reference pose, since no script call returns it. Against the mesh route on four trees, two match exactly and two differ only where two branches leave one point, with the largest measure change 0.04 degrees ([[tf tree form]]). The scripts are `.runs/fab-trees/inv_skel.py` and `eng.py`, not in git.

## Not verified

- Tree heights with foliage (the bone top is a lower bound), vertex counts and Nanite settings: reading them loads the mesh.
- The presets' values. The older packs' licence wording against the Megaplants' (both free on Fab, D-040).
