"""x10 step 5: which actors run a PCG graph in a level, with what overrides and what feeds them. read only.

env X10_OUT is the output folder, X10_LEVEL the level asset path. writes usage_<level>.json. never saves.
"""
import json
import os
import sys
import time

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x10_walk as w  # noqa: E402

T = w.TUNING
level = os.environ["X10_LEVEL"]
out = os.environ["X10_OUT"]
os.makedirs(out, exist_ok=True)
t0 = time.monotonic()

ok = unreal.EditorLoadingAndSavingUtils.load_map(level)
if not ok:
    raise RuntimeError(f"could not load level {level}")
unreal.log(f"x10 usage: level loaded in {time.monotonic() - t0:.0f}s")
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()

GETTERS = ("get_double_parameter", "get_float_parameter", "get_int32_parameter", "get_bool_parameter",
           "get_vector_parameter", "get_string_parameter", "get_name_parameter", "get_object_parameter")


def param_overrides(gi, names):
    """the graph instance's overridden parameters: name -> value (first getter that answers)."""
    helpers = unreal.PCGGraphParametersHelpers
    found = {}
    for n in names:
        try:
            if not helpers.is_overridden(gi, n):
                continue
        except Exception:  # noqa: BLE001
            continue
        for g in GETTERS:
            try:
                val, ok_ = getattr(helpers, g)(gi, n), True
            except Exception:  # noqa: BLE001
                continue
            found[n] = w.to_plain(val, 1) if ok_ else None
            break
        else:
            found[n] = "overridden, value type not read"
    return found


rows, graphs_seen = [], {}
for a in actors:
    comps = a.get_components_by_class(unreal.PCGComponent)
    if not comps:
        continue
    loc, scale = a.get_actor_location(), a.get_actor_scale3d()
    row = {"actor": a.get_actor_label(), "class": a.get_class().get_name(),
           "location": [loc.x, loc.y, loc.z], "scale": [scale.x, scale.y, scale.z],
           "tags": [str(t) for t in a.tags], "components": []}
    try:
        origin, extent = a.get_actor_bounds(False)
        row["extent_cm"] = [extent.x, extent.y, extent.z]
    except Exception:  # noqa: BLE001
        pass
    for c in comps:
        gi = c.graph_instance
        g = gi.graph if gi else None
        gp = w.path_of(g) if g else None
        if gp and gp not in graphs_seen:
            sch = json.loads(w.tool("GetGraphSchema", g).graph_params_schema or "{}")
            graphs_seen[gp] = list(sch.keys())
        row["components"].append({
            "name": c.get_name(), "graph": gp,
            "generation_trigger": str(c.generation_trigger), "input_type": str(c.input_type),
            "partitioned": bool(c.is_component_partitioned), "seed": c.seed,
            "generated": bool(c.generated),
            "generation_radii": w.to_plain(c.generation_radii, 2),
            "override_generation_radii": bool(c.override_generation_radii),
            "overrides": param_overrides(gi, graphs_seen.get(gp, [])) if gi else {}})
    rows.append(row)

pcg_free = [a for a in actors if not a.get_components_by_class(unreal.PCGComponent)]
others = [{"actor": a.get_actor_label(), "class": a.get_class().get_name(),
           "tags": [str(t) for t in a.tags]} for a in pcg_free]
ism = {}
for a in actors:
    for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        m = c.static_mesh
        key = w.path_of(m) if m else "none"
        ism[key] = ism.get(key, 0) + c.get_instance_count()
name = level.rsplit("/", 1)[-1].split(".")[0]
total = len(actors)
with open(os.path.join(out, f"usage_{name}.json"), "w", encoding="utf-8") as f:
    json.dump({"level": level, "actors_total": total, "actors_with_pcg": len(rows),
               "landscapes": [a.get_actor_label() for a in actors if isinstance(a, unreal.Landscape)],
               "instances_by_mesh": dict(sorted(ism.items(), key=lambda kv: -kv[1])),
               "instance_total": sum(ism.values()), "other_actors": others[:200],
               "rows": rows}, f, indent=1, default=str)
w.sentinel({"note": f"{level}: {len(rows)} actors with PCG of {total}, loaded+read in "
            f"{time.monotonic() - t0:.0f}s"})
