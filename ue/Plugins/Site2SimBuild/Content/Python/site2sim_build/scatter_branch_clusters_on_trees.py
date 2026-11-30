"""scatter branch: clusters on trees, the Electric Dreams forest floor. the floor has no sampler of its
own: a small cluster of points per class is copied onto every tree point, kept inside the patch, dropped
onto the ground, held to its paint weights and slope, and thinned by ClutterDensity or DebrisDensity."""

from site2sim_build import scatter_graph as G

INPUTS = ("ground",)
# the step gives each class its own cluster and its own trees (scatter_rules.floor_plan), sized to the class's
# budget, so the count holds the density whatever the tree count
FLOOR = True


def add(g, inputs, plans):
    for p in plans:
        if not p["trees"]:
            continue
        cluster = G.table_points(g, [(x, y, 0.0, i + 1) for i, (x, y) in enumerate(p["cluster"])])
        copied = G.inside_volume(g, G.copy_onto(g, cluster, G.table_points(g, p["trees"])))
        G.finish_class(g, G.project(g, copied, inputs["ground"]), p)
