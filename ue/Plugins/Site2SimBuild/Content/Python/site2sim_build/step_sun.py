"""step: one plain movable sun and a sky light, so a lit frame is not black. no sky, no fog."""

import unreal

from site2sim_build import common
from site2sim_build import tuning as T

NAME = "step_sun"


def run(ctx):
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    r = T.SUN_ROTATION_DEG
    sun = actors.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 0),
                                        unreal.Rotator(roll=r["roll"], pitch=r["pitch"], yaw=r["yaw"]))
    if sun is None:
        raise RuntimeError("could not spawn the sun")
    sun.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sun.light_component.set_editor_property("intensity", T.SUN_INTENSITY_LUX)
    sky = actors.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    if sky is None:
        raise RuntimeError("could not spawn the sky light")
    sky.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    comp = sky.get_editor_property("light_component")
    comp.set_editor_property("intensity", T.SKY_LIGHT_INTENSITY)
    comp.set_editor_property("real_time_capture", T.SKY_LIGHT_REAL_TIME_CAPTURE)
    lo = T.SKY_LIGHT_LOWER_HEMISPHERE
    comp.set_editor_property("lower_hemisphere_color", unreal.LinearColor(lo[0], lo[1], lo[2], 1.0))
    for a in (sun, sky):
        common.mark(a, NAME)
    ctx.out["sun"] = sun.get_name()
    ctx.out["sky_light"] = sky.get_name()
