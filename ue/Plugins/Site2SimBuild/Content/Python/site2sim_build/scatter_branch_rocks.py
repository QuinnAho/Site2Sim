"""scatter branch: rocks. a surface sampler of its own per class, the slope filter and the paint weights
(the Electric Dreams rock shape), thinned by RockDensity."""

from site2sim_build import scatter_graph as G

INPUTS = ("ground",)


def add(g, inputs, plans):
    for p in plans:
        G.surface_class(g, inputs["ground"], p)
