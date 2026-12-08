"""one build's own tuning values, from env S2S_TUNING (a JSON object of tuning names). pure, no unreal.

a switch stays off in tuning.py, and a level for a look is built with it on: `s2sue build --tuning
'{"SCATTER_GRASS": true}'`. a name tuning.py does not have, or a value of another type, fails the build, so a
typo never builds the defaults silently. a list is taken for a tuple.
"""

import json


def parse(text):
    """the overrides as a dict, {} for no text."""
    if not text:
        return {}
    v = json.loads(text)
    if not isinstance(v, dict):
        raise ValueError("S2S_TUNING must be a JSON object of tuning names")
    return v


def derive(module, overrides):
    """work out the names tuning.py computes from other names, once, after the overrides. a name the
    overrides set itself is left as set. returns the names it worked out."""
    done = []
    if "LIGHT_PRESET" not in overrides:
        module.LIGHT_PRESET = "clear_day_sunny16" if module.GROUND_ALBEDO_CALIBRATE else "clear_day"
        done.append("LIGHT_PRESET")
    if "SUN_ROTATION_DEG" not in overrides:
        module.SUN_ROTATION_DEG = {**module.SUN_ROTATION_DEG, "pitch": module.SUN_PITCH_DEG,
                                   "yaw": module.SUN_YAW_DEG}
        done.append("SUN_ROTATION_DEG")
    # every preset holds the same rotation, whichever way it was set
    for p in module.LIGHT_PRESETS.values():
        p["sun"]["rotation_deg"] = module.SUN_ROTATION_DEG
    if "DEBUG_EMISSIVE" not in overrides:
        ev100 = module.LIGHT_PRESETS[module.LIGHT_PRESET]["exposure"]["ev100"]
        module.DEBUG_EMISSIVE = 0.14 * 1.2 * 2.0 ** ev100
        done.append("DEBUG_EMISSIVE")
    return done


def apply(module, overrides):
    """set each name on the module. returns {name: [old, new]}. raises on an unknown name or a type change."""
    done = {}
    for name, value in overrides.items():
        if not name.isupper() or not hasattr(module, name):
            raise ValueError(f"tuning has no {name}")
        old = getattr(module, name)
        if isinstance(old, tuple) and isinstance(value, list):
            value = tuple(value)
        if isinstance(old, bool) != isinstance(value, bool) or not isinstance(value, type(old)) and not (
                isinstance(old, float) and isinstance(value, int)):
            raise ValueError(f"tuning {name} is {type(old).__name__}, got {type(value).__name__}")
        setattr(module, name, value)
        done[name] = [old, value]
    return done
