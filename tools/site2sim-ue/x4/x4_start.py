#!/usr/bin/env python3
"""x4: start, warm or stop the editor through the kit, with this experiment's two local settings.

python tools/site2sim-ue/x4/x4_start.py editor|warm|stop
- Nanite foliage on: PVE trees keep their foliage as Nanite assembly parts only when r.Nanite.Foliage is
  1 at start. It is a read-only project setting, so it goes in the ignored per-user config under ue/Saved,
  written before each start because the editor drops the file again.
- the derived data cache in ue/DerivedDataCache (ignored), through the engine's UE-LocalDataCachePath
  variable, because the default cache sits on a system drive with no room left and refuses every write.
warm runs x4_warm.py in an editor process with a long watchdog, so the first shader compile can finish
before `editor` waits its fixed 300 s.
"""
import os
import subprocess
import sys

import x4common as C

INI = "[/Script/Engine.RendererSettings]\nr.Nanite.Foliage=1\n"


def main():
    verb = sys.argv[1] if len(sys.argv) > 1 else ""
    kit = [sys.executable, str(C.ROOT / "tools/ue-kit/uekit.py")]
    ini = C.ROOT / "ue/Saved/Config/WindowsEditor/Engine.ini"
    ddc = C.ROOT / "ue/DerivedDataCache"
    env = {**os.environ, "MSYS_NO_PATHCONV": "1", "UE-LocalDataCachePath": str(ddc)}
    if verb == "stop":
        return subprocess.run([*kit, "editor", "--stop"], env=env).returncode
    if verb not in ("editor", "warm"):
        print(__doc__)
        return 2
    ini.parent.mkdir(parents=True, exist_ok=True)
    ini.write_text(INI, encoding="utf-8")
    ddc.mkdir(parents=True, exist_ok=True)
    if verb == "warm":
        args = ["run", str(C.HERE / "x4_warm.py"), "--form", "editor", "--no-progress-sec", "3000",
                "--timeout-sec", "3600"]
    else:
        args = ["editor"]
    return subprocess.run([*kit, *args], env=env).returncode


if __name__ == "__main__":
    sys.exit(main())
