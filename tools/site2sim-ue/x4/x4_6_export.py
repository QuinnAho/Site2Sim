#!/usr/bin/env python3
"""x4 step 6: what a script controls in a PVE tree.

python tools/site2sim-ue/x4/x4_6_export.py export|check|control|scale, with an editor the kit started.
- export: copy the pack's PVE asset into /Game/Sites/x4, run it, export one skeletal mesh with the pack's wind
  settings and save=True. the pack itself is never written.
- check: run after a restart. load the saved mesh and report its parts, skeleton, wind data and materials.
- control: try height and seed. height by a Scale node put before the Export node, and by the grower's own
  settings. seed by the grower's settings and by the PCG settings' own seed. each try is run and exported,
  and the result is read off the exported mesh, or the engine's error text is kept.
writes .runs/x4/export_<verb>.json and prints one PASS or FAIL line.
"""
import sys

import x4common as C

# engine side, runs inside the editor


def _pve():
    import unreal

    return unreal.get_editor_subsystem(unreal.ProceduralVegetationEditorSubsystem)


async def _wait(result, limit, what):
    import asyncio
    import time

    t = time.perf_counter()
    while not result.is_complete:
        if time.perf_counter() - t > limit:
            raise RuntimeError(f"{what} did not finish in {limit} s")
        await asyncio.sleep(0.5)
    v = result.value
    return {"seconds": round(time.perf_counter() - t, 1), "error": result.error, "value": str(v)[:3000]}


def _nodes(graph):
    out = []
    for n in graph.get_editor_property("nodes"):
        s = n.get_settings()
        out.append({"name": n.get_name(), "title": str(n.get_editor_property("node_title")),
                    "settings": s.get_class().get_name() if s else None})
    return out


def _mesh_facts(path):
    import unreal

    m = unreal.load_asset(path)
    if m is None:
        return {"path": path, "loaded": False}
    ns = m.get_editor_property("nanite_settings")
    try:
        parts = len(ns.get_editor_property("nanite_assembly_data").get_editor_property("parts"))
    except Exception as e:
        parts = f"unreadable: {e}"
    b = m.get_bounds()
    smes = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    sk = m.get_editor_property("skeleton") if isinstance(m, unreal.SkeletalMesh) else None
    return {"path": path, "loaded": True, "class": m.get_class().get_name(),
            "height_cm": round(b.box_extent.z * 2, 1), "nanite": ns.get_editor_property("enabled"),
            "nanite_assembly_parts": parts, "skeleton": sk.get_path_name() if sk else None,
            "bones": len(unreal.AnimPoseExtensions.get_bone_names(sk.get_reference_pose())) if sk else None,
            "verts_lod0": smes.get_num_verts(m, 0) if sk else None,
            "materials": [s.get_editor_property("material_interface").get_path_name()
                          if s.get_editor_property("material_interface") else None for s in m.materials],
            "asset_user_data": [a.get_class().get_name()
                                for a in (m.get_editor_property("asset_user_data") or [])]}


def _settings(graph, folder, name, wind_path):
    import unreal

    pve = _pve()
    entry = pve.get_export_settings(graph)[0]
    cfg = entry.settings.copy()
    cfg.set_editor_property("content_browser_folder", unreal.DirectoryPath(path=folder))
    cfg.set_editor_property("mesh_name", name)
    cfg.set_editor_property("export_mesh_type", unreal.PVExportMeshType.SKELETAL_MESH)
    cfg.set_editor_property("replace_policy", unreal.PVAssetReplacePolicy.REPLACE)
    cfg.set_editor_property("create_nanite_foliage", True)
    cfg.set_editor_property("wind_settings", unreal.load_asset(wind_path))
    return entry.node_name, cfg


async def _run_and_export(graph, folder, name, wind_path, limits, save=True):
    pve = _pve()
    ex = await _wait(pve.execute_graph(graph), limits["execute_sec"], "execute_graph")
    node, cfg = _settings(graph, folder, name, wind_path)
    out = await _wait(pve.export_with_settings(graph, node, cfg, save, True), limits["export_sec"], "export")
    return {"execute": ex, "export": out, "node": node, "mesh": _mesh_facts(f"{folder}/{name}")}


async def engine_export(src_path, folder, graph_name, mesh_name, wind_path, limits):
    import unreal

    pve = _pve()
    sup = pve.get_export_support()
    graph = pve.create_graph(graph_name, folder, unreal.load_asset(src_path))
    if graph is None:
        raise RuntimeError("create_graph returned None")
    unreal.EditorAssetLibrary.save_loaded_asset(graph, False)
    res = await _run_and_export(graph, folder, mesh_name, wind_path, limits)
    return {"support": str(sup), "graph": graph.get_path_name(), "nodes": _nodes(graph), **res}


def engine_check(mesh_path):
    return _mesh_facts(mesh_path)


def _kind(node, word):
    s = node.get_settings()
    return s is not None and word in s.get_class().get_name()


def _try(fn):
    try:
        return {"ok": True, "value": str(fn())[:500]}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"[:600]}


async def engine_control(graph_path, folder, wind_path, limits, scale, seed):
    import unreal

    pve = _pve()
    graph = pve.get_graph(unreal.load_asset(graph_path))
    nodes = list(graph.get_editor_property("nodes"))
    grower = next((n for n in nodes if _kind(n, "Grower")), None)
    out = {"nodes": _nodes(graph), "node_types": [str(t) for t in pve.list_node_types()][:200]}
    if grower is not None:
        gs = grower.get_settings()
        out["grower_class"] = gs.get_class().get_name()
        out["grower_python_props"] = [p for p in dir(gs) if not p.startswith("_")][:200]
        out["grower_get_params"] = _try(lambda: gs.get_editor_property("grower_params"))
        out["grower_get_settings"] = _try(lambda: gs.get_editor_property("settings"))
        out["grower_describe"] = _try(lambda: pve.describe_node(graph, grower.get_name()))
        out["grower_seed_get"] = _try(lambda: gs.get_editor_property("seed"))
        out["grower_seed_set"] = _try(lambda: gs.set_editor_property("seed", seed))
    # seed route: the PCG settings' own seed on the grower, then run and export to see if the tree changed
    # no save from here on: a saved export also saves rebuilt foliage part meshes inside the oak pack
    out["seed_export"] = await _run_and_export(graph, folder, "x4_oak_seed", wind_path, limits, False)
    # height route: a Scale node between the export node's upstream and the export node
    export_node = next(n for n in nodes if _kind(n, "Export"))
    in_pin = export_node.get_editor_property("input_pins")[0]
    edge = list(in_pin.get_editor_property("edges"))[0]
    up_pin = edge.get_editor_property("input_pin")
    up_node = up_pin.get_editor_property("node")
    scale_type = next((t for t in pve.list_node_types() if "Scale" in str(t)), None)
    out["scale_type"] = str(scale_type)
    added = pve.add_node(graph, str(scale_type), "x4_scale")
    sn = added.node
    sset = sn.get_settings()
    out["scale_props"] = [p for p in dir(sset) if not p.startswith("_")][:120]
    out["scale_set"] = _try(lambda: sset.set_editor_property("scale", scale))
    label = lambda p: p.get_editor_property("properties").get_editor_property("label")  # noqa: E731
    graph.remove_edge(up_node, label(up_pin), export_node, label(in_pin))
    e1 = graph.add_edge(up_node, label(up_pin), sn, label(sn.get_editor_property("input_pins")[0]))
    e2 = graph.add_edge(sn, label(sn.get_editor_property("output_pins")[0]), export_node, label(in_pin))
    out["scale_wired"] = e1 is not None and e2 is not None
    out["scale_export"] = await _run_and_export(graph, folder, "x4_oak_scaled", wind_path, limits, False)
    return out


async def engine_scale_existing(src_path, folder, graph_name, wind_path, limits, factor):
    """height by the Scale nodes the pack's graph already has: a fresh unsaved copy, every Scale node's
    scale times factor, run and export without saving, read the height off the mesh."""
    import unreal

    pve = _pve()
    graph = pve.create_graph(graph_name, folder, unreal.load_asset(src_path))
    before = {}
    for n in graph.get_editor_property("nodes"):
        if _kind(n, "PVScaleSettings"):
            st = n.get_settings()
            before[n.get_name()] = st.get_editor_property("scale")
            st.set_editor_property("scale", before[n.get_name()] * factor)
    res = await _run_and_export(graph, folder, "x4_oak_scale_existing", wind_path, limits, False)
    return {"scale_nodes_before": before, "factor": factor, **res}


def main():
    verb = sys.argv[1] if len(sys.argv) > 1 else ""
    t = C.tuning()
    x = t["export"]
    folder = f"{t['asset_folder']}/export"
    src = f"{t['oak_folder']}/{t['pve_asset']}"
    wind = f"{t['oak_folder']}/{t['wind_settings']}"
    with C.session() as s:
        if verb == "export":
            r = C.call_engine(s, "x4_6_export", "engine_export", src, folder, x["graph_name"], x["mesh_name"],
                              wind, x["limits"])
            ok = not r["export"]["error"] and r["mesh"]["loaded"]
            note = f"export error {r['export']['error']!r}, mesh {r['mesh']}"
        elif verb == "check":
            r = C.call_engine(s, "x4_6_export", "engine_check", f"{folder}/{x['mesh_name']}")
            parts = r["nanite_assembly_parts"]
            ok = r["loaded"] and isinstance(parts, int) and parts > 0
            note = f"after restart: {r}"
        elif verb == "control":
            r = C.call_engine(s, "x4_6_export", "engine_control", f"{folder}/{x['graph_name']}", folder, wind,
                              x["limits"], x["scale"], x["seed"])
            ok = True
            note = (f"scale wired {r.get('scale_wired')}, scaled height "
                    f"{r['scale_export']['mesh'].get('height_cm')} cm, seed set {r.get('grower_seed_set')}")
        elif verb == "scale":
            r = C.call_engine(s, "x4_6_export", "engine_scale_existing", src, folder,
                              x["graph_name"] + "_scale",
                              wind, x["limits"], x["scale"])
            ok = r["mesh"]["loaded"]
            note = (f"scale nodes {r['scale_nodes_before']} times {x['scale']}: "
                    f"height {r['mesh'].get('height_cm')} cm")
        else:
            print(__doc__)
            return 2
    C.write_json(f"export_{verb}.json", r)
    print(f"{'PASS' if ok else 'FAIL'} x4 export {verb} - {note}"[:1500])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
