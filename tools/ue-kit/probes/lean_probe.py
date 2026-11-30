"""lane n1u step 0, runs inside unreal: does the lean rule's rotation tilt a tree the way the level frame
says.

makes (or reloads) the throwaway level /Game/Sites/_probe/n1u_lean/n1u_lean, puts one tagged actor on it with
one InstancedSkinnedMeshComponent (no mesh, the step's own add and read-back route), adds five instances
from tree_rules.place_of on hand-made rows, saves the level, reads the transforms back off the instance data
the way trees_dump does, and holds each to what it should be:

  0  upright, yaw 90                        up (0, 0, 1)
  1  leans 20 degrees toward +X (east)      up (sin 20, 0, cos 20), yaw 90
  2  leans 20 degrees toward +Y (south)     up (0, sin 20, cos 20), yaw 90
  3  as 1 with yaw 0                        same up as 1, its forward axis 90 degrees round the trunk from 1's
  4  as 2 with yaw 0                        same up as 2, the same

every number is read from the engine: its Quat of the read-back transform, its rotate_vector, and its own
Rotator -> Quat of the rotator the rule handed it. PASS needs every lean within 0.1 degrees of 20 on its side,
the pivot on the trunk, and the yaw, undone from the tilt, within 0.1 degrees of the row's.
"""

import json
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "..", "..", "ue", "Plugins", "Site2SimBuild", "Content", "Python")
sys.path.insert(0, PLUGIN)
from site2sim_build import tree_rules as R  # noqa: E402
from site2sim_build import trees_dump  # noqa: E402

LEVEL = "/Game/Sites/_probe/n1u_lean/n1u_lean"
TAG = "s2s.probe.n1u"
LEAN, TOL = 20.0, 0.1
H = 1000.0  # tree height in cm, the crown top sits h tan(lean) from the trunk
TRUNK = (1000.0, 2000.0, 300.0)
CASES = [  # (name, direction of the crown top from the trunk, yaw)
    ("upright", (0.0, 0.0), 90.0),
    ("east_yaw90", (1.0, 0.0), 90.0),
    ("south_yaw90", (0.0, 1.0), 90.0),
    ("east_yaw0", (1.0, 0.0), 0.0),
    ("south_yaw0", (0.0, 1.0), 0.0),
]


def row(k, d, yaw):
    off = H * math.tan(math.radians(LEAN))
    moved = d != (0.0, 0.0)
    return {"id": str(k), "x_cm": str(TRUNK[0] + d[0] * off), "y_cm": str(TRUNK[1] + d[1] * off),
            "base_z_cm": "0.0", "yaw_deg": str(yaw), "trunk_x_cm": str(TRUNK[0]), "trunk_y_cm": str(TRUNK[1]),
            "trunk_base_z_cm": str(TRUNK[2]), "lean_deg": str(LEAN if moved else 0.0),
            "rule": R.MOVED if moved else ""}


def level():
    lvl = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
        if not lvl.load_level(LEVEL):
            raise RuntimeError(f"load_level failed for {LEVEL}")
        eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        for a in eas.get_all_level_actors():
            if TAG in [str(t) for t in a.tags]:
                eas.destroy_actor(a)
        return "reloaded"
    if not lvl.new_level(LEVEL, False):
        raise RuntimeError(f"new_level failed for {LEVEL}")
    return "new"


def place(rows):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = eas.spawn_actor_from_class(unreal.Actor, unreal.Vector(0.0, 0.0, 0.0))
    actor.set_actor_label("n1u_lean_probe")
    actor.set_editor_property("tags", [unreal.Name(TAG)])
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    root = sds.k2_gather_subobject_data_for_instance(actor)[0]
    handle, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(
        parent_handle=root, new_class=unreal.InstancedSkinnedMeshComponent))
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    comp = lib.get_object(lib.get_data(handle))
    if comp is None:
        raise RuntimeError(f"no component made: {fail}")
    given, tfs = [], []
    for r in rows:
        x, y, z, pitch, yaw, roll = R.place_of(r)
        given.append((x, y, z, pitch, yaw, roll))
        tfs.append(unreal.Transform(unreal.Vector(x, y, z), unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw),
                                    unreal.Vector(1.0, 1.0, 1.0)))
    comp.add_instances(tfs, [0] * len(tfs), False, True)
    if comp.get_instance_count() != len(rows):
        raise RuntimeError(f"{comp.get_instance_count()} instances after adding {len(rows)}")
    return comp, given


def vec(v):
    return [round(v.x, 6), round(v.y, 6), round(v.z, 6)]


def spin_of(up, fwd):
    """the yaw of fwd once the tilt that took Z to up is undone, the judge's own rule, in plain python."""
    k = (up[1], -up[0], 0.0)  # up x Z, its length the sine of the tilt
    s = math.hypot(k[0], k[1])
    if s < 1e-12:
        return math.degrees(math.atan2(fwd[1], fwd[0]))
    k = (k[0] / s, k[1] / s, 0.0)
    q = R.quat_about(k, math.degrees(math.acos(max(-1.0, min(1.0, up[2])))))
    f0 = R.rotate(q, fwd)
    return math.degrees(math.atan2(f0[1], f0[0]))


def judge(case, d, yaw, got_t, given):
    q = got_t.rotation
    up = vec(q.rotate_vector(unreal.Vector(0.0, 0.0, 1.0)))
    fwd = vec(q.rotate_vector(unreal.Vector(1.0, 0.0, 0.0)))
    lean = math.degrees(math.acos(max(-1.0, min(1.0, up[2]))))
    want_lean = 0.0 if d == (0.0, 0.0) else LEAN
    side = [up[0] * d[0] + up[1] * d[1], up[0] * d[1] - up[1] * d[0]]  # along d, across d
    spin = spin_of(up, fwd)
    dyaw = abs((spin - yaw + 180.0) % 360.0 - 180.0)
    p = got_t.translation
    on_trunk = max(abs(p.x - TRUNK[0]), abs(p.y - TRUNK[1]), abs(p.z - (TRUNK[2] if want_lean else 0.0)))
    rq = unreal.Rotator(roll=given[5], pitch=given[3], yaw=given[4]).quaternion()
    mine = R.lean_quat(yaw, want_lean, *d)
    same = abs(rq.x * mine[0] + rq.y * mine[1] + rq.z * mine[2] + rq.w * mine[3])  # |q . q'|, 1 = same turn
    ok = (abs(lean - want_lean) <= TOL and dyaw <= TOL and on_trunk <= 0.01 and same > 1 - 1e-9
          and (want_lean == 0.0 or (side[0] > 0 and abs(side[1]) < 1e-6)))
    return {"case": case, "ok": ok, "rotator_pyr": [round(c, 6) for c in given[3:]], "up": up, "fwd": fwd,
            "lean_deg": round(lean, 6), "up_along_d": round(side[0], 6), "up_across_d": round(side[1], 9),
            "spin_deg": round(spin, 6), "yaw_off_deg": round(dyaw, 6), "pivot": vec(p),
            "pivot_off_cm": round(on_trunk, 6), "engine_quat_dot_mine": round(same, 12)}


def main():
    out, error = {}, None
    try:
        out["level"] = level()
        rows = [row(k, d, yaw) for k, (_, d, yaw) in enumerate(CASES)]
        comp, given = place(rows)
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
        got = trees_dump.world_transforms(comp)
        out["cases"] = [judge(name, d, yaw, t, g)
                        for (name, d, yaw), t, g in zip(CASES, got, given, strict=True)]
        # yaw turns about the trunk: the same lean with yaw 90 and yaw 0 has one up axis, forwards 90 apart
        c = out["cases"]
        for a, b in ((1, 3), (2, 4)):
            dup = max(abs(u - v) for u, v in zip(c[a]["up"], c[b]["up"], strict=True))
            dot = sum(u * v for u, v in zip(c[a]["fwd"], c[b]["fwd"], strict=True))
            out[f"pair_{a}_{b}"] = {"up_diff": round(dup, 9), "fwd_angle_deg": round(math.degrees(math.acos(
                max(-1.0, min(1.0, dot)))), 6)}
        pairs_ok = all(abs(out[k]["fwd_angle_deg"] - 90.0) <= TOL and out[k]["up_diff"] < 1e-6
                       for k in ("pair_1_3", "pair_2_4"))
        out["pass"] = all(x["ok"] for x in c) and pairs_ok
        if not out["pass"]:
            error = "a case is off, see the cases"
    except Exception as ex:  # report what broke, then fail the run
        error = f"{type(ex).__name__}: {ex}"
        out["traceback"] = traceback.format_exc()[-2000:]
    note = "lean probe PASS" if not error else f"lean probe FAIL: {error}"
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": note, "metrics": out}, f, indent=2)
    if error:
        raise RuntimeError(note)


main()
