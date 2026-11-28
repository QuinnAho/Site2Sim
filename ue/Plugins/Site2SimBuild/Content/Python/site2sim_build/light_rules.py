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
