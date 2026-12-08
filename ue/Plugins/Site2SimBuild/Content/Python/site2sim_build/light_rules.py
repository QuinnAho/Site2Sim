"""pure rules for the light step: no unreal import, so the gate can test them outside the engine.

checks a preset and turns its plain numbers into the units the engine stores.
"""
import math

PARTS = ("sun", "atmosphere", "sky_light", "fog", "clouds", "exposure")
# koschmieder: visibility is where contrast falls to 2%, ln(50) = 3.912 extinctions
KOSCHMIEDER = math.log(50.0)
CM_PER_M = 100.0
# the engine divides fog density and height falloff by 1000 on the way to the renderer (SceneCore.cpp)
FOG_STORE_SCALE = 1000.0


def preset(presets, name):
    """the named preset, checked to have every part with its on switch."""
    if name not in presets:
        raise ValueError(f"no light preset {name!r}, known {sorted(presets)}")
    p = presets[name]
    lack = [k for k in PARTS if not isinstance(p.get(k), dict) or "on" not in p[k]]
    if lack:
        raise ValueError(f"light preset {name!r} lacks {', '.join(lack)} (each part needs an on switch)")
    return p


def fog_density(visibility_km):
    """the fog density the engine stores for a visibility: extinction per cm, times 1000."""
    if visibility_km <= 0:
        raise ValueError("visibility must be above 0 km")
    return KOSCHMIEDER / (visibility_km * 1000.0 * CM_PER_M) * FOG_STORE_SCALE


def fog_falloff(scale_height_m):
    """the height falloff the engine stores for a scale height: the density's e-fold per cm, times 1000."""
    if scale_height_m <= 0:
        raise ValueError("the scale height must be above 0 m")
    return FOG_STORE_SCALE / (scale_height_m * CM_PER_M)


def shutter_for_ev100(ev100, fstop, iso):
    """the shutter (1/s, as CameraShutterSpeed takes it) that gives ev100: the engine's own formula,
    ev100 = log2(fstop^2 * shutter * 100 / iso) (PostProcessEyeAdaptation.cpp). the kit has the same."""
    return 2.0 ** ev100 * iso / (100.0 * fstop * fstop)


EXPOSURE_MODES = ("manual", "auto")
LOCAL_EXPOSURE_METHODS = {"bilateral": "BILATERAL", "fusion": "FUSION"}
# a contrast scale of 1 is local exposure off
LOCAL_EXPOSURE_OFF = 1.0


def exposure_settings(p, t):
    """the post process volume's settings as {property name: value} from the preset's exposure part p and the
    tuning values t (an object holding the EXPOSURE_*, LOCAL_EXPOSURE_* and BLOOM_INTENSITY names). an enum
    is its member's name as text, step_light looks the member up. no unreal import, so the gate can test it."""
    mode = t.EXPOSURE_MODE
    if mode not in EXPOSURE_MODES:
        raise ValueError(f"EXPOSURE_MODE {mode!r} is not one of {' or '.join(repr(m) for m in EXPOSURE_MODES)}")
    s = {"camera_iso": p["iso"], "depth_of_field_fstop": p["fstop"], "bloom_intensity": t.BLOOM_INTENSITY,
         "vignette_intensity": p["vignette"],
         "local_exposure_highlight_contrast_scale": t.LOCAL_EXPOSURE_HIGHLIGHT_CONTRAST,
         "local_exposure_shadow_contrast_scale": t.LOCAL_EXPOSURE_SHADOW_CONTRAST,
         "dynamic_global_illumination_method": "LUMEN" if p["lumen_gi"] else "NONE",
         "reflection_method": "LUMEN" if p["lumen_reflections"] else "NONE"}
    if mode == "manual":
        s.update(auto_exposure_method="AEM_MANUAL", auto_exposure_apply_physical_camera_exposure=True,
                 auto_exposure_bias=0.0,
                 camera_shutter_speed=shutter_for_ev100(p["ev100"], p["fstop"], p["iso"]))
    else:
        lo, hi = t.EXPOSURE_AUTO_MIN_EV100, t.EXPOSURE_AUTO_MAX_EV100
        if lo >= hi:
            raise ValueError(f"EXPOSURE_AUTO_MIN_EV100 {lo:g} must be under EXPOSURE_AUTO_MAX_EV100 {hi:g} "
                             "(equal turns the adaptation off)")
        if t.EXPOSURE_AUTO_SPEED_UP <= 0 or t.EXPOSURE_AUTO_SPEED_DOWN <= 0:
            raise ValueError("the auto exposure speeds must be above 0")
        s.update(auto_exposure_method="AEM_HISTOGRAM", auto_exposure_min_brightness=lo,
                 auto_exposure_max_brightness=hi, auto_exposure_bias=t.EXPOSURE_AUTO_COMPENSATION,
                 auto_exposure_speed_up=t.EXPOSURE_AUTO_SPEED_UP, auto_exposure_speed_down=t.EXPOSURE_AUTO_SPEED_DOWN)
    if LOCAL_EXPOSURE_OFF not in (t.LOCAL_EXPOSURE_HIGHLIGHT_CONTRAST, t.LOCAL_EXPOSURE_SHADOW_CONTRAST) or \
            t.LOCAL_EXPOSURE_HIGHLIGHT_CONTRAST != t.LOCAL_EXPOSURE_SHADOW_CONTRAST:
        method = t.LOCAL_EXPOSURE_METHOD
        if method not in LOCAL_EXPOSURE_METHODS:
            raise ValueError(f"LOCAL_EXPOSURE_METHOD {method!r} is not one of {sorted(LOCAL_EXPOSURE_METHODS)}")
        s["local_exposure_method"] = LOCAL_EXPOSURE_METHODS[method]
    return s
