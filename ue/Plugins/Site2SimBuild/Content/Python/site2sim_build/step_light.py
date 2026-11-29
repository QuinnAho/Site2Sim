"""step: the level's light from one named preset in tuning.py (LIGHT_PRESET). a sun at real lux flagged
as the atmosphere's light, a sky atmosphere, a sky light with real-time capture, height fog, optional
clouds and one unbound post-process volume with a manual exposure and lumen named on it.

each part is its own small function and its own switch in the preset, and every actor carries the step's
tag. the step works nothing out: numbers come from the preset, light_rules turns them into engine units.
step_sun stays as the plain fallback module.
"""

import unreal

from site2sim_build import common
from site2sim_build import light_rules as R
from site2sim_build import tuning as T

NAME = "step_light"
# the other module of the sky slot. a build has one
REPLACES = ("step_sun",)


def _spawn(cls, what, at=None):
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    a = actors.spawn_actor_from_class(cls, at or unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    if a is None:
        raise RuntimeError(f"could not spawn the {what}")
    common.mark(a, NAME)
    a.set_actor_label(f"s2s_{what.replace(' ', '_')}")
    return a


def sun(p, ctx):
    r = p["rotation_deg"]
    a = _spawn(unreal.DirectionalLight, "sun")
    a.set_actor_rotation(unreal.Rotator(roll=r["roll"], pitch=r["pitch"], yaw=r["yaw"]), False)
    a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    c = a.light_component
    c.set_editor_property("intensity", p["lux"])
    c.set_editor_property("light_source_angle", p["disc_deg"])
    c.set_editor_property("atmosphere_sun_light", p["atmosphere_sun"])
    c.set_editor_property("atmosphere_sun_light_index", 0)
    return a


def atmosphere(p, ctx):
    return _spawn(unreal.SkyAtmosphere, "sky atmosphere")


def sky_light(p, ctx):
    a = _spawn(unreal.SkyLight, "sky light")
    a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    c = a.get_editor_property("light_component")
    c.set_editor_property("intensity", p["intensity"])
    c.set_editor_property("real_time_capture", p["real_time_capture"])
    return a


def fog(p, ctx):
    # the fog's base is the ground under the start, read from build.json, so it thins with height above it
    start = ctx.build.get("start") or {}
    a = _spawn(unreal.ExponentialHeightFog, "height fog", unreal.Vector(0, 0, start.get("ground_cm", 0.0)))
    c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
    c.set_editor_property("fog_density", R.fog_density(p["visibility_km"]))
    c.set_editor_property("fog_height_falloff", R.fog_falloff(p["scale_height_m"]))
    c.set_editor_property("fog_max_opacity", p["max_opacity"])
    c.set_editor_property("enable_volumetric_fog", p["volumetric"])
    return a


def clouds(p, ctx):
    return _spawn(unreal.VolumetricCloud, "clouds")


def exposure(p, ctx):
    a = _spawn(unreal.PostProcessVolume, "exposure")
    a.set_editor_property("unbound", True)
    s = a.get_editor_property("settings")
    gi = unreal.DynamicGlobalIlluminationMethod
    refl = unreal.ReflectionMethod
    values = {
        "auto_exposure_method": unreal.AutoExposureMethod.AEM_MANUAL,
        "auto_exposure_apply_physical_camera_exposure": True, "auto_exposure_bias": 0.0,
        "camera_iso": p["iso"], "depth_of_field_fstop": p["fstop"],
        "camera_shutter_speed": R.shutter_for_ev100(p["ev100"], p["fstop"], p["iso"]),
        # local exposure off: a contrast scale of 1 leaves the image as the exposure makes it
        "local_exposure_highlight_contrast_scale": 1.0, "local_exposure_shadow_contrast_scale": 1.0,
        "bloom_intensity": p["bloom"], "vignette_intensity": p["vignette"],
        "dynamic_global_illumination_method": gi.LUMEN if p["lumen_gi"] else gi.NONE,
        "reflection_method": refl.LUMEN if p["lumen_reflections"] else refl.NONE,
    }
    for k, v in values.items():
        s.set_editor_property(f"override_{k}", True)
        s.set_editor_property(k, v)
    a.set_editor_property("settings", s)
    return a


BUILDERS = {"sun": sun, "atmosphere": atmosphere, "sky_light": sky_light, "fog": fog, "clouds": clouds,
            "exposure": exposure}


def run(ctx):
    p = R.preset(T.LIGHT_PRESETS, T.LIGHT_PRESET)
    ctx.out["light_preset"] = T.LIGHT_PRESET
    made = {}
    for part in R.PARTS:
        if p[part]["on"]:
            made[part] = BUILDERS[part](p[part], ctx).get_name()
    ctx.out["light"] = made
    # what the project runs, recorded, not set: the step changes no project setting
    ctx.out["light_cvars"] = {c: unreal.SystemLibrary.get_console_variable_int_value(c)
                              for c in T.LIGHT_READBACK_CVARS}
