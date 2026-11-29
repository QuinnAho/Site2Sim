#!/usr/bin/env python3
"""lane v1's host side helpers, on top of x4's. standard library only.

x4common gives the MCP session, run_code, capture and nvidia-smi. this adds v1's tuning, run folder, a
call_engine that imports step files from this folder, the pack hashes and a video memory sampler.
"""
import hashlib
import json
import subprocess
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "x4"))
import x4common as X  # noqa: E402

session = X.session
run_code = X.run_code
capture = X.capture
gpu_memory_mb = X.gpu_memory_mb
stamp = X.stamp


def tuning():
    return json.loads((HERE / "v1.json").read_text(encoding="utf-8"))


def out_dir():
    d = ROOT / tuning()["runs_dir"]
    d.mkdir(parents=True, exist_ok=True)
    return d


def write_json(name, data):
    p = out_dir() / name
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return p


def call_engine(s, module, func, *args):
    """call module.func(*args) inside the editor, module from this folder. args and reply are JSON."""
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


def hash_tree(folder):
    """{relative path: sha256} for every file under folder."""
    folder = Path(folder)
    out = {}
    for p in sorted(folder.rglob("*")):
        if p.is_file():
            out[p.relative_to(folder).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def pack_unchanged():
    """(ok, differences) of the pack copy against the hashes taken after the copy."""
    t = tuning()
    want = json.loads((ROOT / t["pack_hashes"]).read_text(encoding="utf-8"))
    have = hash_tree(ROOT / t["pack_dir"])
    diff = sorted(k for k in set(want) | set(have) if want.get(k) != have.get(k))
    return not diff, diff


class VramSampler:
    """samples the card's used video memory with nvidia-smi once a second, in a thread."""

    def __init__(self, period=1.0):
        self.period = period
        self.samples = []
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        q = ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"]
        while not self._stop.is_set():
            r = subprocess.run(q, capture_output=True, text=True)
            try:
                self.samples.append(int(r.stdout.strip().splitlines()[0]))
            except (ValueError, IndexError):
                pass
            self._stop.wait(self.period)

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._t.join(5)

    @property
    def peak(self):
        return max(self.samples) if self.samples else None
