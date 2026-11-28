"""scatter input: where things may go, from the landscape's paint weights. one attribute per paint layer,
named after it, on every point the graph samples or drops onto the ground. a later source (a mask image,
a biome map) is a new file with the same make()."""

from site2sim_build import scatter_graph as G


def make(g, _ctx):
    return G.landscape(g)
