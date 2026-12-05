"""the grass half of the cover fixture, proven from frames inside the kit's MCP editor (it has a window, so
the grass gets a camera; `uekit.py run` is agent mode, which renders off screen and grows no grass).

    cd pipeline && uv run python ../tools/site2sim-ue/probes/cover_fixture_mcp.py <fixture dir> <level>
python cannot count grass: a grass component never fills its per-instance data (InstancedGrass.cpp,
AcceptPrebuiltTree hands the buffer to the renderer). so the probe grows unlit white 15 cm cubes on unlit grey
ground, and straight-down frames through the level viewport (the kit's main_view route, the view the grass
grows for) are read back: each cube is a blob, its centre a place in world cm, and cover_judge holds the
places and the grass pixels' box to the map.
frames: map a shot again and again until the blob count holds (the time it took is the grass's wait), the
grass dump, map b (the block moved) re-imported and shot before the flush, then grass.FlushCache and shots
until the count holds. if the flush leaves the grass where it was, the material is recompiled, then the
level reloaded, each followed by the same shots, and the step that moved it is the recipe.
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
import cover_judge  # noqa: E402
import kitmcp  # noqa: E402
import numpy as np  # noqa: E402
import uekit  # noqa: E402
from PIL import Image  # noqa: E402

SETUP = """import builtins, os, runpy
os.environ.update({env!r})
builtins._s2s_probe = runpy.run_path({probe!r}, run_name="cover_probe")
str(builtins._s2s_probe["frames_setup"]())[:300]
"""
CALL = """import builtins
str(builtins._s2s_probe[{name!r}](*{args!r}))[:6000]
"""
# straight down over the fixture's middle, square. a set exposure, so the unlit white and grey read the same
# in every frame
FRAME = {"fov": 70.0, "mode": "Lit", "width": 2048, "height": 2048}
EV100 = 1.0
HEIGHT_CM = 4800.0
SHOT_SETTLE_FRAMES = 60
# a phase ends when two shots in a row see the same blob count over 0, or at its limit
GROW_LIMIT_SEC = 600.0
STALE_WAIT_SEC = 30.0
MOVE_LIMIT_SEC = 240.0
BUSY_LIMIT_SEC = 900.0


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


def blobs(png):
    with Image.open(png) as im:
        return len(cover_judge.blob_centres(np.asarray(im.convert("RGB"))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fixture")
    ap.add_argument("level")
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
    frames, log = {}, {"series": {}}
    try:
        with kitmcp.Session(mod, url, cfg["mcp"]["timeout_sec"]) as s:
            def tool(toolset, name, args):
                """a call, again while the editor says it runs a slow task (a shader compile blocks tools)."""
                t0 = time.monotonic()
                while True:
                    try:
                        return kitmcp.tool(s, toolset, name, args, rec, time.monotonic)[1]
                    except kitmcp.McpFail as e:
                        if cfg["mcp"]["busy_marker"] not in str(e) or time.monotonic() - t0 > BUSY_LIMIT_SEC:
                            raise
                        time.sleep(cfg["mcp"]["ready_retry_sec"])

            def run(content):
                return tool(py, "execute_python", {"script": {"content": content, "language": "Python"}})

            def call(name, *args):
                return run(CALL.format(name=name, args=list(args)))

            p0 = pose(fx, "x")
            loc = p0["location"]

            def shot(name):
                call("hold_view", loc["x"], loc["y"], loc["z"])
                args = {**s2sue.capture_args(pose(fx, name), out, "main_view", SHOT_SETTLE_FRAMES, False),
                        "ev100": EV100, "global_illumination": False}
                tool(vk, "capture_frame", args)
                png = out / f"{name}.png"
                frames[name] = str(png)
                return blobs(png)

            def grow(key, limit):
                """shots until two in a row see the same count over 0. the last is the phase's frame."""
                t0, series, last, i = time.monotonic(), [], None, 0
                while True:
                    name = f"{key}_{i:02d}"
                    n = shot(name)
                    series.append([round(time.monotonic() - t0, 1), n, name])
                    print(f"{key}: {series[-1]}")
                    if (n and n == last) or time.monotonic() - t0 > limit:
                        break
                    last, i = n, i + 1
                log["series"][key] = series
                frames[key] = frames[series[-1][2]]
                return series[-1][1]

            env = {"S2S_FIXTURE": str(fx_dir), "S2S_LEVEL": a.level, "S2S_MODE": "frames",
                   "UEKIT_SENTINEL": str(fx_dir / "sentinel.json")}
            log["setup"] = run(SETUP.format(env=env, probe=str(HERE / "cover_fixture_probe.py")))
            print("setup:", log["setup"])
            grow("grass_a", GROW_LIMIT_SEC)
            print(call("dump_grass"))
            time.sleep(5)
            log["dump"] = call("read_dump")
            print(call("swap_map"))
            time.sleep(STALE_WAIT_SEC)
            log["stale_blobs"] = shot("grass_a_stale")
            print(call("flush"))
            log["recipe"] = "grass.FlushCache"
            n_b = grow("grass_b", MOVE_LIMIT_SEC)
            # a moved block that still shows at the old place means the flush did not rebuild the maps
            for step in ("recompile", "reload"):
                if moved(fx, fx_dir, frames["grass_b"], pose(fx, "grass_b")) or not n_b:
                    break
                print(call(step))
                log["recipe"] = step
                n_b = grow(f"grass_b_{step}", MOVE_LIMIT_SEC)
                frames["grass_b"] = frames[f"grass_b_{step}"]
    finally:
        kit("editor", "--stop")
        (fx_dir / "drive.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    keep = ("grass_a", "grass_a_stale", "grass_b")
    meta = {k: {**pose(fx, k), "png": frames[k]} for k in keep if k in frames}
    (fx_dir / "frames.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"recipe: {log['recipe']}")
    return cover_judge.main(["frames", str(fx_dir), str(fx_dir / "frames.json")])


def moved(fx, fx_dir, png, p):
    """True when no blob stands on map a's block any more."""
    with Image.open(fx_dir / fx["map_a"]) as im:
        a = np.asarray(im.convert("RGBA"), float)[..., "rgba".index(fx["grass_channel"])] / 255.0
    with Image.open(png) as im:
        pts = cover_judge.pixels_to_world(cover_judge.blob_centres(np.asarray(im.convert("RGB"))), p,
                                          fx["origin_cm"][2])
    box = cover_judge.cover_box(a, fx["origin_cm"][:2], fx["quad_cm"])
    return not pts or cover_judge.inside(pts, box, fx["quad_cm"] + fx.get("blade_reach_cm", 0.0)) == 0


if __name__ == "__main__":
    sys.exit(main())
