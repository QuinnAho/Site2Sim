"""the grass half of the cover fixture, proven from frames inside the kit's MCP editor (it has a window, so
the grass gets a camera; `uekit.py run` is agent mode, which renders off screen and grows no grass).

    python tools/site2sim-ue/probes/cover_fixture_mcp.py <fixture dir> <level> [--wait-sec 300]
python cannot count grass: a grass component never fills its per-instance data (InstancedGrass.cpp,
AcceptPrebuiltTree hands the buffer to the renderer). so the probe grows white 15 cm cubes on grey ground,
and a straight-down unlit frame is read back: each cube is a blob, its centre a place in world cm, and
cover_judge holds the places to the map. three frames: map a, map b before the flush, map b after it.
opens the editor with `uekit.py editor` (refused while any unreal runs), stops it at the end, then judges.
env UEKIT_UPROJECT names the project. one line at the end: PASS|FAIL cover fixture.
"""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools" / "ue-kit"))
sys.path.insert(0, str(HERE.parent))
import kitmcp  # noqa: E402
import uekit  # noqa: E402

SETUP = """import builtins, os, runpy
os.environ.update({env!r})
builtins._s2s_probe = runpy.run_path({probe!r}, run_name="cover_probe")
str(builtins._s2s_probe["frames_setup"]())[:300]
"""
CALL = """import builtins
builtins._s2s_probe[{name!r}]()
"""
# straight down over the fixture's middle, square, unlit: white cubes on the 0.2 grey ground
FRAME = {"fov": 70.0, "mode": "Unlit", "width": 2048, "height": 2048}
HEIGHT_CM = 4800.0
SETTLE_FRAMES = 300
# the first wait (--wait-sec) covers the new material's shader compile, minutes on a cold start. after that
# the grass maps are quick to redo
STALE_WAIT_SEC = 30.0
FLUSH_WAIT_SEC = 150.0


def kit(*args):
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "ue-kit" / "uekit.py"), *args],
                       capture_output=True, text=True, env={**os.environ, "MSYS_NO_PATHCONV": "1"})
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-300:])
    return r.returncode


def pose(fx, name):
    n, q = fx["vertices"], fx["quad_cm"]
    mid = (fx["origin_cm"][0] + (n - 1) * q / 2, fx["origin_cm"][1] + (n - 1) * q / 2)
    return {"name": name, "location": {"x": mid[0], "y": mid[1], "z": fx["origin_cm"][2] + HEIGHT_CM},
            "rotation": {"pitch": -90.0, "yaw": 0.0, "roll": 0.0}, **FRAME}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fixture")
    ap.add_argument("level")
    ap.add_argument("--wait-sec", type=float, default=300.0)
    a = ap.parse_args()
    fx_dir = Path(a.fixture).resolve()
    fx = json.loads((fx_dir / "fixture.json").read_text(encoding="utf-8"))
    out = fx_dir / "frames"
    out.mkdir(exist_ok=True)
    cfg = uekit.load_config()
    mod = kitmcp.load_client_module(uekit.find_engine(cfg["uproject_path"]))
    url = kitmcp.url_for(cfg["mcp_ports"]["editor"], cfg)
    if kitmcp.answers(mod, url, cfg["mcp"]["probe_timeout_sec"]):
        print("FAIL cover fixture - an editor already answers on the MCP port, not using it")
        return 1
    if kit("editor") != 0:
        print("FAIL cover fixture - the editor did not start")
        return 1
    import s2sue

    py, vk = cfg["verify_kit"]["python_toolset"], cfg["verify_kit"]["toolset"]
    rec = {"steps": []}
    frames = {}
    try:
        with kitmcp.Session(mod, url, cfg["mcp"]["timeout_sec"]) as s:
            def run(content):
                script = {"script": {"content": content, "language": "Python"}}
                return kitmcp.tool(s, py, "execute_python", script, rec, time.monotonic)[1]

            def shot(name):
                args = s2sue.capture_args(pose(fx, name), out, "toolset", SETTLE_FRAMES, False)
                frames[name] = kitmcp.tool(s, vk, "capture_frame", args, rec, time.monotonic)[1]
                print(f"{name}: {frames[name]}")

            env = {"S2S_FIXTURE": str(fx_dir), "S2S_LEVEL": a.level, "S2S_MODE": "frames",
                   "UEKIT_SENTINEL": str(fx_dir / "sentinel.json")}
            print("setup:", run(SETUP.format(env=env, probe=str(HERE / "cover_fixture_probe.py"))))
            time.sleep(a.wait_sec)
            shot("grass_a")
            print(run(CALL.format(name="swap_map")))
            time.sleep(STALE_WAIT_SEC)
            shot("grass_a_stale")
            print(run(CALL.format(name="flush")))
            time.sleep(FLUSH_WAIT_SEC)
            shot("grass_b")
    finally:
        kit("editor", "--stop")
    import cover_judge

    meta = {k: {**pose(fx, k), "png": str(out / f"{k}.png")} for k in frames}
    (fx_dir / "frames.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return cover_judge.main(["frames", str(fx_dir), str(fx_dir / "frames.json")])


if __name__ == "__main__":
    sys.exit(main())
