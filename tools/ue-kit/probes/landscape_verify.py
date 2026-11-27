"""x3 verify probe, runs inside unreal in a fresh process: load the saved level and check the landscape kept.

env: UEKIT_FIXTURE and UEKIT_LEVEL as for landscape_build.py.
checks, as metrics: stored heights, both masks, the merged read and the collision height by a trace.
the run fails when any check fails. the sentinel is written first, so the numbers survive a fail.
"""

import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from landscape_common import (  # noqa: E402
    Timer,
    best_order,
    engine_xy_cm,
    height_errors_cm,
    load_fixture,
    weight_error,
    write_sentinel,
)

EDIT_LAYER = "Layer"
MERGED = ""  # empty edit layer name reads the merged result
TRACE_POINTS = ("nw", "ne", "sw", "se", "c")  # 4 of 5 sit off the centre height, so flat ground fails
TRACE_INSET_CM = 10  # edge vertices sit on the landscape's border, so step in toward the centre
TRACE_SPAN_CM = 100_000
COLLISION_TOL_M = 0.5
MASK_TOL = 1.5 / 255


def find_landscape(les):
    found = les.get_landscapes()
    if not found:
        raise RuntimeError("no landscape in the loaded level")
    return found[0]


def read_stored(les, landscape, fx, out, t):
    """stored heights; loads every world partition actor first if a proxy is still unloaded."""
    try:
        return t("get_heightmap_data:stored", les.get_heightmap_data, landscape, EDIT_LAYER)
    except Exception as ex:
        out["first_stored_read_error"] = str(ex)[:300]
    guids = [d.get_editor_property("guid") for d in unreal.WorldPartitionBlueprintLibrary.get_actor_descs()]
    t("load_actors", unreal.WorldPartitionBlueprintLibrary.load_actors, guids)
    out["loaded_actor_descs"] = len(guids)
    return t("get_heightmap_data:stored_after_load", les.get_heightmap_data, landscape, EDIT_LAYER)


def trace_height_m(world, east_m, north_m):
    x, y = engine_xy_cm(east_m, north_m)
    start, end = unreal.Vector(x, y, TRACE_SPAN_CM), unreal.Vector(x, y, -TRACE_SPAN_CM)
    hit = unreal.SystemLibrary.line_trace_single(world, start, end, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                 True, [], unreal.DrawDebugTrace.NONE, True)
    if hit is None:
        return None, None
    # HitResult hides its fields from python, to_tuple hands them out in BreakHitResult's order
    parts = hit.to_tuple()
    blocking, impact, actor = parts[0], parts[5], parts[9]
    if not blocking:
        return None, None
    return impact.z / 100, actor.get_name() if actor else None


def inset(v):
    """move an edge vertex 10 cm toward the centre so the ray lands on the heightfield."""
    d = TRACE_INSET_CM / 100
    east = v["east_m"] - d * (v["east_m"] > 0) + d * (v["east_m"] < 0)
    north = v["north_m"] - d * (v["north_m"] > 0) + d * (v["north_m"] < 0)
    # the fixture slopes 20 m over the square north to south, so 10 cm in moves the ground under 2 cm
    return east, north


def verify(fx, level, sec, out):
    t = Timer(sec)
    les = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not t("load_level", lvl.load_level, level):
        raise RuntimeError(f"load_level failed for {level}")
    landscape = find_landscape(les)
    out["landscape"] = landscape.get_name()
    out["target_layers"] = [str(x) for x in les.get_target_layer_names(landscape)]

    heights = list(read_stored(les, landscape, fx, out, t))
    errs = height_errors_cm(heights, fx)
    order = best_order(errs, fx)
    out["stored"] = {"err_cm": errs, "order": order, "ok": order is not None}

    masks = {}
    for name in fx["layers"]:
        try:
            w = t(f"get_weightmap_data:{name}", les.get_weightmap_data, landscape, EDIT_LAYER, name)
            e = weight_error(list(w), fx, name)
            masks[name] = {"err": e, "ok": e <= MASK_TOL}
        except Exception as ex:
            masks[name] = {"error": str(ex)[:300], "ok": False}
    out["masks"] = masks
    out["masks_ok"] = all(m["ok"] for m in masks.values())

    try:
        merged = t("get_heightmap_data:merged", les.get_heightmap_data, landscape, MERGED)
        m_errs = height_errors_cm(list(merged), fx)
        out["merged"] = {"err_cm": m_errs, "order": best_order(m_errs, fx),
                         "ok": best_order(m_errs, fx) is not None}
    except Exception as ex:
        out["merged"] = {"error": str(ex)[:300], "ok": False}

    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    traces = {}
    for key in TRACE_POINTS:
        v = fx["named"][key]
        east, north = inset(v)
        try:
            z, actor = t(f"trace:{key}", trace_height_m, world, east, north)
            err = None if z is None else abs(z - v["height_m"])
            traces[key] = {"hit_m": z, "hit_actor": actor, "expected_m": v["height_m"], "err_m": err,
                           "ok": err is not None and err <= COLLISION_TOL_M}
        except Exception as ex:
            traces[key] = {"error": str(ex)[:300], "ok": False,
                           "hit_result_names": [n for n in dir(unreal.HitResult) if not n.startswith("_")]}
    out["collision"] = traces
    out["collision_ok"] = all(tr["ok"] for tr in traces.values())
    errs_m = [tr.get("err_m") for tr in traces.values()]
    out["collision_max_err_m"] = None if None in errs_m else max(errs_m)


def main():
    fx = load_fixture(os.environ["UEKIT_FIXTURE"])
    level = os.environ["UEKIT_LEVEL"]
    sec, out = {}, {"probe": "landscape_verify", "level": level}
    try:
        verify(fx, level, sec, out)
        flags = {"heights": out["stored"]["ok"], "masks": out["masks_ok"], "merged": out["merged"]["ok"],
                 "collision": out["collision_ok"]}
        note = ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in flags.items())
        failed = [k for k, v in flags.items() if not v]
        error = f"checks failed: {', '.join(failed)}" if failed else None
    except Exception as ex:  # report what broke, then fail the run
        error = f"{type(ex).__name__}: {ex}"
        note = f"verify failed: {error}"
        out["traceback"] = traceback.format_exc()[-1500:]
    out["seconds"] = sec
    out["error"] = error
    write_sentinel({"note": note, "metrics": out})
    if error:
        raise RuntimeError(f"{note} ({error})")


main()
