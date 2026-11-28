"""scatter input: the tree points, from the package's tree table (unreal/trees.csv), written onto one
create points node. only trees whose cluster can reach the patch are written. once a tree step places
real trees, a file that reads them takes this one's place with the same make()."""

import csv

from site2sim_build import scatter_graph as G
from site2sim_build import scatter_rules as R
from site2sim_build import tuning as T


def make(g, ctx):
    trees = ctx.build.get("trees")
    if not trees:
        raise RuntimeError("build.json has no trees block, the clusters need tree points")
    with open(ctx.file(trees["file"]), encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    pts = R.trees_near(rows, R.patch_box(ctx.build), T.SCATTER_CLUSTER_RADIUS_M * R.CM_PER_M)
    ctx.out["scatter_tree_points"] = len(pts)
    return G.table_points(g, pts)
