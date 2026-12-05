"""scatter branch: the ground plants and the things lying on the ground (lane gp step 3 part 2 and step 4).
one surface sampler per class over the patch, its points kept where its group's cover map says, at the
row's density at cover 1, then placed (size, turn, sunk by the row's sink_cm) and spawned. the cover map is
the only placement rule: no paint weight or slope filter follows, they are in the map already."""

from site2sim_build import scatter_graph as G

INPUTS = ("ground", "cover")


def add(g, inputs, plans):
    for p in plans:
        tex = inputs["cover"](p["file"], p["channel"])
        pts = G.keep_by_cover(g, G.cover_points(g, inputs["ground"], tex, p["rate"], p["seed"], p["extent_cm"]))
        placed = G.place(g, pts, p["scale"], p["sink_cm"], seed_param="Seed")
        G.spawn(g, placed, p["meshes"], p["cull"], p["collision"], p["tag"])
