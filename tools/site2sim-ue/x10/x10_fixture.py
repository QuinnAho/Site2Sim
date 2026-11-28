"""x10 step 2: prove the walker on a graph of known shape. builds it in memory, dumps it, compares.

fails (the run exits non-zero) when the dump differs from what was built, or when env X10_BAD_ASSET names
an asset that does not exist. nothing is saved.
"""
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x10_walk as w  # noqa: E402

fx = w.TUNING["fixture"]
bad = os.environ.get("X10_BAD_ASSET")
if bad:
    asset = unreal.EditorAssetLibrary.load_asset(bad)
    if asset is None:
        raise RuntimeError(f"asset does not exist: {bad}")

graph = unreal.new_object(unreal.PCGGraph, name="X10Fixture")
made = []
for cls in (unreal.PCGSurfaceSamplerSettings, unreal.PCGTransformPointsSettings,
            unreal.PCGStaticMeshSpawnerSettings):
    node, _settings = graph.add_node_of_type(cls)
    made.append(node)
graph.add_edge(made[0], "Out", made[1], "In")
graph.add_edge(made[1], "Out", made[2], "In")

pd = unreal.PCGParamDefinition()
pd.name = fx["param_name"]
pd.type = unreal.PCGMetadataTypes.DOUBLE
pd.description = "fixture density"
pd.default_value_json = json.dumps(fx["param_default"])
if not w.tool("SetGraphParams", graph, [pd]):
    raise RuntimeError("set_graph_params refused the fixture parameter")

dump = w.dump_graph(graph)
classes = sorted(n["settings_class"] for n in dump["nodes"] if n["name"] in {m.get_name() for m in made})
want = sorted(["PCGSurfaceSamplerSettings", "PCGTransformPointsSettings", "PCGStaticMeshSpawnerSettings"])
names = {m.get_name() for m in made}
inner = [e for e in dump["edges"] if all(s.split(".")[0] in names for s in (e["from"], e["to"]))]
text = json.dumps(dump["params"])
problems = []
if len(made) != fx["nodes"] or classes != want:
    problems.append(f"nodes {classes}")
if len(inner) != fx["edges"]:
    problems.append(f"edges {len(inner)}")
if fx["param_name"].lower() not in text.lower() or str(fx["param_default"]) not in text:
    problems.append(f"param {text[:200]}")
out = os.environ.get("X10_OUT")
if out:
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "fixture_dump.json"), "w", encoding="utf-8") as f:
        json.dump(dump, f, indent=2, default=str)
if problems:
    raise RuntimeError("dump does not match the fixture: " + "; ".join(problems))
w.sentinel({"note": f"fixture dump matches: {len(made)} nodes, {len(inner)} edges, "
            f"param {fx['param_name']}={fx['param_default']}"})
