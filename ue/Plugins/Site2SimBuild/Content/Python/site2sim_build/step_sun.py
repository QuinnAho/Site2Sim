"""step: one plain movable sun, a sky atmosphere and a sky light, so a lit frame shows the ground under a
sky. no fog, no clouds, no lighting build."""

import unreal

from site2sim_build import common
from site2sim_build import tuning as T

NAME = "step_sun"
# the other module of the sky slot. a build has one
REPLACES = ("step_light",)


def run(ctx):
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    made = []

    def spawn(cls, what):
        a = actors.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        if a is None:
            raise RuntimeError(f"could not spawn the {what}")
        made.append(a)
        return a

    r = T.SUN_ROTATION_DEG
    sun = spawn(unreal.DirectionalLight, "sun")
    sun.set_actor_rotation(unreal.Rotator(roll=r["roll"], pitch=r["pitch"], yaw=r["yaw"]), False)
    sun.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    sun.light_component.set_editor_property("intensity", T.SUN_INTENSITY_LUX)
    sun.light_component.set_editor_property("atmosphere_sun_light", T.SKY_ATMOSPHERE)
    sky = spawn(unreal.SkyLight, "sky light")
    sky.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    comp = sky.get_editor_property("light_component")
    comp.set_editor_property("intensity", T.SKY_LIGHT_INTENSITY)
    comp.set_editor_property("real_time_capture", T.SKY_LIGHT_REAL_TIME_CAPTURE)
    lo = T.SKY_LIGHT_LOWER_HEMISPHERE
    comp.set_editor_property("lower_hemisphere_color", unreal.LinearColor(lo[0], lo[1], lo[2], 1.0))
    if T.SKY_ATMOSPHERE:
        ctx.out["sky_atmosphere"] = spawn(unreal.SkyAtmosphere, "sky atmosphere").get_name()
    for a in made:
        common.mark(a, NAME)
    ctx.out["sun"] = sun.get_name()
    ctx.out["sky_light"] = sky.get_name()
