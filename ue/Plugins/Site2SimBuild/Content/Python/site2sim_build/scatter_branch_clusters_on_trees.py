"""scatter branch: clusters on trees, the Electric Dreams forest floor. the floor has no sampler of its
own: a small cluster of points per class is copied onto every tree point, kept inside the patch, dropped
onto the ground, held to its paint weights and slope, and thinned by ClutterDensity or DebrisDensity."""

from site2sim_build import scatter_graph as G

INPUTS = ("ground", "trees")


def add(g, inputs, plans):
    for p in plans:
        cluster = G.table_points(g, [(x, y, 0.0, i + 1) for i, (x, y) in enumerate(p["cluster"])])
        copied = G.inside_volume(g, G.copy_onto(g, cluster, inputs["trees"]))
        G.finish_class(g, G.project(g, copied, inputs["ground"]), p)
