#!/usr/bin/env python3
"""v1 steps 2 to 4: a script sets a PVE grower's seed, height and girth, then grows the oak set.

python tools/site2sim-ue/v1/v1_grow.py copy|proof|grow, with an editor the kit started.
- copy: copy the pack's PVE asset to /Game/Sites/_grown, say whether it holds a Grower node, and read its
  parameters back through ToolsetLibrary.
- every export runs with save off. the pack's twig meshes are 2 s newer than their Nanite part meshes, so an
  export rebuilds those parts in memory next to them, inside the pack. the export's own save would save them.
- proof: one setting at a time from the graph's own values (seed, PlantTargetLength, IncrementalRadius),
  each run and exported with save off, measured and compared.
- grow: the set from the proof's two calibration lines, each tree saved into /Game/Sites/_grown/english_oak
  by saving only our own dirty packages there.
every export is followed by the pack's hash check. writes .runs/v1/<verb>.json, prints one PASS or FAIL line.
"""
import json
import sys
import time

import v1common as C
import v1rules as R

GROWER_CLASS = "PVGrowerSettings"
KEYS = {"seed": "GrowerParams.RandomSeed", "cycles": "GrowerParams.GrowthCycles",
        "length": "GrowerParams.TrunkGrowth.PlantTargetLength",
        "radius": "GrowerParams.TrunkGrowth.IncrementalRadius"}
PACK_PREFIX = "/Game/Megaplant_Library/"

# engine side, runs inside the editor


def _pve():
    import unreal

    return unreal.get_editor_subsystem(unreal.ProceduralVegetationEditorSubsystem)


def _x4():
    # x4's export helpers: the waiter, the export settings and the mesh facts. v1common put x4 on the path
    import x4_6_export

    return x4_6_export


def _graph(path):
    import unreal

    return _pve().get_graph(unreal.load_asset(path))


def _growers(graph):
    out = []
    for n in graph.get_editor_property("nodes"):
        s = n.get_settings()
        if s is not None and s.get_class().get_name() == GROWER_CLASS:
            out.append(n)
    return out


def _props(settings, names):
    import unreal

    return json.loads(unreal.ToolsetLibrary.get_object_properties(settings, [unreal.Name(n) for n in names]))


def _pick(d, dotted):
    # the reader writes lowerCamel keys, the setter takes the C++ names, so match without case
    for part in dotted.split("."):
        if not isinstance(d, dict):
            return None
        d = next((v for k, v in d.items() if k.lower() == part.lower()), None)
    return d


def _grower_values(gs):
    p = _props(gs, ["GrowerParams", "Preset"])
    return {k: _pick(p, v) for k, v in KEYS.items()} | {"preset": p.get("Preset")}


def _upstream(graph):
    """{node: [nodes feeding it]} by name, and each node's settings class."""
    links, kinds = {}, {}
    for n in graph.get_editor_property("nodes"):
        s = n.get_settings()
        kinds[n.get_name()] = s.get_class().get_name() if s else None
        feeds = []
        for pin in n.get_editor_property("input_pins"):
            for e in pin.get_editor_property("edges"):
                feeds.append(e.get_editor_property("input_pin").get_editor_property("node").get_name())
        links[n.get_name()] = feeds
    return links, kinds


def engine_wiring(graph_path):
    """what feeds the export node the export settings name, all the way up."""
    graph = _graph(graph_path)
    links, kinds = _upstream(graph)
    export = _pve().get_export_settings(graph)[0].node_name
    seen, todo = [], [str(export)]
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.append(n)
        todo.extend(links.get(n, []))
    return {"export_node": str(export), "upstream": [(n, kinds.get(n)) for n in seen],
            "grower_upstream": any(kinds.get(n) == GROWER_CLASS for n in seen),
            "feeds": {n: links[n] for n in seen}}


def _label(pin):
    return pin.get_editor_property("properties").get_editor_property("label")


def engine_rewire(graph_path, loader_class, reroute_name):
    """the pack's graph exports a tree from stored growth data (a loader node); its Grower feeds nothing that
    is exported. this moves reroute_name's input from the loader to the Grower's Out pin, so the export
    chain grows the tree from the Grower's settings."""
    import unreal

    graph = _graph(graph_path)
    nodes = {n.get_name(): n for n in graph.get_editor_property("nodes")}
    reroute = nodes[reroute_name]
    grower = _growers(graph)[0]
    in_pin = reroute.get_editor_property("input_pins")[0]
    edges = list(in_pin.get_editor_property("edges"))
    before = [e.get_editor_property("input_pin").get_editor_property("node").get_name() for e in edges]
    for e in edges:
        up_pin = e.get_editor_property("input_pin")
        up = up_pin.get_editor_property("node")
        if up.get_settings().get_class().get_name() == loader_class:
            graph.remove_edge(up, _label(up_pin), reroute, _label(in_pin))
    out_pin = grower.get_editor_property("output_pins")[0]
    if grower.get_name() not in before:
        graph.add_edge(grower, _label(out_pin), reroute, _label(in_pin))
    unreal.EditorAssetLibrary.save_loaded_asset(graph.get_outer(), False)
    after = [e.get_editor_property("input_pin").get_editor_property("node").get_name()
             for e in reroute.get_editor_property("input_pins")[0].get_editor_property("edges")]
    return {"before": before, "after": after, "grower": grower.get_name(), "pin": str(_label(out_pin)),
            **engine_wiring(graph_path)}


def engine_copy(src_path, folder, graph_name):
    import unreal

    pve = _pve()
    path = f"{folder}/{graph_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        graph = _graph(path)
    else:
        graph = pve.create_graph(graph_name, folder, unreal.load_asset(src_path))
        if graph is None:
            raise RuntimeError("create_graph returned None")
        # the graph lives inside the PVE asset, so the asset is what gets saved
        unreal.EditorAssetLibrary.save_loaded_asset(graph.get_outer(), False)
    growers = _growers(graph)
    nodes = [{"name": n.get_name(),
              "settings": n.get_settings().get_class().get_name() if n.get_settings() else None}
             for n in graph.get_editor_property("nodes")]
    out = {"graph": graph.get_path_name(), "asset": path, "nodes": nodes,
           "growers": [g.get_name() for g in growers]}
    if growers:
        gs = growers[0].get_settings()
        out["grower_values"] = _grower_values(gs)
        out["grower_names"] = [str(n) for n in unreal.ToolsetLibrary.list_object_property_names(
            gs, False, "GrowerParams", "Seed|Cycles|TargetLength|IncrementalRadius", 0)]
    return out


def _trunk_points(mesh):
    import unreal

    dm = unreal.DynamicMesh()
    r = unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(
        mesh, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    outcome = str(r[1]) if isinstance(r, tuple) and len(r) > 1 else str(r)
    # python hands the out params back in a tuple with the return value
    q = unreal.GeometryScript_MeshQueries.get_all_vertex_positions(dm, True)
    parts = q if isinstance(q, tuple) else (q,)
    plist = next(x for x in parts if isinstance(x, unreal.GeometryScriptVectorList))
    arr = unreal.GeometryScript_List.convert_vector_list_to_array(plist)
    return [(v.x, v.y, v.z) for v in arr], outcome


def _measure(mesh_path, breast_cm, half_cm):
    import unreal

    facts = _x4()._mesh_facts(mesh_path)
    m = unreal.load_asset(mesh_path)
    if m is None:
        return facts
    try:
        pts, outcome = _trunk_points(m)
        facts["trunk_width_cm"] = R.trunk_width_cm(pts, breast_cm, half_cm)
        facts["points"] = len(pts)
        facts["points_outcome"] = outcome
        zs = [p[2] for p in pts]
        facts["base_z_cm"] = round(min(zs), 1) if zs else None
    except Exception as e:
        facts["trunk_width_cm"] = None
        facts["trunk_error"] = f"{type(e).__name__}: {e}"[:400]
    b = m.get_bounds()
    facts["bounds_min_z_cm"] = round(b.origin.z - b.box_extent.z, 1)
    facts["width_x_cm"] = round(b.box_extent.x * 2, 1)
    facts["width_y_cm"] = round(b.box_extent.y * 2, 1)
    return facts


def _export_value(v):
    try:
        nodes = [{"node": n.node_name, "status": n.status, "message": n.message,
                  "created": [str(a) for a in n.created_assets], "warnings": [str(w) for w in n.warnings]}
                 for n in v.nodes]
        return {"succeeded": bool(v.succeeded), "nodes": nodes, "warnings": [str(w) for w in v.warnings]}
    except Exception as e:
        return {"unread": f"{type(e).__name__}: {e}", "text": str(v)[:2000]}


def _dirty_under(prefix):
    import unreal

    pkgs = unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()
    return sorted(str(p.get_name()) for p in pkgs if str(p.get_name()).startswith(prefix))


async def engine_case(graph_path, values, folder, mesh_name, wind_path, limits, save_root, breast_cm,
                      half_cm):
    """set the grower's values, run, export one skeletal mesh and measure it."""
    import unreal

    x4 = _x4()
    graph = _graph(graph_path)
    gs = _growers(graph)[0].get_settings()
    before = _grower_values(gs)
    set_ok = bool(unreal.ToolsetLibrary.set_object_properties(gs, json.dumps(values))) if values else True
    after = _grower_values(gs)
    pve = _pve()
    ex = await x4._wait(pve.execute_graph(graph), limits["execute_sec"], "execute_graph")
    node, cfg = x4._settings(graph, folder, mesh_name, wind_path)
    t = time.perf_counter()
    # never the export's own save: it also saves rebuilt foliage parts inside the pack
    res = pve.export_with_settings(graph, node, cfg, False, True)
    out = await x4._wait(res, limits["export_sec"], "export")
    export_sec = round(time.perf_counter() - t, 1)
    value = _export_value(res.value) if res.is_complete else None
    saved = []
    if save_root:
        # only our own packages are saved. parts the export rebuilt in the pack stay unsaved in memory, and
        # the saved mesh points at the pack's parts on disk, which come from the same foliage meshes
        for p in _dirty_under(save_root):
            unreal.EditorAssetLibrary.save_asset(p, True)
            saved.append(p)
    return {"values": values, "set_ok": set_ok, "before": before, "after": after, "execute": ex,
            "export_error": out["error"], "export_sec": export_sec, "export": value, "saved": saved,
            "dirty_in_pack": _dirty_under(PACK_PREFIX),
            "mesh": _measure(f"{folder}/{mesh_name}", breast_cm, half_cm)}


# host side


def _paths(t):
    graph = f"{t['grown_root']}/PVE_v1_oak"
    return graph, f"{t['oak_folder']}/{t['pve_asset']}", f"{t['oak_folder']}/{t['wind_settings']}"


def run_case(s, t, values, folder, name, save):
    """one engine case with video memory sampled, then the pack's hashes."""
    graph, _, wind = _paths(t)
    p = t["proof"]
    with C.VramSampler() as vs:
        r = C.call_engine(s, "v1_grow", "engine_case", graph, values, folder, name, wind, t["limits"],
                          t["grown_root"] if save else None,
                          p["breast_height_m"] * 100.0, p["slice_half_cm"])
    r["vram_peak_mb"] = vs.peak
    ok, diff = C.pack_unchanged()
    r["pack_unchanged"] = ok
    r["pack_diff"] = diff
    m = r["mesh"]
    print(f"  {name}: set {r['set_ok']} {r['after']}, export {r['export_sec']} s err {r['export_error']!r}, "
          f"height {m.get('height_cm')} cm, trunk {m.get('trunk_width_cm')} cm, bones {m.get('bones')}, "
          f"verts {m.get('verts_lod0')}, parts {m.get('nanite_assembly_parts')}, vram {vs.peak} MB, "
          f"pack ok {ok}, pack dirty {r['dirty_in_pack']}", flush=True)
    return r


def stop_reasons(r, t):
    why = []
    if not r["pack_unchanged"]:
        why.append(f"pack changed: {r['pack_diff'][:5]}")
    if r["export_sec"] > t["limits"]["export_sec"]:
        why.append(f"export took {r['export_sec']} s")
    if (r["vram_peak_mb"] or 0) > t["vram_stop_mb"]:
        why.append(f"video memory {r['vram_peak_mb']} MB")
    return why


def proof(s, t):
    p = t["proof"]
    folder = t["proof_folder"]
    base = C.call_engine(s, "v1_grow", "engine_copy", _paths(t)[1], t["grown_root"],
                         "PVE_v1_oak")["grower_values"]
    cases = [("seed_a", {KEYS["seed"]: p["seeds"][0]}), ("seed_b", {KEYS["seed"]: p["seeds"][1]}),
             ("length_a", {KEYS["seed"]: p["seeds"][0], KEYS["length"]: p["length_m"][0]}),
             ("length_b", {KEYS["length"]: p["length_m"][1]}),
             ("radius_a", {KEYS["length"]: base["length"], KEYS["radius"]: p["radius_m"][0]}),
             ("radius_b", {KEYS["radius"]: p["radius_m"][1]})]
    out = {"base": base, "cases": {}}
    for name, values in cases:
        r = run_case(s, t, values, folder, f"v1_proof_{name}", False)
        out["cases"][name] = r
        why = stop_reasons(r, t)
        if why:
            out["stop"] = why
            break
    # put the graph back to its own values for the grow step
    own = {KEYS[k]: base[k] for k in ("seed", "length", "radius")}
    C.call_engine(s, "v1_grow", "engine_set", _paths(t)[0], own)
    return out


def engine_saved(mesh_path, breast_cm, half_cm):
    """the facts of a tree an earlier grow run saved, or None when it is not on disk."""
    import unreal

    if not unreal.EditorAssetLibrary.does_asset_exist(mesh_path):
        return None
    return _measure(mesh_path, breast_cm, half_cm)


def engine_set(graph_path, values):
    import unreal

    gs = _growers(_graph(graph_path))[0].get_settings()
    return {"ok": bool(unreal.ToolsetLibrary.set_object_properties(gs, json.dumps(values))),
            "after": _grower_values(gs)}


def judge_proof(out):
    c = out["cases"]

    def m(name, key):
        return (c.get(name) or {}).get("mesh", {}).get(key)

    seed = [m("seed_a", k) != m("seed_b", k) for k in ("bones", "verts_lod0", "height_cm", "width_x_cm")]
    lines = {
        "seed": {"differs": any(seed) if "seed_b" in c else None,
                 "a": [m("seed_a", k) for k in ("bones", "verts_lod0", "height_cm", "width_x_cm")],
                 "b": [m("seed_b", k) for k in ("bones", "verts_lod0", "height_cm", "width_x_cm")]},
        "length": {"a_cm": m("length_a", "height_cm"), "b_cm": m("length_b", "height_cm")},
        "radius": {"a_cm": m("radius_a", "trunk_width_cm"), "b_cm": m("radius_b", "trunk_width_cm")},
    }
    la, lb = lines["length"]["a_cm"], lines["length"]["b_cm"]
    lines["length"]["differs"] = None if la is None or lb is None else lb > la
    ra, rb = lines["radius"]["a_cm"], lines["radius"]["b_cm"]
    lines["radius"]["differs"] = None if ra is None or rb is None else rb > ra
    return lines


def grow(s, t, proof_out):
    p, g = t["proof"], t["grown"]
    c = proof_out["cases"]
    height_line = R.line_through(p["length_m"][0], c["length_a"]["mesh"]["height_cm"] / 100.0,
                                 p["length_m"][1], c["length_b"]["mesh"]["height_cm"] / 100.0)
    width_line = R.line_through(p["radius_m"][0], c["radius_a"]["mesh"]["trunk_width_cm"],
                                p["radius_m"][1], c["radius_b"]["mesh"]["trunk_width_cm"])
    rows = R.plan(g, t["fvs"], height_line, width_line, g["limits"])
    out = {"height_line": height_line, "width_line": width_line, "plan": rows, "trees": []}
    for row in rows:
        # a tree an earlier run saved is measured, not grown again
        mesh = C.call_engine(s, "v1_grow", "engine_saved", f"{t['set_folder']}/{row['name']}",
                             p["breast_height_m"] * 100.0, p["slice_half_cm"])
        if mesh:
            ok, diff = C.pack_unchanged()
            out["trees"].append({**row, "resumed": True, "pack_unchanged": ok, "mesh": mesh})
            print(f"  {row['name']}: saved earlier, height {mesh.get('height_cm')} cm, "
                  f"trunk {mesh.get('trunk_width_cm')} cm", flush=True)
            continue
        values = {KEYS["seed"]: row["seed"], KEYS["length"]: row["plant_target_length_m"],
                  KEYS["radius"]: row["incremental_radius_m"]}
        r = run_case(s, t, values, t["set_folder"], row["name"], True)
        out["trees"].append({**row, **{k: r[k] for k in ("set_ok", "after", "export_sec", "export_error",
                                                         "vram_peak_mb", "pack_unchanged", "dirty_in_pack",
                                                         "saved")},
                             "mesh": r["mesh"]})
        why = stop_reasons(r, t)
        if why:
            out["stop"] = why
            break
    return out


def main():
    verb = sys.argv[1] if len(sys.argv) > 1 else ""
    t = C.tuning()
    graph, src, _ = _paths(t)
    with C.session() as s:
        if verb == "copy":
            r = C.call_engine(s, "v1_grow", "engine_copy", src, t["grown_root"], "PVE_v1_oak")
            ok = bool(r["growers"])
            note = f"growers {r['growers']}, values {r.get('grower_values')}"
        elif verb == "rewire":
            r = C.call_engine(s, "v1_grow", "engine_rewire", graph, t["loader_class"], t["reroute_node"])
            ok = r["grower_upstream"] and r["after"] == [r["grower"]]
            note = (f"reroute input {r['before']} to {r['after']}, "
                    f"grower upstream of export {r['grower_upstream']}")
        elif verb == "wiring":
            r = C.call_engine(s, "v1_grow", "engine_wiring", graph)
            ok = r["grower_upstream"]
            note = (f"export node {r['export_node']}, grower upstream {r['grower_upstream']}, "
                    f"chain {r['upstream']}")
        elif verb == "proof":
            r = proof(s, t)
            r["lines"] = judge_proof(r)
            L = r["lines"]
            ok = "stop" not in r and all(L[k]["differs"] for k in ("seed", "length", "radius"))
            note = (f"seed differs {L['seed']['differs']} ({L['seed']['a']} vs {L['seed']['b']}), "
                    f"length 8 vs 22 m gives {L['length']['a_cm']} vs {L['length']['b_cm']} cm, "
                    f"radius 0.0033 vs 0.0055 gives trunk {L['radius']['a_cm']} vs {L['radius']['b_cm']} cm"
                    + (f", stop: {r['stop']}" if "stop" in r else ""))
        elif verb == "grow":
            pr = json.loads((C.out_dir() / "proof.json").read_text(encoding="utf-8"))
            r = grow(s, t, pr)
            ms = [tr["mesh"] for tr in r["trees"]]
            hs = [m.get("height_cm") or 0 for m in ms]
            ws = [m.get("trunk_width_cm") or 0 for m in ms]
            ok = ("stop" not in r and len(ms) == t["grown"]["count"] and all(m.get("loaded") for m in ms)
                  and all(tr["pack_unchanged"] for tr in r["trees"]))
            note = (f"{len(ms)} trees, height {min(hs) / 100:.2f} to {max(hs) / 100:.2f} m, "
                    f"trunk {min(ws):.1f} to {max(ws):.1f} cm"
                    + (f", stop: {r['stop']}" if "stop" in r else ""))
        else:
            print(__doc__)
            return 2
    C.write_json(f"{verb}.json", r)
    print(f"{'PASS' if ok else 'FAIL'} v1 grow {verb} - {note}"[:2000])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
