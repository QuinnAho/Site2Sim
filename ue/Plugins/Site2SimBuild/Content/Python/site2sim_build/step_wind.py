"""step: one wind for the megascans plants, behind tuning.FOLIAGE_WIND (off by default).

the pack's foliage master material (M_MS_Foliage) moves its leaves with QMF_WindAnimation, which reads the
pack's parameter collection QMPC_GlobalFoliageActor (Wind Direction, Wind Speed Plants, Wind Strength Plants,
and more). the pack's own BP_GlobalFoliageActor writes that collection from its yaw and its settings, so this
step places one, turned to tuning's wind yaw, with tuning's speed and strength, and reads the collection back.
nothing in the pack is changed: the values live on the actor in the level.

it also lists what the plant classes' materials expose (their parameters, the wind switch, and the parent's
function calls), so a later change to the wind knows what is there. it reads only build.json's class rows.
"""

import unreal

from site2sim_build import common
from site2sim_build import scatter_rules as R
from site2sim_build import tuning as T

NAME = "step_wind"
CLEAR_FOLDER = False
MPC = "/Game/Fab/MaterialParameterCollection/QMPC_GlobalFoliageActor"
READ_BACK = ("Wind Direction", "Wind Speed Plants", "Wind Strength Plants", "Wind Tiling Plants",
             "Wind Noise Plants")
WIND_SWITCH = "disable Wind Animation"


def names_to_try(name):
    """a blueprint variable with spaces may be reached by its own name or python's snake case."""
    return (name, name.replace(" ", ""), name.lower().replace(" ", "_"))


def set_value(actor, name, value):
    tried = []
    for n in names_to_try(name):
        try:
            actor.set_editor_property(n, value)
            return n, tried
        except Exception as ex:  # noqa: BLE001 - record which spelling the engine took
            tried.append(f"{n}: {type(ex).__name__}")
    return None, tried


def audit(ctx):
    """the first mesh of each enabled plant class: its material, the wind switch, scalar and switch names,
    and the parent's function calls and collection parameters, once per parent."""
    gc = ctx.build.get("ground_cover") or {}
    assets = [str(a) for root in T.FAB_MESH_ROOTS for a in unreal.EditorAssetLibrary.list_assets(root, True, False)]
    mel = unreal.MaterialEditingLibrary
    out, parents = {}, {}
    for c in gc.get("classes", []):
        if not (c["enabled"] and c["kind"] == "static"):
            continue
        paths = R.find_meshes(c["scan_id"], assets, T.FAB_MESH_ROOTS)
        if not paths:
            continue
        mesh = unreal.EditorAssetLibrary.load_asset(paths[0])
        mi = mesh.get_material(0)
        row = {"material": mi.get_path_name() if mi else None}
        if isinstance(mi, unreal.MaterialInstance):
            switches = [str(n) for n in mel.get_static_switch_parameter_names(mi)]
            row["switches"] = switches
            row["scalars"] = [str(n) for n in mel.get_scalar_parameter_names(mi)][:40]
            if WIND_SWITCH in switches:
                row["wind_disabled"] = bool(mel.get_material_instance_static_switch_parameter_value(mi, WIND_SWITCH))
            base = mi.get_base_material()
            row["parent"] = base.get_path_name()
            if row["parent"] not in parents:
                calls, coll = [], []
                for e in mel.get_material_expressions(base) or []:
                    if isinstance(e, unreal.MaterialExpressionMaterialFunctionCall):
                        f = e.get_editor_property("material_function")
                        calls.append(f.get_name() if f else None)
                    elif isinstance(e, unreal.MaterialExpressionCollectionParameter):
                        coll.append(str(e.get_editor_property("parameter_name")))
                parents[row["parent"]] = {"function_calls": sorted({c for c in calls if c}),
                                          "collection_parameters": sorted(set(coll))}
        out[c["class"]] = row
    return {"classes": out, "parents": parents}


def run(ctx):
    if not T.FOLIAGE_WIND:
        ctx.out["wind"] = "off"
        return
    ctx.out["wind_audit"] = ctx.timed("wind_audit", audit, ctx)
    cls = unreal.EditorAssetLibrary.load_blueprint_class(T.FOLIAGE_WIND_ACTOR)
    if cls is None:
        raise RuntimeError(f"no foliage actor blueprint at {T.FOLIAGE_WIND_ACTOR}, install the megascans plants")
    centre, _ = R.volume(ctx.build, T.SCATTER_VOLUME_Z_MARGIN_CM, T.PCG_VOLUME_HALF_CM)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = eas.spawn_actor_from_class(cls, unreal.Vector(*centre),
                                       unreal.Rotator(roll=0.0, pitch=0.0, yaw=T.FOLIAGE_WIND_YAW_DEG))
    if actor is None:
        raise RuntimeError("could not place the foliage wind actor")
    actor.set_actor_label("S2S_Wind")
    # the wind blows everywhere, not just where a region is loaded
    actor.set_editor_property("is_spatially_loaded", False)
    common.mark(actor, NAME)
    took, missed = {}, {}
    for k, v in T.FOLIAGE_WIND_VALUES.items():
        name, tried = set_value(actor, k, v)
        if name:
            took[k] = name
        else:
            missed[k] = tried
    ctx.out["wind_set"], ctx.out["wind_missed"] = took, missed
    if missed:
        raise RuntimeError(f"the foliage actor has no setting for {sorted(missed)}: {missed}")
    # what the plants' materials read now, in this editor world
    mpc = unreal.EditorAssetLibrary.load_asset(MPC)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    ctx.out["wind_collection"] = {n: unreal.KismetMaterialLibrary.get_scalar_parameter_value(world, mpc, n)
                                  for n in READ_BACK} if mpc else "no collection"
    ctx.out["wind"] = {"yaw_deg": T.FOLIAGE_WIND_YAW_DEG, **T.FOLIAGE_WIND_VALUES}
