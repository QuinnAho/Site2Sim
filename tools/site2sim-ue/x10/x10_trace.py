#!/usr/bin/env python3
"""x10 trace: for one dumped graph, what feeds each sampler and which spawners its points reach.

usage: x10_trace.py <dump folder> <graph name, e.g. PCGDemo_Forest> [--spawners]

reads the JSON files the dump step wrote. standard library only. named reroutes are joined by equal title,
because a usage node has no edge to its declaration.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

SAMPLERS = ("SurfaceSampler", "SplineSampler", "CreatePointsGrid")
# nodes that only carry a value on: the walk back from a sampler pin goes through them
CARRIERS = ("Reroute", "DeleteAttributes", "MetadataMaths", "CreateAttributeSet", "MetadataVector",
            "GetActorProperty", "CopyAttributes", "AddAttribute")
SHAPING = ("DensityFilter", "AttributeNoise", "NormalToDensity", "Difference", "SelfPruning", "Distance",
           "DensityRemap", "AttributeFiltering", "Subgraph", "Projection", "PointMatchAndSet", "CopyPoints",
           "BoundsModifier", "PointExtentsModifier", "InnerIntersection", "TransformPoints", "Merge")


def short(settings_class):
    return str(settings_class).replace("PCG", "").replace("Settings", "")


def load_graph(dump, name):
    """the graph's nodes by name, and forward and backward edge maps with named reroutes joined."""
    files = sorted(Path(dump).glob(f"*__{name}.json"))
    if len(files) != 1:
        sys.exit(f"FAIL x10_trace - expected one dump file for {name}, found {len(files)}")
    g = json.loads(files[0].read_text(encoding="utf-8-sig"))
    nodes = {n["name"]: n for n in g["nodes"]}
    fwd, back = defaultdict(list), defaultdict(list)
    for e in g["edges"]:
        a, ap = e["from"].rsplit(".", 1)
        b, bp = e["to"].rsplit(".", 1)
        fwd[a].append((ap, b, bp))
        back[b].append((bp, a, ap))
    decl = {n["title"]: k for k, n in nodes.items() if "NamedRerouteDeclaration" in n["settings_class"]}
    joined = 0
    for k, n in nodes.items():
        if "NamedRerouteUsage" in n["settings_class"] and n["title"] in decl:
            d = decl[n["title"]]
            fwd[d].append(("Out", k, "In"))
            back[k].append(("In", d, "Out"))
            joined += 1
    return g, nodes, fwd, back, joined


def pin_source(nodes, back, node, pin, hops=12):
    """walk back from an input pin through carrier nodes. returns (kind, text)."""
    cur, cur_pin, notes = node, pin, []
    for _ in range(hops):
        srcs = [(a, ap) for bp, a, ap in back.get(cur, []) if bp == cur_pin or cur_pin is None]
        if not srcs:
            return "none", " <- ".join(notes) or "unconnected"
        a = srcs[0][0]
        n = nodes[a]
        s = n.get("settings") or {}
        kind = short(n["settings_class"])
        if kind == "DeleteAttributes":
            notes.append(f"keep attribute {s.get('selected_attributes')}")
        elif kind == "GetActorProperty":
            return "actor", " <- ".join(notes + [f"actor property {s.get('property_name')}"])
        elif kind == "CreateAttributeSet":
            return "constant", " <- ".join(notes + [f"constant {json.dumps(s.get('attribute_types'))}"])
        elif kind == "MetadataMaths":
            notes.append(f"maths {s.get('operation')}")
        elif not any(c in kind for c in CARRIERS):
            return "other", " <- ".join(notes + [f"{a} [{n['title']}]"])
        cur, cur_pin = a, None
    return "deep", " <- ".join(notes)


def forward_chain(nodes, fwd, start):
    """shaping nodes and spawners reached from start, first-seen order, with the pin each was entered on."""
    seen, order, todo = {start}, [], [start]
    while todo:
        cur = todo.pop(0)
        for _, b, bp in fwd.get(cur, []):
            if b in seen:
                continue
            seen.add(b)
            todo.append(b)
            kind = short(nodes[b]["settings_class"])
            if any(k in kind for k in SHAPING) or "Spawner" in kind or "SpawnActor" in kind:
                order.append((b, bp))
    return order


def spawner_entries(node):
    sp = node.get("spawner") or {}
    rows = []
    for e in sp.get("entries") or []:
        rows.append({"mesh": str(e.get("StaticMesh") or "?").rsplit(".", 1)[-1], "weight": e.get("weight"),
                     "cull": [e.get("InstanceStartCullDistance"), e.get("InstanceEndCullDistance")],
                     "collision": e.get("CollisionProfileName")})
    return sp.get("selector"), rows


def collision_counts(nodes):
    """spawner entries per collision profile across a graph."""
    counts = defaultdict(int)
    for n in nodes.values():
        for row in spawner_entries(n)[1]:
            counts[row["collision"]] += 1
    return dict(counts)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dump")
    ap.add_argument("graph")
    ap.add_argument("--spawners", action="store_true", help="also list spawners and collision counts")
    a = ap.parse_args()
    g, nodes, fwd, back, joined = load_graph(a.dump, a.graph)
    print(f"{a.graph}: {len(nodes)} nodes, {len(g['edges'])} edges, {joined} named reroute usages joined")
    for k, n in nodes.items():
        kind = short(n["settings_class"])
        if not any(kind.startswith(s) for s in SAMPLERS):
            continue
        print("=" * 100)
        print(f"{k} [{kind}] stored {json.dumps(n.get('settings'))}")
        for pin in n["in"]:
            if any(bp == pin for bp, _, _ in back.get(k, [])):
                print(f"   pin {pin}: {pin_source(nodes, back, k, pin)[1]}")
        for b, bp in forward_chain(nodes, fwd, k):
            s = nodes[b].get("settings") or {}
            print(f"   -> {b} [{nodes[b]['title']}] on {bp} {json.dumps(s)[:200]}")
    if a.spawners:
        print("#" * 100)
        for k, n in nodes.items():
            if "StaticMeshSpawner" in n["settings_class"]:
                sel, rows = spawner_entries(n)
                print(k, sel, json.dumps(rows))
        print("collision profiles by entry:", json.dumps(collision_counts(nodes)))


if __name__ == "__main__":
    main()
