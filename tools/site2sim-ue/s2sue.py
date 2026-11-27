#!/usr/bin/env python3
"""site2sim's own unreal verbs, on top of the generic kit. standard library only.

build <package> --level <path> [--steps a,b]: run the Site2SimBuild steps on a site package.
check <package> --level <path>: read the built level back in a second process and judge it against
    the package's unreal/checkpoints.json.
frames <package> --level <path> --poses <poses.json> --out <folder>: take the poses' frames through the
    kit's smoke verb, which also traces a few checkpoints, and copy them to the out folder.
each verb leaves a run record under .runs/ and ends on one line: PASS|FAIL s2sue <verb> (time) - note.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import judge as J

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


class Fail(Exception):
    pass


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def uekit(cfg, args, rec):
    """run a kit verb, echo its output, and return its last line. fails when the kit fails."""
    argv = [sys.executable, str(ROOT / cfg["uekit"]), *args]
    rec["steps"].append({"command": argv})
    t = time.monotonic()
    r = subprocess.run(argv, capture_output=True, text=True, env={**os.environ, "MSYS_NO_PATHCONV": "1"})
    print(r.stdout, end="")
    line = (r.stdout.strip().splitlines() or [""])[-1]
    rec["steps"][-1].update(exitCode=r.returncode, line=line, seconds=round(time.monotonic() - t, 1))
    if r.returncode != 0:
        raise Fail(f"kit said: {line or r.stderr.strip()[-300:]}")
    return line


def run_args(cfg, script, env):
    a = ["run", str(ROOT / script), "--no-progress-sec", str(cfg["no_progress_sec"]),
         "--timeout-sec", str(cfg["timeout_sec"])]
    for u in cfg["ue_args"]:
        a += ["--ue-arg", u]
    for k, v in env.items():
        a += ["--env", f"{k}={v}"]
    return a


def do_build(args, cfg, run_dir, rec):
    env = {"S2S_PACKAGE": str(Path(args.package).resolve()), "S2S_LEVEL": args.level}
    if args.steps:
        env["S2S_STEPS"] = args.steps
    return uekit(cfg, run_args(cfg, cfg["build_runner"], env), rec)


def do_check(args, cfg, run_dir, rec):
    pkg = Path(args.package).resolve()
    build = load(pkg / "unreal" / "build.json")
    if "checkpoints" not in build:
        raise Fail("build.json has no checkpoints block, process the package again")
    cps_path = pkg / build["checkpoints"]["file"]
    out = run_dir / "readback.json"
    env = {"S2S_CHECKPOINTS": str(cps_path), "S2S_LEVEL": args.level, "S2S_READBACK_OUT": str(out)}
    uekit(cfg, run_args(cfg, cfg["readback_script"], env), rec)
    fails, facts, nums = J.judge(load(cps_path), load(out), build["landscape"]["vertices"],
                                 cfg["height_tol_steps"], cfg["weight_tol_255"])
    rec["metrics"] = nums
    if fails:
        raise Fail("; ".join(fails))
    return ", ".join(facts)


def do_frames(args, cfg, run_dir, rec):
    pkg = Path(args.package).resolve()
    build = load(pkg / "unreal" / "build.json")
    cps = load(pkg / build["checkpoints"]["file"])
    poses = load(args.poses)
    pts = [{"name": p["name"], "x_cm": p["x_cm"], "y_cm": p["y_cm"], "z_cm": p["z_cm"]}
           for p in cps["heights"][:cfg["smoke_points"]]]
    tol = cfg["height_tol_steps"] * cps["height_step_cm"]
    scn = {"level": args.level, "points": pts, "height_tol_cm": tol,
           "landscape_resolution": build["landscape"]["vertices"], "poses": poses["poses"]}
    scn_path = run_dir / "scenario.json"
    scn_path.write_text(json.dumps(scn, indent=2), encoding="utf-8")
    line = uekit(cfg, ["smoke", str(scn_path)], rec)
    smoke = sorted((ROOT / cfg["runs_dir"]).glob("*-uekit-smoke"))[-1]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    copied = []
    for p in poses["poses"]:
        src = smoke / "frames" / f"{p['name']}.png"
        if not src.is_file():
            raise Fail(f"no frame {src.name} in {smoke}")
        shutil.copyfile(src, out / src.name)
        copied.append(str(out / src.name))
    rec["metrics"] = {"frames": copied, "smoke_run": str(smoke)}
    return f"{len(copied)} frames in {out} ({line})"


def main(argv=None):
    sys.stdout.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="verb", required=True)
    for v in ("build", "check", "frames"):
        p = sub.add_parser(v)
        p.add_argument("package", help="the site package folder, sites/<id>")
        p.add_argument("--level", required=True, help="the level's content path, /Game/Sites/<id>/<id>")
        if v == "build":
            p.add_argument("--steps", help="comma separated build steps, default all")
        if v == "frames":
            p.add_argument("--poses", required=True)
            p.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    cfg = load(HERE / "s2sue.json")
    t0, started = time.monotonic(), datetime.now(UTC)
    stamp = started.strftime("%Y%m%dT%H%M%SZ")
    run_dir = ROOT / cfg["runs_dir"] / f"{stamp}-s2sue-{args.verb}"
    run_dir.mkdir(parents=True, exist_ok=True)
    rec = {"runId": run_dir.name, "verb": args.verb, "package": args.package, "level": args.level,
           "steps": [],
           "startedUtc": started.isoformat()}
    try:
        if not args.level.startswith("/Game/"):
            # git bash rewrites /Game/... into a windows path unless MSYS_NO_PATHCONV=1 is set
            raise Fail(f"level {args.level!r} is not a /Game/ path (from git bash, set MSYS_NO_PATHCONV=1)")
        note = {"build": do_build, "check": do_check, "frames": do_frames}[args.verb](args, cfg, run_dir, rec)
        ok = True
    except Fail as e:
        ok, note = False, str(e)
    except (OSError, ValueError, KeyError) as e:
        ok, note = False, f"setup error: {type(e).__name__}: {e}"
    dur = time.monotonic() - t0
    rec.update(durationSec=round(dur, 2), passed=ok, note=note)
    (run_dir / "run.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    print(f"{'PASS' if ok else 'FAIL'} s2sue {args.verb} ({dur:.1f}s) - {note}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
