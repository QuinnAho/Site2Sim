#!/usr/bin/env python3
"""v1 part 2: the diagnosis of the grown oaks (D-044, D-045), cases revised by D-048. one oak per case,
measured, dumped and framed.

python tools/site2sim-ue/v1/v1_diag.py [--part p3] fields|make|run|level|frames|judge|table <case...>, with an
editor the kit started (judge and table need none). cases and their settings are in v1.json under "diag".
--part p3 runs part 3a (D-049): the "p3" section over "diag", outputs to .runs/v1/p3, saves under its folder.
- fields: every field of the Grower (a fresh copy of the pack's graph) and of the pack's grower preset,
  read with get_object_properties before any change, to .runs/v1/diag/fields.json. also the graph's
  wiring, the loader's pins and the Scale node's settings.
- make <case>: its own copy of the pack graph, /Game/Sites/_grown/diag/PVE_diag_<case>, wired for the
  case (grower: the Grower feeds the export path, grow_on: the loader feeds the Grower's In pin, nodes:
  Rotate and Remove Branches between the loader and the export path), its values set and read back.
- run <case>: run and export the case's graph with save off, save only dirty packages under the diag
  folder, measure the mesh, dump its bones as s2s-tree-skeleton/1, hash the pack. P (the pack oak) and
  O1 to O8 (part 1's grown oaks) are measured and dumped only, never exported.
- level [case...]: /Game/Sites/_grown/diag, the cases' trees in a row 25 m apart on part 1's plane and light,
  a camera S2S_View_Diag along the row.
- frames [case...]: two frames per tree, side on at twice its height and the same turned 90 degrees, the
  other trees hidden. each pose is captured twice, the first only streams textures in.
- judge [case...]: lane tf's judge on each case's dump, and its crown width over height, to judge.json.
- limbs, leaf (part set3, 4): limbs reads dumps only, leaf probes the exported mesh's foliage parts.
- variety, rowframes (part set2 and set3): /Game/Sites/_grown/variety2, part 1's two row level with the set
  in one row and the pack oaks in the other, and one frame of each row from one fixed pose.
- table [case...]: the result table from the run and frames records (and judge.json when the part has a
  judge), to .runs/v1/<part>/table.md.
writes .runs/v1/diag/<verb>[_<case>].json and prints one PASS or FAIL line.
"""
import json
import sys
import time
from pathlib import Path

import v1common as C
import v1rules as R

sys.path.insert(0, str(C.HERE.parent))

GROWER_CLASS = "PVGrowerSettings"
TAG = "s2s.v1"
TREE_TAG = "s2s.v1.diag.tree"
# which section of v1.json drives the run, set by --part
PART = "diag"

# engine side, runs inside the editor


def _pve():
    import unreal

    return unreal.get_editor_subsystem(unreal.ProceduralVegetationEditorSubsystem)


def _graph(path):
    import unreal

    return _pve().get_graph(unreal.load_asset(path))


def _props(obj, names):
    import unreal

    return json.loads(unreal.ToolsetLibrary.get_object_properties(obj, [unreal.Name(n) for n in names]))


def _all_props(obj):
    """every top level property of obj with its whole value, and the dotted path of every leaf."""
    import unreal

    TL = unreal.ToolsetLibrary
    top = [str(n).split(" ")[0] for n in TL.list_object_property_names(obj, False, "", "", 1)]
    paths = [str(n) for n in TL.list_object_property_names(obj, False, "", "", 0)]
    values, unread = {}, {}
    # some fields refuse a read (PCG's own bookkeeping), so one at a time
    for n in top:
        try:
            values.update(_props(obj, [n]))
        except Exception as e:
            unread[n] = str(e)[-200:]
    return {"top": top, "paths": paths, "values": values, "unread": unread}


def _node_facts(graph):
    """each node's settings class, pins with their edges, by name."""
    out = {}
    for n in graph.get_editor_property("nodes"):
        s = n.get_settings()

        def pins(kind, n=n):
            ps = []
            for p in n.get_editor_property(kind):
                ends = []
                for e in p.get_editor_property("edges"):
                    other = e.get_editor_property("input_pin" if kind == "input_pins" else "output_pin")
                    ends.append([other.get_editor_property("node").get_name(), str(_label(other))])
                ps.append({"label": str(_label(p)), "edges": ends})
            return ps

        out[n.get_name()] = {"settings": s.get_class().get_name() if s else None,
                             "in": pins("input_pins"), "out": pins("output_pins")}
    return out


def _label(pin):
    return pin.get_editor_property("properties").get_editor_property("label")


def _nodes(graph):
    return {n.get_name(): n for n in graph.get_editor_property("nodes")}


def _by_class(graph, cls):
    return [n for n in graph.get_editor_property("nodes")
            if n.get_settings() is not None and n.get_settings().get_class().get_name() == cls]


def _copy(src_path, folder, name):
    """the case's own copy of the pack graph, made once and saved. returns the graph."""
    import unreal

    path = f"{folder}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return _graph(path), False
    graph = _pve().create_graph(name, folder, unreal.load_asset(src_path))
    if graph is None:
        raise RuntimeError("create_graph returned None")
    got = graph.get_outer().get_path_name().split(".")[0]
    if got != path:
        raise RuntimeError(f"create_graph made {got}, want {path}")
    unreal.EditorAssetLibrary.save_loaded_asset(graph.get_outer(), False)
    return graph, True


def engine_fields(src_path, folder, name, preset_path):
    import unreal

    graph, made = _copy(src_path, folder, name)
    grower = _by_class(graph, GROWER_CLASS)[0]
    preset = unreal.load_asset(preset_path)
    scales = {}
    for n in graph.get_editor_property("nodes"):
        st = n.get_settings()
        if st is not None and "Scale" in st.get_class().get_name():
            scales[n.get_name()] = _all_props(n.get_settings())["values"]
    types = [str(t) for t in _pve().list_node_types()]
    return {"graph": graph.get_path_name(), "made": made, "grower_node": grower.get_name(),
            "grower": _all_props(grower.get_settings()), "preset": _all_props(preset),
            "nodes": _node_facts(graph), "scales": scales, "node_types": types}


def engine_dump(mesh_path, out_file):
    """bones of one skeletal mesh as a tree skeleton: metres, z up, parent ids. reads only, never commits.
    the orchestrator's dump_skeleton, copied."""
    import unreal

    m = unreal.load_asset(mesh_path)
    sk = m.get_editor_property("skeleton")
    names = [str(n) for n in unreal.AnimPoseExtensions.get_bone_names(sk.get_reference_pose())]
    mod = unreal.SkeletonModifier()
    mod.set_skeletal_mesh(m)
    idx = {n: i for i, n in enumerate(names)}
    pts = []
    for i, n in enumerate(names):
        t = mod.get_bone_transform(n, True)
        par = str(mod.get_parent_name(n))
        pts.append({"id": i, "parent": idx.get(par, -1),
                    "p": [round(t.translation.x / 100, 4), round(t.translation.y / 100, 4),
                          round(t.translation.z / 100, 4)], "r": None})
    doc = {"schema": "s2s-tree-skeleton/1", "tree": mesh_path, "source": "bones", "units": "m", "up": "z",
           "points": pts}
    Path(out_file).parent.mkdir(parents=True, exist_ok=True)
    with open(out_file, "w") as f:
        json.dump(doc, f)
    return len(pts)


def _vec(v):
    return [round(float(getattr(v, a)), 4) for a in ("x", "y", "z")] if v is not None else None


def engine_leaf(mesh_path, limit, text_file=None):
    """part 4: what the exported mesh holds of its foliage. the Nanite assembly's parts (the twig meshes, with
    their own bounds) and, when python can read them, the assembly's nodes and their transforms. reads only.
    returns every field it could read and the error of each it could not."""
    import unreal

    m = unreal.load_asset(mesh_path)
    ns = m.get_editor_property("nanite_settings")
    out = {"mesh": mesh_path, "errors": {}}
    try:
        ad = ns.get_editor_property("nanite_assembly_data")
    except Exception as e:
        out["errors"]["assembly"] = f"{type(e).__name__}: {e}"[:300]
        return out
    out["assembly_fields"] = [a for a in dir(ad) if not a.startswith("_")][:60]
    if text_file:
        # the struct's text form carries the protected fields too
        try:
            text = ad.export_text()
            Path(text_file).parent.mkdir(parents=True, exist_ok=True)
            Path(text_file).write_text(text, encoding="utf-8")
            out["text_len"] = len(text)
        except Exception as e:
            out["errors"]["export_text"] = f"{type(e).__name__}: {e}"[:200]
    for name in ("parts", "nodes", "instances", "transforms"):
        try:
            v = ad.get_editor_property(name)
        except Exception as e:
            out["errors"][name] = f"{type(e).__name__}: {e}"[:200]
            continue
        rows = []
        for item in list(v)[:limit]:
            row = {"type": type(item).__name__}
            for a in dir(item):
                if a.startswith("_"):
                    continue
                try:
                    x = item.get_editor_property(a)
                except Exception:
                    continue
                if hasattr(x, "translation"):
                    row[a] = {"t": _vec(x.translation), "s": _vec(x.scale3d)}
                elif hasattr(x, "x") and hasattr(x, "z"):
                    row[a] = _vec(x)
                elif isinstance(x, (int, float, str, bool)) or x is None:
                    row[a] = x
                else:
                    row[a] = str(x)[:120]
            rows.append(row)
        out[name] = {"count": len(v), "rows": rows}
    return out


def engine_measure(mesh_path, breast_cm, half_cm):
    import v1_grow

    return v1_grow._measure(mesh_path, breast_cm, half_cm)


def _pin(node, kind, label):
    for p in node.get_editor_property(kind):
        if str(_label(p)) == label:
            return p
    raise RuntimeError(f"{node.get_name()} has no {kind} pin {label}")


def _clear_inputs(graph, node, label):
    """remove every edge into node's input pin label. returns what fed it, by node name."""
    pin = _pin(node, "input_pins", label)
    was = []
    for e in list(pin.get_editor_property("edges")):
        up_pin = e.get_editor_property("input_pin")
        up = up_pin.get_editor_property("node")
        was.append(up.get_name())
        graph.remove_edge(up, _label(up_pin), node, _label(pin))
    return was


def _node_named(graph, type_name, name, x, y):
    """the node of that name, added when missing, so a rerun of make reuses it."""
    n = _nodes(graph).get(name)
    if n is not None:
        return n
    r = _pve().add_node(graph, type_name, name, "", "", x, y)
    if str(r.get_editor_property("name")) != name:
        raise RuntimeError(f"add_node named it {r.get_editor_property('name')}, want {name}")
    node = _nodes(graph).get(name)
    if node is None:
        raise RuntimeError(f"add_node {type_name} left no node {name}")
    return node


def _read(settings, dotted):
    import v1_grow

    top = dotted.split(".")[0]
    return v1_grow._pick(_props(settings, [top]), dotted)


def engine_make(src_path, folder, name, case, reroute_name, loader_class, loader_pin, scale_node=None,
                other_scales=()):
    """the case's own graph copy, wired for the case and its values set and read back, then saved."""
    import unreal
    import v1_grow

    graph, made = _copy(src_path, folder, name)
    nodes = _nodes(graph)
    reroute = nodes[reroute_name]
    loader = _by_class(graph, loader_class)[0]
    grower = _by_class(graph, GROWER_CLASS)[0]
    out, inp = unreal.Name("Out"), unreal.Name("In")
    wiring = case["wiring"]
    was = _clear_inputs(graph, reroute, "In")
    targets = {"grower": grower}
    if scale_node:
        # part 4: the export path's own Scale node, the only one a case may set
        targets["scale"] = nodes[scale_node]
    if wiring == "grower":
        graph.add_edge(grower, out, reroute, inp)
    elif wiring == "grow_on":
        _clear_inputs(graph, grower, "In")
        graph.add_edge(loader, unreal.Name(loader_pin), grower, inp)
        graph.add_edge(grower, out, reroute, inp)
    elif wiring == "nodes":
        rot = _node_named(graph, "ProceduralVegetationRotateBranches", "diag_rotate", -600, 0)
        rem = _node_named(graph, "ProceduralVegetationRemoveBranches", "diag_remove", -300, 0)
        _clear_inputs(graph, rot, "In")
        _clear_inputs(graph, rem, "In")
        graph.add_edge(loader, unreal.Name(loader_pin), rot, inp)
        graph.add_edge(rot, out, rem, inp)
        graph.add_edge(rem, out, reroute, inp)
        targets |= {"rotate": rot, "remove": rem}
    else:
        raise RuntimeError(f"unknown wiring {wiring}")
    sets = {}
    for key, values in (case.get("sets") or {}).items():
        st = targets[key].get_settings()
        ok = bool(unreal.ToolsetLibrary.set_object_properties(st, json.dumps(values))) if values else True
        sets[key] = {"ok": ok, "want": values, "read": {k: _read(st, k) for k in values}}
    unreal.EditorAssetLibrary.save_loaded_asset(graph.get_outer(), False)
    w = v1_grow.engine_wiring(f"{folder}/{name}")
    others = {n: _read(nodes[n].get_settings(), "Scale") for n in other_scales}
    return {"others": others, "made": made, "reroute_was": was, "sets": sets,
            "export_node": w["export_node"], "chain": [n for n, _ in w["upstream"]],
            "grower_upstream": w["grower_upstream"], "feeds": w["feeds"]}


def _level_trees():
    import unreal

    out = {}
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        tags = [str(t) for t in a.get_editor_property("tags")]
        if TREE_TAG in tags:
            case = next(t for t in tags if t.startswith(TREE_TAG + "."))[len(TREE_TAG) + 1:]
            out[case] = a
    return out


def engine_level(level, trees, lay, label, folder, cvars):
    """trees: [{case, path, x_cm}]. a plane, the light, a row of trees, a camera, saved and read back."""
    import importlib
    import types

    import unreal
    import v1_level
    from site2sim_build import step_light

    # call_engine reloads only this module, and the editor keeps v1_level from its first import
    L = importlib.reload(v1_level)
    eas = L._open_fresh(level)
    half = lay["ground_half_size_cm"]
    mid = max(t["x_cm"] for t in trees) / 2
    ground = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(mid, 0, 0))
    ground.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane"))
    ground.set_actor_scale3d(unreal.Vector(half * 2 / 100, half * 2 / 100, 1))
    ground.set_actor_label("s2s_v1_diag_ground")
    L._tag(ground, TAG)
    ctx = types.SimpleNamespace(build={}, out={})
    step_light.run(ctx)
    provider = L._provider(folder)
    placed = []
    for t in trees:
        m = unreal.load_asset(t["path"])
        if m is None:
            raise RuntimeError(f"missing {t['path']}")
        # actor at the origin, so the instance's place is its world place. its own base on the ground
        actor = eas.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
        actor.set_actor_label(f"s2s_v1_diag_{t['case']}")
        L._tag(actor, TAG, TREE_TAG, f"{TREE_TAG}.{t['case']}")
        b = m.get_bounds()
        L._add_tree(actor, m, provider, t["x_cm"], 0.0, -(b.origin.z - b.box_extent.z))
        placed.append({**t, "height_cm": round(b.box_extent.z * 2, 1),
                       "centre_x_cm": round(t["x_cm"] + b.origin.x, 1), "centre_y_cm": round(b.origin.y, 1)})
    cam = eas.spawn_actor_from_class(unreal.CameraActor,
                                     unreal.Vector(-lay["camera_back_cm"], 0, lay["eye_cm"]))
    cam.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False)
    cam.set_actor_label(label)
    L._tag(cam, TAG)
    if not L._les().save_current_level():
        raise RuntimeError("could not save the level")
    back = engine_show(level, None, cvars)
    cams = [a.get_actor_label() for a in unreal.get_editor_subsystem(
        unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(a, unreal.CameraActor)]
    return {"trees": placed, "light": ctx.out, "read_back": back, "cameras": cams}


def engine_show(level, case, cvars):
    """only case's tree visible (all when case is None), in level, loaded from disk when not open.
    returns {case: instances} of every tree read back."""
    import unreal
    import v1_level as L

    if L._les().get_current_level().get_outermost().get_name() != level:
        if not L._les().load_level(level):
            raise RuntimeError(f"could not load {level}")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for c in cvars:
        unreal.SystemLibrary.execute_console_command(world, c)
    out = {}
    for k, a in _level_trees().items():
        comps = a.get_components_by_class(unreal.InstancedSkinnedMeshComponent)
        for c in comps:
            c.set_visibility(case is None or k == case)
        out[k] = sum(c.get_instance_count() for c in comps)
    return out


# host side


def diag():
    t = C.tuning()
    if PART == "diag":
        return t["diag"]
    # part 3b (set2) lays its keys over p3's, which lay over diag's
    base = {**t["diag"], **t["p3"]} if PART in ("set2", "set3") else t["diag"]
    return {**base, **t[PART]}


def diag_dir():
    d = C.out_dir() / PART
    d.mkdir(parents=True, exist_ok=True)
    return d


def write(name, data):
    p = diag_dir() / name
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return p


def fields(s, t):
    d = diag()
    src = f"{t['oak_folder']}/{t['pve_asset']}"
    r = C.call_engine(s, "v1_diag", "engine_fields", src, d["folder"], d["fields_graph"], d["preset"])
    r["grower_vs_preset"] = R.field_diff(r["grower"]["values"]["growerParams"],
                                         r["preset"]["values"]["growthParams"])
    return r


def _mesh(t, case):
    return R.diag_mesh(case, diag(), t["oak_folder"], t["set_folder"])


def engine_dirty(prefixes):
    """{prefix: dirty package names under it}. reads only."""
    import v1_grow

    return {p: v1_grow._dirty_under(p) for p in prefixes}


def _dirty_elsewhere(s, t):
    """dirty packages in the pack, and under the grown root but outside the diag folder (part 1's oaks
    and level). nothing here saves them: they are only reported."""
    d = diag()
    r = C.call_engine(s, "v1_diag", "engine_dirty", ["/Game/Megaplant_Library/", t["grown_root"] + "/"])
    ours = d["folder"] + "/"
    grown = [p for p in r[t["grown_root"] + "/"] if not p.startswith(ours) and p != d["level"]]
    return {"pack": r["/Game/Megaplant_Library/"], "grown_outside_diag": grown}


def _dump(s, t, case):
    """the tree's bones as s2s-tree-skeleton/1, then the judge's own reader loads it here, outside the
    engine. no verdict on the form: that is the orchestrator's."""
    import tree_form

    path = diag_dir() / "skeletons" / f"{case}.json"
    n = C.call_engine(s, "v1_diag", "engine_dump", _mesh(t, case), str(path))
    tree = tree_form.load_dump(path)
    return {"path": str(path), "points": n, "loaded_points": len(tree.pos),
            "roots": int((tree.parent == -1).sum())}


def _measure(s, t, case):
    p = t["proof"]
    return C.call_engine(s, "v1_diag", "engine_measure", _mesh(t, case), p["breast_height_m"] * 100.0,
                         p["slice_half_cm"])


def make(s, t, case):
    d = diag()
    c = json.loads(json.dumps(d["cases"][case]))
    if "length_of_authored" in c:
        # the authored oak's own height, from case P and the graph's Scale node on the export path
        pack = json.loads((diag_dir() / "run_P.json").read_text(encoding="utf-8"))
        fl = json.loads((diag_dir() / "fields.json").read_text(encoding="utf-8"))
        scale = fl["scales"][d["scale_node"]]
        c["sets"]["grower"][d["length_key"]] = R.grow_on_length_m(pack["mesh"]["height_cm"], scale["scale"],
                                                                   c["length_of_authored"])
    src = f"{t['oak_folder']}/{t['pve_asset']}"
    r = C.call_engine(s, "v1_diag", "engine_make", src, d["folder"], f"PVE_diag_{case}", c, d["reroute"],
                      t["loader_class"], d["loader_pin"], d["scale_node"], d.get("other_scales", []))
    r["case"] = c
    # a setter that says True but reads back another value counts as failed
    for v in r["sets"].values():
        v["off"] = R.values_off(v["want"], v["read"], d["set_tol"])
    sets_ok = all(v["ok"] and not v["off"] for v in r["sets"].values())
    w = d["wiring_check"][c["wiring"]]
    chain_ok = all(n in r["chain"] for n in w["on_path"]) and not any(n in r["chain"] for n in w["off_path"])
    # part 4: Scale_0 must be on the export chain, and the two other Scale nodes must still read as the pack's
    scale_ok = True
    if "scale" in c["sets"]:
        fp = C.out_dir() / "diag" / "fields.json"
        pack = {n: v["scale"] for n, v in json.loads(fp.read_text(encoding="utf-8"))["scales"].items()}
        r["scale_on_chain"] = d["scale_node"] in r["chain"]
        r["others_off"] = R.values_off({n: pack[n] for n in r["others"]}, r["others"], d["set_tol"])
        scale_ok = r["scale_on_chain"] and not r["others_off"]
    r["ok"] = sets_ok and chain_ok and scale_ok
    return r


def run(s, t, case):
    """make, run and export one case, measure, dump, hash the pack. P (the pack oak) and O1 to O8 (part 1's
    grown oaks) are measured and dumped only."""
    import v1_grow as G

    d = diag()
    rec = {"case": case}
    if case not in d["cases"]:
        rec["mesh"] = _measure(s, t, case)
        rec["export_sec"] = None
        if not rec["mesh"].get("loaded"):
            rec["stop"] = [f"no mesh at {_mesh(t, case)}"]
    else:
        rec["make"] = make(s, t, case)
        if not rec["make"]["ok"]:
            rec["stop"] = ["make failed"]
            return rec
        wind = f"{t['oak_folder']}/{t['wind_settings']}"
        p = t["proof"]
        # saves only under the diag folder, so part 1's oaks and level are never written even if dirty
        with C.VramSampler() as vs:
            r = C.call_engine(s, "v1_grow", "engine_case", f"{d['folder']}/PVE_diag_{case}", {}, d["folder"],
                              case, wind, t["limits"], d["folder"], p["breast_height_m"] * 100.0,
                              p["slice_half_cm"])
        r["vram_peak_mb"] = vs.peak
        r["pack_unchanged"], r["pack_diff"] = C.pack_unchanged()
        rec.update(r)
        why = G.stop_reasons(r, t)
        if r["export_error"] or not r["mesh"].get("loaded"):
            why.append(f"export failed: {r['export_error']!r}")
        if why:
            rec["stop"] = why
    if rec["mesh"].get("loaded"):
        rec["dump"] = _dump(s, t, case)
    rec["dirty"] = _dirty_elsewhere(s, t)
    rec["pack_unchanged"], rec["pack_diff"] = C.pack_unchanged()
    stops = rec.setdefault("stop", [])
    if not rec["pack_unchanged"] and not any(w.startswith("pack changed") for w in stops):
        stops.append(f"pack changed: {rec['pack_diff'][:5]}")
    if not stops:
        del rec["stop"]
    write(f"run_{case}.json", rec)
    return rec


def _layout(t, cases):
    d = diag()
    return [{"case": c, "path": _mesh(t, c), "x_cm": i * d["spacing_cm"]} for i, c in enumerate(cases)]


def level(s, t, cases):
    d = diag()
    lay = {**t["level_layout"], **d["layout"]}
    cvars = json.loads((C.HERE.parent / "s2sue.json").read_text(encoding="utf-8"))["frame_cvars"]
    return C.call_engine(s, "v1_diag", "engine_level", d["level"], _layout(t, cases), lay, d["camera_label"],
                         t["grown_root"], cvars)


def _shot(s, pose, folder, name, cfg):
    import kitmcp

    args = {"location": pose["location"], "rotation": pose["rotation"], "fov": pose["fov"], "mode": "Lit",
            "width": pose["width"], "height": pose["height"], "name": name, "out_dir": str(folder),
            "route": cfg["frame_route"], "settle_frames": cfg["frame_settle_frames"], "ray_tracing": False}
    _, fr = kitmcp.tool(s, C.X.VK_TOOLSET, "capture_frame", args, {"steps": []}, time.monotonic)
    return json.loads(fr) if isinstance(fr, str) else fr


def _blank(pose, fr, cfg):
    import judge as J

    return J.frame_fails([pose], [fr], cfg["min_pixel_spread"], cfg["frame_white_limit"],
                         cfg["frame_black_limit"])


def frames(s, t, cases):
    """two frames per tree, the others hidden. each pose is captured once to stream textures in, then
    for real. a frame the blank rule fails is taken once more."""
    d = diag()
    cfg = json.loads((C.HERE.parent / "s2sue.json").read_text(encoding="utf-8"))
    folder = diag_dir() / "frames"
    lv = json.loads((diag_dir() / "level.json").read_text(encoding="utf-8"))
    placed = {p["case"]: p for p in lv["trees"]}
    out = {}
    for case in cases:
        tr = placed[case]
        C.call_engine(s, "v1_diag", "engine_show", d["level"], case, cfg["frame_cvars"])
        rows = []
        for pose in R.diag_poses(tr["centre_x_cm"], tr["centre_y_cm"], tr["height_cm"], d["frames"]):
            name = f"{case}_{pose['name']}"
            _shot(s, pose, folder / "warmup", name, cfg)
            tries = []
            for _ in range(d["frame_tries"]):
                fr = _shot(s, pose, folder, name, cfg)
                fails = _blank({"name": name}, fr, cfg)
                tries.append({"frame": fr, "fails": fails})
                if not fails:
                    break
            rows.append({"pose": pose, "tries": tries, "ok": not tries[-1]["fails"]})
            print(f"  {name}: {tries[-1]['frame'].get('path')} spread {tries[-1]['frame'].get('spread')} "
                  f"fails {tries[-1]['fails']}", flush=True)
        out[case] = rows
    C.call_engine(s, "v1_diag", "engine_show", d["level"], None, cfg["frame_cvars"])
    return out


def variety_level(s, t):
    """part 3b: /Game/Sites/_grown/variety2, part 1's two row level (v1_level.engine_build) with the set's
    trees in the grown row and the pack oaks A to D twice in the other."""
    d = diag()
    g = [_mesh(t, c) for c in d["variety_cases"]]
    p = [f"{t['oak_folder']}/{t['pack_trees'][i % len(t['pack_trees'])]}" for i in range(len(g))]
    r = C.call_engine(s, "v1_level", "engine_build", d["variety_level"], g, p, t["level_layout"],
                      d["variety_camera"], t["grown_root"])
    r["ok"] = r["read_back"] == {"grown": len(g), "pack": len(p)} and d["variety_camera"] in r["cameras"]
    return r


def variety_frames(s, t):
    """one Lit frame of each row of variety2 from one fixed pose, the other row hidden. as v1_level.frames."""
    d = diag()
    lay, fr_cfg = t["level_layout"], t["frames"]
    cfg = json.loads((C.HERE.parent / "s2sue.json").read_text(encoding="utf-8"))
    folder = diag_dir() / "frames"
    mid = (len(d["variety_cases"]) - 1) * lay["spacing_cm"] / 2
    out = {}
    # the frame cvars (as the tree frames) and the level loaded, before any row is hidden
    C.call_engine(s, "v1_diag", "engine_show", d["variety_level"], None, cfg["frame_cvars"])
    for row, y, yaw in (("grown", 0.0, 90.0), ("pack", lay["row_gap_cm"], -90.0)):
        C.call_engine(s, "v1_level", "engine_row_visible", d["variety_level"],
                      {"grown": row == "grown", "pack": row == "pack"})
        back = fr_cfg["distance_cm"] * (-1 if yaw > 0 else 1)
        pose = {"location": {"x": mid, "y": y + back, "z": fr_cfg["z_cm"]},
                "rotation": {"pitch": 0.0, "yaw": yaw, "roll": 0.0}, "fov": fr_cfg["fov"],
                "width": fr_cfg["width"], "height": fr_cfg["height"]}
        # the first capture only streams textures in. a frame the blank rule fails is taken once more
        name = f"row_{row}"
        _shot(s, pose, folder / "warmup", name, cfg)
        tries = []
        for _ in range(d["frame_tries"]):
            fr = _shot(s, pose, folder, name, cfg)
            fails = _blank({"name": name}, fr, cfg)
            tries.append({"frame": fr, "fails": fails})
            if not fails:
                break
        out[row] = {"pose": pose, "frame": tries[-1]["frame"], "tries": tries, "ok": not tries[-1]["fails"]}
    C.call_engine(s, "v1_level", "engine_row_visible", d["variety_level"], {"grown": True, "pack": True})
    return out


def _row_line(case, r):
    m = r.get("mesh") or {}
    return (f"{case}: height {m.get('height_cm')} cm, bones {m.get('bones')}, "
            f"trunk {m.get('trunk_width_cm')} cm, "
            f"export {r.get('export_sec')} s, vram {r.get('vram_peak_mb')} MB, "
            f"pack ok {r.get('pack_unchanged', 'n/a')}, dump {(r.get('dump') or {}).get('loaded_points')}, "
            f"dirty {r.get('dirty')}"
            + (f", stop {r['stop']}" if r.get("stop") else ""))


def judge(cases):
    """lane tf's judge on each case's dump, one process per case so each line is the case's own, and the
    crown width over height. returns {case: {line, exit, width_ratio}}."""
    import subprocess

    d = diag()
    j = d["judge"]
    out = {}
    for case in cases:
        dump = diag_dir() / "skeletons" / f"{case}.json"
        p = subprocess.run(j["cmd"] + [str(dump)], cwd=C.ROOT / j["cwd"], capture_output=True, text=True)
        points = json.loads(dump.read_text(encoding="utf-8"))["points"]
        w = R.crown_width_ratio(points, d["width_quantile"])
        out[case] = {"dump": str(dump), "exit": p.returncode, "line": R.judge_line(p.stdout),
                     "stderr_tail": p.stderr[-400:], "width_ratio": w}
        print(f"  {case}: width/height {w:.3f}, exit {p.returncode}, {out[case]['line']}", flush=True)
    return out


def limbs(cases):
    """part 4: the share of order 1 limbs whose chord from base to tip rises under the floor, from each case's
    dump (set3's own, else part 3b's), by lane tf's structure and chord rule. reads files only, no editor.
    returns {case: {share, limbs, dump}}."""
    import math

    import tree_form

    rt = C.tuning()["real_tree"]
    params = json.loads((C.HERE.parent / "tree_form_bands.json").read_text(encoding="utf-8"))["params"]
    out = {}
    for case in cases:
        dump = diag_dir() / "skeletons" / f"{case}.json"
        if not dump.exists():
            dump = C.out_dir() / "set2" / "skeletons" / f"{case}.json"
        s = tree_form.structure(tree_form.load_dump(dump), params)
        elev = [math.degrees(math.asin(max(-1.0, min(1.0, c[2] / float((c @ c) ** 0.5)))))
                for _, c in tree_form.major(s, rt["limb_order"])]
        out[case] = {"share": R.low_limb_share(elev, rt["low_limb_floor_deg"]), "limbs": len(elev),
                     "dump": R.rel_path(str(dump), str(C.ROOT))}
        print(f"  {case}: {len(elev)} order {rt['limb_order']} limbs, share under "
              f"{rt['low_limb_floor_deg']:.0f} degrees {out[case]['share']}", flush=True)
    return out


def table3(cases):
    """part 4's table, one row per case from its run, judge and limbs records and its newest frames."""
    d = diag()
    rt = C.tuning()["real_tree"]
    judged = json.loads((diag_dir() / "judge.json").read_text(encoding="utf-8"))
    lows = json.loads((diag_dir() / "limbs.json").read_text(encoding="utf-8"))
    frame_recs = sorted(diag_dir().glob("frames_*.json"), key=lambda p: p.stat().st_mtime)
    rows = []
    for case in cases:
        rp = diag_dir() / f"run_{case}.json"
        if not rp.exists():
            rp = C.out_dir() / "set2" / f"run_{case}.json"
        run = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else {}
        fr = []
        for p in frame_recs:
            fr = json.loads(p.read_text(encoding="utf-8")).get(case, fr)
        shots = [R.rel_path(r["tries"][-1]["frame"].get("path"), str(C.ROOT)) for r in fr
                 if r["tries"][-1]["frame"].get("path")]
        sets = {**(d["cases"].get(case) or {}).get("sets", {}), "rt": rt}
        if case not in d["cases"]:
            # a borrowed V case: its sets are part 3b's, read from the same record
            sets = {"grower": {"GrowerParams.RandomSeed": (run.get("after") or {}).get("seed")}, "rt": rt}
        ap = diag_dir() / f"assembly_{case}.txt"
        nodes = R.count_assembly_nodes(ap.read_text(encoding="utf-8")) if ap.exists() else None
        rows.append(R.set3_row(case, sets, run.get("mesh") or {}, run.get("export_sec"), judged.get(case),
                               (lows.get(case) or {}).get("share"), shots, nodes))
    head = ["Case", "Seed", "Scale_0", "Height m", "Trunk at 1.3 m cm", "Bones", "Width/height",
            "bounds W/H", "Bounds width m", "Bechtold width m", "Width ratio", "FVS height m", "Height ratio",
            "Low limb share", "Leaf density", "Judge", "Export s", "Frames"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return rows, chr(10).join(lines)


def table(cases):
    """the result table over the cases, from their run records and the newest frames record holding each.
    a part with a judge also takes judge.json: width over height and the judge's line."""
    rows = []
    d = diag()
    frame_recs = sorted(diag_dir().glob("frames_*.json"), key=lambda p: p.stat().st_mtime)
    jp = diag_dir() / "judge.json"
    judged = json.loads(jp.read_text(encoding="utf-8")) if "judge" in d and jp.exists() else {}
    for case in cases:
        rp = diag_dir() / f"run_{case}.json"
        run = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else None
        fr = None
        for p in frame_recs:
            fr = json.loads(p.read_text(encoding="utf-8")).get(case, fr)
        if "judge" in d:
            row = R.p3_row(case, run, fr, judged.get(case), str(C.ROOT))
            if PART == "set2":
                row = [row[0], *R.set_columns(d["cases"][case]["sets"]["grower"]), *row[1:]]
            rows.append(row)
        else:
            rows.append(R.result_row(case, run, fr, str(C.ROOT)))
    head = ["Case", "Height m", "Bones", "Trunk at 1.3 m cm", "Export s", "Dump", "Frames"]
    if "judge" in d:
        head = ["Case", "Height m", "Trunk at 1.3 m cm", "Bones", "Width/height", "bounds W/H", "Judge",
                "Export s", "Frames"]
        if PART == "set2":
            head = [head[0], "Seed", "Cycles", "Length m", "Apical", *head[1:]]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return rows, "\n".join(lines)


def main():
    global PART
    args = sys.argv[1:]
    if args[:1] == ["--part"]:
        PART, args = args[1], args[2:]
    verb = args[0] if args else ""
    cases = args[1:]
    t = C.tuning()
    if verb == "judge":
        # reads the dumps only, no editor. a FAIL from the judge is a finding, not a failed step
        r = judge(cases)
        # judged in batches, so the cases judged before stay in the record
        jp = diag_dir() / "judge.json"
        write("judge.json", {**(json.loads(jp.read_text(encoding="utf-8")) if jp.exists() else {}), **r})
        ok = bool(r) and all(v["line"] and v["exit"] in (0, 1) and v["width_ratio"] is not None
                             for v in r.values())
        print(f"{'PASS' if ok else 'FAIL'} v1 {PART} judge - {len(r)} cases, "
              f"{sum(v['exit'] == 0 for v in r.values())} pass the band, to {diag_dir() / 'judge.json'}")
        return 0 if ok else 1
    if verb == "limbs":
        r = limbs(cases)
        jp = diag_dir() / "limbs.json"
        write("limbs.json", {**(json.loads(jp.read_text(encoding="utf-8")) if jp.exists() else {}), **r})
        ok = bool(r) and all(v["share"] is not None for v in r.values())
        print(f"{'PASS' if ok else 'FAIL'} v1 {PART} limbs - {len(r)} cases to {jp}")
        return 0 if ok else 1
    if verb == "table":
        # reads the run and frames records only, no editor
        rows, text = table3(cases) if PART == "set3" else table(cases)
        (diag_dir() / "table.md").write_text(text + "\n", encoding="utf-8")
        print(text)
        ok = bool(rows) and all(r[1] != "none" for r in rows)
        print(f"{'PASS' if ok else 'FAIL'} v1 {PART} table - {len(rows)} rows to {diag_dir() / 'table.md'}")
        return 0 if ok else 1
    with C.session() as s:
        if verb == "fields":
            r = fields(s, t)
            write("fields.json", r)
            g, p = r["grower"], r["preset"]
            ok = bool(g["paths"]) and bool(p["paths"])
            note = (f"grower {r['grower_node']} {len(g['paths'])} paths, preset {len(p['paths'])} paths, "
                    f"{len(r['grower_vs_preset'])} grower fields differ from the preset, "
                    f"scales {[v['scale'] for v in r['scales'].values()]}")
        elif verb == "make":
            r = {c: make(s, t, c) for c in cases}
            write(f"make_{'_'.join(cases)}.json", r)
            ok = bool(r) and all(v["ok"] for v in r.values())
            note = "; ".join(f"{c}: chain {v['chain'][:6]}, sets {v['sets']}" for c, v in r.items())
        elif verb == "run":
            r = {}
            for c in cases:
                r[c] = run(s, t, c)
                print("  " + _row_line(c, r[c]), flush=True)
                if r[c].get("stop"):
                    break
            ok = len(r) == len(cases) and not any(v.get("stop") for v in r.values())
            note = "; ".join(_row_line(c, v) for c, v in r.items())
        elif verb == "level":
            r = level(s, t, cases)
            write("level.json", r)
            ok = r["read_back"] == {c: 1 for c in cases} and diag()["camera_label"] in r["cameras"]
            note = f"read back {r['read_back']}, cameras {r['cameras']}"
        elif verb == "leaf":
            r = C.call_engine(s, "v1_diag", "engine_leaf", _mesh(t, cases[0]), 40,
                              str(diag_dir() / f"assembly_{cases[0]}.txt"))
            write(f"leaf_{cases[0]}.json", r)
            ok = bool(r.get("parts", {}).get("count") or r.get("nodes", {}).get("count"))
            note = (f"{cases[0]}: parts {r.get('parts', {}).get('count')}, "
                    f"nodes {r.get('nodes', {}).get('count')}")
        elif verb == "variety":
            r = variety_level(s, t)
            write("variety.json", r)
            ok = r["ok"]
            note = f"read back {r['read_back']}, cameras {r['cameras']}"
        elif verb == "rowframes":
            r = variety_frames(s, t)
            write("rowframes.json", r)
            ok = all(v["ok"] for v in r.values())
            note = f"{[(v['frame'].get('path'), len(v['tries'])) for v in r.values()]}"
        elif verb == "frames":
            r = frames(s, t, cases)
            write(f"frames_{'_'.join(cases)}.json", r)
            ok = all(row["ok"] for rows in r.values() for row in rows)
            note = ", ".join(f"{row['tries'][-1]['frame'].get('path')} ({len(row['tries'])} tries)"
                             for rows in r.values() for row in rows)
        else:
            print(__doc__)
            return 2
    print(f"{'PASS' if ok else 'FAIL'} v1 {PART} {verb} - {note}"[:3000])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
