#!/usr/bin/env python3
"""experiment x4's host side helpers. standard library only.

one MCP session to the editor the kit started, a way to run engine code from the step files, the tuning
file and the run folder. engine code lives in the step files themselves, in functions that import unreal
inside, so the host never needs the engine's module. `py <file>` sends a file's text, for poking around.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools" / "ue-kit"))
import kitmcp  # noqa: E402
import uekit  # noqa: E402

PY_TOOLSET = "editor_toolset.toolsets.python_scripting.PythonScriptingTools"
VK_TOOLSET = "verify_kit.toolset.VerifyKit"


def tuning():
    return json.loads((HERE / "x4.json").read_text(encoding="utf-8"))


def out_dir():
    d = ROOT / tuning()["runs_dir"]
    d.mkdir(parents=True, exist_ok=True)
    return d


def write_json(name, data):
    p = out_dir() / name
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return p


def session():
    """an MCP session to the editor on the kit's port."""
    kcfg = uekit.load_config()
    mod = kitmcp.load_client_module(uekit.find_engine(kcfg["uproject_path"]))
    url = kitmcp.url_for(kcfg["mcp_ports"]["editor"], kcfg)
    return kitmcp.Session(mod, url, kcfg["mcp"]["timeout_sec"])


def run_code(s, code, rec=None):
    """run python in the editor and return the script's last value."""
    rec = rec if rec is not None else {"steps": []}
    busy = tuning()["busy_retry"]
    for _ in range(busy["tries"]):
        try:
            _, value = kitmcp.tool(s, PY_TOOLSET, "execute_python",
                                   {"script": {"content": code, "language": "Python"}}, rec, time.monotonic)
            return value
        except kitmcp.McpFail as e:
            # the editor refuses calls while it builds meshes or compiles, and says the call changed nothing
            if "slow task" not in str(e):
                raise
            time.sleep(busy["wait_sec"])
    raise kitmcp.McpFail(f"editor still busy after {busy['tries']} tries")


def call_engine(s, module, func, *args):
    """call module.func(*args) inside the editor. args are JSON values, the reply is parsed JSON.

    the module is reloaded each time so an edited step file is picked up without a restart. an async
    func is awaited, which lets the editor tick between its steps.
    """
    code = (
        "import sys\nimport importlib\nimport inspect\nimport json\n"
        f"sys.path.insert(0, {str(HERE)!r}) if {str(HERE)!r} not in sys.path else None\n"
        f"_m = importlib.reload(importlib.import_module({module!r}))\n"
        f"_r = _m.{func}(*json.loads({json.dumps(list(args))!r}))\n"
        "_r = (await _r) if inspect.isawaitable(_r) else _r\n"
        "json.dumps(_r)\n"
    )
    value = run_code(s, code)
    if isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            return value
    return value


def capture(s, pose, folder, name):
    """one frame from a pose through VerifyKit, returns its JSON answer."""
    args = {"location": pose["location"], "rotation": pose["rotation"], "fov": pose["fov"],
            "mode": "Lit", "width": pose["width"], "height": pose["height"], "name": name,
            "out_dir": str(folder)}
    _, fr = kitmcp.tool(s, VK_TOOLSET, "capture_pose", args, {"steps": []}, time.monotonic)
    return fr


def gpu_memory_mb():
    """(used, total) video memory in MB for the whole card, read with nvidia-smi."""
    q = ["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"]
    r = subprocess.run(q, capture_output=True, text=True)
    used, total = (int(v) for v in r.stdout.strip().splitlines()[0].split(","))
    return used, total


def stamp():
    return time.strftime("%Y%m%dT%H%M%S")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "py":
        with session() as s:
            print(run_code(s, Path(sys.argv[2]).read_text(encoding="utf-8")))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    os.environ.setdefault("MSYS_NO_PATHCONV", "1")
    sys.exit(main())
