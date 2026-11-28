---
updated: 2026-11-27
lane: x2c
branch: none. it changes no tracked file
worktree: none. it ran in the owner's project
status: done on 2026-11-27. six of the seven paint layers have a surface that fits. rock has none yet
---
# Experiment x2c: ground surfaces from the whole Megascans catalog

**The ask:** the owner pushed back on the second asset pass, which had looked only in the owner's own library: Megascans on Fab has plenty of dirt and ground surfaces (D-030).

**The question:** which free Megascans tiling surfaces fit the seven paint layers of the first site?

## What was done

Run on 2026-11-27 in the owner's project, through the kit's `editor` and `mcp` verbs, in about 20 minutes. The builder's own result, every raw reply, 40 frames and 7 contact sheets are in `.runs/x2c/` on the dev PC. No tracked file changed, and no Unreal process was left.

1. **Searched** the whole marketplace for free Megascans materials, three or four keyword searches per layer with every page followed. Distinct free surfaces returned: forest floor 159, grass 198, bare soil 238, rock 248, gravel 212, asphalt 127, water bed 167, and 1,249 overall.
2. **Read the details** of 194 candidates. All are free under both license tiers, none is a limited-time offer, and none forbids AI training by the tool's reply. Each description gives the scan's real size. Scans under 0.8 m were dropped as too small to tile.
3. **Installed 20** straight from the search results, saved twice, nothing left unsaved. About 28 MB each, 562 MB in all, under `ue/Content/Fab`.
4. **Framed each** on a flat 20 m plane, tiled at its real scan size, from two poses.

## The picks

Chosen from the frames by the builder. The orchestrator looked at the forest floor, gravel and rock sheets and agrees on those three.

| Paint layer | Pick | Scan | What the frame shows | Link |
|---|---|---|---|---|
| `forest_floor` | Fallen Oak Leaves | 4 m | dark leaf litter with oak-sized leaves. Fits | https://www.fab.com/listings/ef487f44-ccdf-4fa0-a2a2-b0a02e0ac9bc |
| `grass` | Uncut Grass | 1 m | fresh green clumpy grass. Fits rough park grass. A faint repeat from low down | https://www.fab.com/listings/22dd0fcd-ee19-4da3-a546-8aca1b227484 |
| `bare_soil` | Soil Mud | 2 m | dark brown damp soil, the only dark one of four. A faint grid far away | https://www.fab.com/listings/01a37c9a-d12d-4ec4-8add-2a2c244efabd |
| `rock` | none yet | | four tried. On a flat plane none reads as a rock face, and two repeat in rows | |
| `gravel` | Gravel Floor | 2 m | fine grey-beige gravel, even, no visible repeat. Fits paths and car parks | https://www.fab.com/listings/537dfa49-6fd1-4f55-8026-b485676b075f |
| `asphalt` | Fine Asphalt | 2 m | dark grey-brown, even. Fits | https://www.fab.com/listings/ac4e926c-aea5-4595-9e4c-1f9c609cd999 |
| `water_bed` | Soil Mud | 2 m | smooth dark mud, no repeat. Fits lake silt | https://www.fab.com/listings/594f71d6-43c3-4b09-ba18-325a92f323ff |

A second forest floor, Forest Floor at 2 m, reads as dark soil with twigs and would serve as worn ground under trees: https://www.fab.com/listings/1c904bdc-8712-498a-882f-e5e8fff11914

## What it means

- The catalog was never the limit. Every layer has well over a hundred free candidates.
- A title does not tell the look. Two of the first picks by title came out desert red, and one "asphalt" came out tan. Thumbnails could not be fetched, so the only honest test is to install and look.
- Rock is the open layer. A cliff scan lit on a flat plane says little: the fair test is a steep slope of the real landscape, or a wall mesh.
- All frames are flat. The surfaces carry height maps that the test material does not use, which is the depth the owner asked for in D-031.

## Not verified

- Any surface as a landscape layer. The parent material was only used on a plane.
- A restart after the save for these 20. The files are on disk, and x2b proved the same recipe for two scans.
- Other variants of the same titles: hundreds exist per title.
- The license and AI training flags come from the tool's reply, not from Fab's own pages.
