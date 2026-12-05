"""runs cover_fixture_probe.py inside the kit's MCP editor, which has a window, so the grass gets a camera.

    python tools/site2sim-ue/probes/cover_fixture_mcp.py <fixture dir> <level> [--timeout-sec 1200]
opens the editor with `uekit.py editor` (refused while any unreal runs), hands the probe to it over MCP,
waits for the probe's sentinel, stops the editor, then judges the dump with cover_judge.py. env
UEKIT_UPROJECT names the project, as for every kit verb. one line at the end: PASS|FAIL cover fixture.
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

SCRIPT = """import os, runpy
os.environ.update({env!r})
runpy.run_path({probe!r}, run_name="cover_probe")
"probe started"
"""


def kit(*args):
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "ue-kit" / "uekit.py"), *args],
                       capture_output=True, text=True, env={**os.environ, "MSYS_NO_PATHCONV": "1"})
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-300:])
    return r.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fixture")
    ap.add_argument("level")
    ap.add_argument("--timeout-sec", type=float, default=1200.0)
    a = ap.parse_args()
    fx = Path(a.fixture).resolve()
    dump, sentinel = fx / "dump.json", fx / "sentinel.json"
    for p in (dump, sentinel):
        p.unlink(missing_ok=True)
    cfg = uekit.load_config()
    mod = kitmcp.load_client_module(uekit.find_engine(cfg["uproject_path"]))
    url = kitmcp.url_for(cfg["mcp_ports"]["editor"], cfg)
    if kitmcp.answers(mod, url, cfg["mcp"]["probe_timeout_sec"]):
        print("FAIL cover fixture - an editor already answers on the MCP port, not using it")
        return 1
    if kit("editor") != 0:
        print("FAIL cover fixture - the editor did not start")
        return 1
    note = None
    try:
        env = {"S2S_FIXTURE": str(fx), "S2S_LEVEL": a.level, "S2S_DUMP": str(dump),
               "UEKIT_SENTINEL": str(sentinel), "S2S_STAY": "1"}
        script = {"content": SCRIPT.format(env=env, probe=str(HERE / "cover_fixture_probe.py")),
                  "language": "Python"}
        rec = {"steps": []}
        with kitmcp.Session(mod, url, cfg["mcp"]["timeout_sec"]) as s:
            py = cfg["verify_kit"]["python_toolset"]
            _, said = kitmcp.tool(s, py, "execute_python", {"script": script}, rec, time.monotonic)
        print(f"probe: {said}")
        t = time.monotonic()
        while not sentinel.is_file() and time.monotonic() - t < a.timeout_sec:
            time.sleep(5)
        if not sentinel.is_file():
            note = f"no sentinel in {a.timeout_sec:.0f} s"
    finally:
        kit("editor", "--stop")
    if note:
        print(f"FAIL cover fixture - {note}")
        return 1
    sent = json.loads(sentinel.read_text(encoding="utf-8"))
    print(sent["note"])
    import cover_judge

    return cover_judge.main(["fixture", str(fx), str(dump)])


if __name__ == "__main__":
    sys.exit(main())
