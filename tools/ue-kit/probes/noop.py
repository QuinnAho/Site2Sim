# does nothing but report the engine version in the sentinel
import json
import os

import unreal

with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
    json.dump({"engineVersion": unreal.SystemLibrary.get_engine_version(),
               "note": "noop ran", "metrics": {"probe": "noop"}}, f)
