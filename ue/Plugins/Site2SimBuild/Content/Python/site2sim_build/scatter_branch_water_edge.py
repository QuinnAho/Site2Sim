"""scatter branch: the water's edge. a surface sampler per class on the water bed, kept where its weight
is mid way, the shore. thinned by WaterEdgeDensity."""

from site2sim_build import scatter_graph as G

INPUTS = ("ground",)


def add(g, inputs, plans):
    for p in plans:
        G.surface_class(g, inputs["ground"], p)
