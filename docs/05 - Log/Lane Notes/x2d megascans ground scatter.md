---
updated: 2026-11-27
lane: x2d
branch: none. it changes no tracked file
worktree: none. it ran in the owner's project
status: done on 2026-11-27. 21 scatter assets installed in seven groups, with keepers named. the forest floor patch reads well, the grass patch does not yet
---
# Experiment x2d: ground scatter assets from Megascans

**The ask:** the owner said grass, rubble and the like will be extremely important, and that Megascans should have a lot of them (D-031).

**The question:** which Megascans 3D assets can dress each paint layer of the first site?

## What was done

Run on 2026-11-27 in the owner's project, through the kit's `editor` and `mcp` verbs, in about 18 minutes. The builder's own result, every raw reply and 15 frames are in `.runs/x2d/` on the dev PC. No tracked file changed, and no Unreal process was left.

1. **Searched** the owner's library by title and the whole marketplace for free Megascans 3D listings, per group. The catalog returned 180 to 360 per group. Most plants exist only in the catalog, not in the library.
2. **Read the details** of 49. All free under both license tiers, none a limited-time offer, none forbidding AI training by the tool's reply.
3. **Installed 21,** three per group, 19 straight from search results and 2 from the library. Saved twice, nothing left unsaved. 448 MB.
4. **Framed** each group on that layer's picked surface, with a 1 m cube for scale, and two dressed patches of 80 copies over a 10 m square.

## What to keep, by group

The builder's picks from its frames. Each asset's link, size and triangle state are in `.runs/x2d/result.md`.

| Group | On layer | Keep | Drop or fix |
|---|---|---|---|
| forest debris | forest floor | an oak branch of 2.6 m, a flat pile of dead leaves | the stump is small and pointed, like a swamp stump |
| forest plants | forest floor | lady fern, bracken fern | the mushrooms are 3 cm and vanish past 3 m: an accent only |
| grass | grass | grass clumps of 60 cm, tall grass of 90 cm | the clover's leaves render black: not explained |
| small rocks | bare soil, rock | mossy stones, pebbles, one pale sandstone lump | |
| large rocks | rock | a sandstone boulder of 2.8 m, a layered sandstone slab of 9 m | the mossy boulder reads as granite. The slab needs placing by hand |
| rubble | gravel, asphalt | concrete chips, an asphalt chunk | the "rubble pack" is mostly sticks |
| water edge | water bed | reed grass of 80 cm | the giant reed is too big, and the stone is one pebble |

## Seen by the orchestrator

Two of the patch frames.

- **The forest floor patch reads as a woodland floor:** ferns and branches on dark leaf litter, at 80 copies in 10 m. The pointed stumps look out of place. The ground under them is flat.
- **The grass patch does not convince yet.** 80 tufts over 100 square metres is far too few for grass, the clover shows as black patches, the seed heads of the tall grass float as specks at a distance, and the 1 m ground surface under it repeats visibly.

## What it means

- Megascans has the scatter the site needs, free. No group came back empty.
- Plants land as several mesh variants with foliage types, in their own folder. Rocks and debris land as single Nanite meshes.
- Grass is a matter of count, not of assets: it needs a grass system or PCG at thousands per patch, not hand-placed actors.
- Still missing: woodland ground plants beyond ferns, wildflowers and weeds, broken slabs for car parks, cattails. The catalog has titles for each. They were shortlisted and not installed.
- Fab answered "too many requests" once after about 20 installs in a row. A 30 s wait fixed it.

## Not verified

- Any asset with the engine's foliage or grass systems, with wind, or under real lighting.
- An editor restart after the save.
- Triangle counts of the Nanite meshes.
- Why the clover renders black.
- One line of the builder's result disagrees with x2c: it saw the picked bare soil surface as orange-brown under the rocks, where x2c called it dark brown. Neither was checked by the orchestrator.
