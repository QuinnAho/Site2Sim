"""scatter branch: edges. a surface sampler per class on gravel and asphalt, kept where the weight is mid
way, which is where a hard surface meets the ground. thinned by RubbleDensity."""

from site2sim_build import scatter_graph as G

INPUTS = ("ground",)


def add(g, inputs, plans):
    for p in plans:
        G.surface_class(g, inputs["ground"], p)
