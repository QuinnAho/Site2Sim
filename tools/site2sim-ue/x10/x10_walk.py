"""experiment x10, engine side. reads PCG assets and turns them into plain dicts. never saves anything.

reuse: Epic's PCGToolset (called by name, see tool()) gives the node list, the edge list and the
graph parameter schema (GetGraphStructure, GetGraphSchema). this file adds what it lacks: settings
that differ from the class default, sub graph links, spawner entries and generation settings.
numbers (depth, string length) are in x10.json.
"""
import json
import os
import re
from pathlib import Path

import unreal

TUNING = json.loads((Path(__file__).resolve().parent / "x10.json").read_text(encoding="utf-8-sig"))
SKIP_PROPS = set(TUNING["skip_props"])
TRACE = os.environ.get("X10_TRACE")
SEEN = set()  # sub objects already opened in this dump, so a cycle cannot loop


def is_plain(v):
    return v is None or isinstance(v, (bool, int, float, str))


def prop_names(obj):
    """the property names of an unreal object or struct: attributes that are not methods."""
    if not isinstance(obj, unreal.Object):  # a struct: dir() also lists its constants (Vector.UP...)
        return [n for n in obj.to_dict() if n not in SKIP_PROPS]
    names = []
    for n in dir(obj):
        if n.startswith("_") or n in SKIP_PROPS:
            continue
        try:
            if callable(getattr(obj, n)):
                continue
        except Exception:  # noqa: BLE001 - some accessors throw on a half-built object
            continue
        names.append(n)
    return names


def path_of(o):
    try:
        return o.get_path_name()
    except Exception:  # noqa: BLE001
        return str(o)


def to_plain(v, depth):
    """a json-safe copy of v. objects owned by a settings object are expanded, assets stay a path."""
    if is_plain(v):
        return v if not isinstance(v, str) else v[:TUNING["max_str"]]
    if isinstance(v, (unreal.Name, unreal.Text)):
        return str(v)
    if isinstance(v, (list, tuple, unreal.Array, unreal.Set)):
        items = list(v)
        out = [to_plain(i, depth) for i in items[:TUNING["max_items"]]]
        if len(items) > TUNING["max_items"]:
            out.append(f"... {len(items)} items")
        return out
    if isinstance(v, unreal.Map):
        return {str(k): to_plain(val, depth) for k, val in list(v.items())[:TUNING["max_items"]]}
    if isinstance(v, unreal.Object):
        p = path_of(v)
        if depth <= 0 or ":" not in p or p in SEEN:
            return p  # a top level asset, a repeat or too deep: name it, do not open it
        SEEN.add(p)
        return {"_class": v.get_class().get_name(), **diff_props(v, depth - 1)}
    if hasattr(v, "get_editor_property") or hasattr(type(v), "static_struct"):
        if depth <= 0:
            return str(v)[:TUNING["max_str"]]
        try:
            return diff_props(v, depth - 1, struct=True)
        except Exception:  # noqa: BLE001
            return str(v)[:TUNING["max_str"]]
    return str(v)[:TUNING["max_str"]]  # enums and anything else


def default_of(obj, struct):
    try:
        return type(obj)() if struct else unreal.get_default_object(obj.get_class())
    except Exception:  # noqa: BLE001
        return None


def diff_props(obj, depth, struct=False):
    """properties of obj that differ from the class default (or all of them when there is no default)."""
    base = default_of(obj, struct)
    out = {}
    for n in prop_names(obj):
        if TRACE:
            with open(TRACE, "a", encoding="utf-8") as t:
                t.write(f"{type(obj).__name__}.{n} depth {depth}\n")
        try:
            v = getattr(obj, n)
            d = getattr(base, n) if base is not None else None
        except Exception:  # noqa: BLE001
            continue
        pv = to_plain(v, depth)
        if base is not None and pv == to_plain(d, depth):
            continue
        out[n] = pv
    return out


def pin_names(pins):
    return [str(p.properties.label) for p in pins]


def subgraph_of(settings):
    over = getattr(settings, "subgraph_override", None)
    inst = getattr(settings, "subgraph_instance", None)
    g = over if over is not None else getattr(inst, "graph", None)
    return path_of(g) if g is not None else None


def spawner_entries(settings):
    """mesh entries of a static mesh spawner: selector class, weights, meshes, cull and collision."""
    sel = getattr(settings, "mesh_selector_parameters", None)
    if sel is None:
        return None
    out = {"selector": sel.get_class().get_name(), "entries": []}
    for e in list(getattr(sel, "mesh_entries", []) or []):
        # the descriptor is not a Python property, so read it from the struct's text form
        text = e.export_text()
        item = {"weight": getattr(e, "weight", None)}
        for key in TUNING["descriptor_keys"]:
            m = re.search(rf"\b{key}=(\([^)]*\)|\"[^\"]*\"|[^,)]*)", text)
            if m:
                item[key] = m.group(1).strip(chr(34))
        out["entries"].append(item)
    return out


def tool(name, *args):
    """call one of Epic's PCGToolset functions by its C++ name (Python has no wrapper for them)."""
    return unreal.get_default_object(unreal.PCGToolset).call_method(name, args=args)


def dump_graph(graph):
    st = tool("GetGraphStructure", graph)
    sch = tool("GetGraphSchema", graph)
    try:
        params = json.loads(sch.graph_params_schema)
    except ValueError:
        params = sch.graph_params_schema
    infos = {str(i.name): i for i in st.nodes}
    nodes = []
    for node in list(graph.nodes) + [graph.get_input_node(), graph.get_output_node()]:
        s = node.get_settings()
        info = infos.get(node.get_name())
        item = {"name": node.get_name(), "title": str(info.title) if info else None,
                "node_type": str(info.node_type) if info else None,
                "enabled": bool(info.enabled) if info else None,
                "comment": str(info.comment) if info and str(info.comment) else None,
                "settings_class": s.get_class().get_name() if s else None,
                "in": pin_names(node.input_pins), "out": pin_names(node.output_pins)}
        if s is not None:
            item["settings"] = diff_props(s, TUNING["depth"])
            item["subgraph"] = subgraph_of(s)
            item["spawner"] = spawner_entries(s)
        nodes.append(item)
    reads = []
    for node in graph.nodes:
        s = node.get_settings()
        if isinstance(s, (unreal.PCGGetActorPropertySettings, unreal.PCGDataFromActorSettings)):
            sel = getattr(s, "actor_selector", None)
            reads.append({"node": node.get_name(), "class": s.get_class().get_name(),
                          "property": str(getattr(s, "property_name", "")),
                          "selector": to_plain(sel, 1) if sel is not None else None})
    edges = [{"from": f"{e.src_node}.{e.src_pin}", "to": f"{e.dest_node}.{e.dest_pin}"} for e in st.edges]
    return {"kind": "graph", "class": graph.get_class().get_name(), "name": str(st.name),
            "description": str(st.description), "node_count": len(nodes), "nodes": nodes, "edges": edges,
            "params": params, "actor_reads": reads, "structure_nodes": [str(n.name) for n in st.nodes],
            "generation": {n: to_plain(getattr(graph, n, None), 2) for n in TUNING["graph_props"]},
            "generation_changed": diff_props(graph, TUNING["depth"])}


def dump_any(asset):
    """graphs get the full walk, instances and everything else get their changed properties."""
    SEEN.clear()
    if isinstance(asset, unreal.PCGGraph):
        return dump_graph(asset)
    if isinstance(asset, unreal.PCGGraphInstance):
        return {"kind": "instance", "class": asset.get_class().get_name(), "graph": path_of(asset.graph),
                "props": diff_props(asset, TUNING["depth"])}
    gen = getattr(asset, "generated_class", None)
    if isinstance(asset, unreal.Blueprint) or gen is not None:
        cls = asset.generated_class() if callable(gen) else None
        cdo = unreal.get_default_object(cls) if cls is not None else None
        return {"kind": "blueprint", "class": asset.get_class().get_name(),
                "generated_class": cls.get_name() if cls is not None else None,
                "base": base_name(cdo), "variables": own_props(cdo)}
    return {"kind": "asset", "class": asset.get_class().get_name(),
            "props": diff_props(asset, TUNING["depth"])}


BASES = ("Actor", "PCGBlueprintElement", "PCGSettings", "Object")


def base_name(cdo):
    """the engine class the blueprint builds on, the first of BASES the object is an instance of."""
    for n in BASES:
        if cdo is not None and isinstance(cdo, getattr(unreal, n)):
            return n
    return None


def own_props(cdo):
    """a blueprint class default: the properties the engine base class does not have (its variables)."""
    base = base_name(cdo)
    if base is None:
        return None
    known = set(dir(unreal.get_default_object(getattr(unreal, base))))
    out = {}
    for n in prop_names(cdo):
        if n in known:
            continue
        try:
            out[n] = to_plain(getattr(cdo, n), TUNING["depth"])
        except Exception:  # noqa: BLE001
            continue
    return out


def list_assets(root):
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    reg.scan_paths_synchronous([root], True)
    return sorted(reg.get_assets_by_path(root, recursive=True), key=lambda a: str(a.package_name))


def out_name(package):
    return str(package).strip("/").replace("/", "__") + ".json"


def sentinel(data):
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump(data, f)
