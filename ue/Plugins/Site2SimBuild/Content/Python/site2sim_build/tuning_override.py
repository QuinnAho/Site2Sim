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
