#!/usr/bin/env python3
"""site2sim's own unreal verbs, on top of the generic kit. standard library only.

build <package> --level <path> [--steps a,b]: run the Site2SimBuild steps on a site package.
check <package> --level <path>: read the built level back in a second process and judge it against
    the package's unreal/checkpoints.json.
frames <package> --level <path> --poses <poses.json> --out <folder> [--route r] [--suffix s]
    [--ray-tracing on|off]: open an editor, load the level, let its textures stream in, take each pose
    once to warm it and once for real through a named capture route, and stop the editor. a frame fails
    when it is blank or clips past s2sue.json's white and black limits.
view <pose> --poses <poses.json>: move the perspective view of an editor already running with its MCP
    server to a named pose. unreal 5.9 keeps a level's saved view where python cannot set it, so this is
    how a person gets put above the site.
each verb leaves a run record under .runs/ and ends on one line: PASS|FAIL s2sue <verb> (time) - note.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import judge as J

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools" / "ue-kit"))
# the build plugin's pure parts: the light preset the light line is judged against
sys.path.insert(0, str(ROOT / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"))
import kitmcp  # noqa: E402
import uekit  # noqa: E402
from site2sim_build import light_rules, tuning  # noqa: E402

# loads the level with every world partition actor, then sets the console variables. execute_python
# returns the last expression and allows only top level imports
FRAME_SCRIPT = """import unreal
def _load(path, cvars):
    if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(path):
        return "load_level failed"
    descs = unreal.WorldPartitionBlueprintLibrary.get_actor_descs() or []
    guids = [d.get_editor_property("guid") for d in descs]
    if guids:
        unreal.WorldPartitionBlueprintLibrary.load_actors(guids)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for c in cvars:
        unreal.SystemLibrary.execute_console_command(world, c)
    return f"loaded {{len(guids)}} actor descs"
_load({level!r}, {cvars!r})
"""


class Fail(Exception):
    pass


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def uekit_call(cfg, args, rec):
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
    return uekit_call(cfg, run_args(cfg, cfg["build_runner"], env), rec)


def do_check(args, cfg, run_dir, rec):
    pkg = Path(args.package).resolve()
    build = load(pkg / "unreal" / "build.json")
    if "checkpoints" not in build:
        raise Fail("build.json has no checkpoints block, process the package again")
    cps_path = pkg / build["checkpoints"]["file"]
    out = run_dir / "readback.json"
    env = {"S2S_CHECKPOINTS": str(cps_path), "S2S_LEVEL": args.level, "S2S_READBACK_OUT": str(out)}
    uekit_call(cfg, run_args(cfg, cfg["readback_script"], env), rec)
    drop = cfg["start_drop_cm"] if "start" in build else None
    paint = build.get("paint_layers", [])
    # build.json 0.4.0 names a surface per paint layer, and then the ground material is checked too
    ground = (paint, cfg["ground_material"]) if any(p.get("surface") for p in paint) else None
    rb = load(out)
    # the light line is judged when the level holds what the light step made
    tagged = (rb.get("light") or {}).get("tagged")
    light = light_rules.preset(tuning.LIGHT_PRESETS, tuning.LIGHT_PRESET) if tagged else None
    fails, facts, nums = J.judge(load(cps_path), rb, build["landscape"]["vertices"],
                                 cfg["height_tol_steps"], cfg["weight_tol_255"], drop, ground, light)
    nums["light"] = rb.get("light")
    rec["metrics"] = nums
    if fails:
        raise Fail("; ".join(fails))
    return ", ".join(facts)


VIEW_SCRIPT = """import unreal
unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(
    unreal.Vector({x}, {y}, {z}), unreal.Rotator(roll={roll}, pitch={pitch}, yaw={yaw}))
"moved the view"
"""


def do_view(args, cfg, run_dir, rec):
    pose = next((p for p in load(args.poses)["poses"] if p["name"] == args.pose), None)
    if pose is None:
        raise Fail(f"no pose {args.pose!r} in {args.poses}")
    kcfg = uekit.load_config()
    mod = kitmcp.load_client_module(uekit.find_engine(kcfg["uproject_path"]))
    url = kitmcp.url_for(kcfg["mcp_ports"]["editor"], kcfg)
    loc, rot = pose["location"], pose["rotation"]
    script = {"content": VIEW_SCRIPT.format(**loc, **rot), "language": "Python"}
    with kitmcp.Session(mod, url, kcfg["mcp"]["timeout_sec"]) as s:
        py = kcfg["verify_kit"]["python_toolset"]
        _, said = kitmcp.tool(s, py, "execute_python", {"script": script}, rec, time.monotonic)
    return f"{said}: {args.pose} at {loc}, {rot}"


def capture_args(pose, out_dir, route, settle_frames, ray_tracing, suffix=""):
    """capture_frame's arguments for a pose: the route by name, and what the view_state route needs."""
    keys = ("location", "rotation", "fov", "mode", "width", "height")
    return {**{k: pose[k] for k in keys}, "name": pose["name"] + suffix, "out_dir": str(out_dir),
            "route": route, "settle_frames": settle_frames, "ray_tracing": ray_tracing}


def route_used(frames):
    return "+".join(sorted({(f or {}).get("route", "?") for f in frames}))


def do_frames(args, cfg, run_dir, rec):
    poses = load(args.poses)["poses"]
    kcfg = uekit.load_config()
    engine = uekit.find_engine(kcfg["uproject_path"])
    mod = kitmcp.load_client_module(engine)
    url = kitmcp.url_for(kcfg["mcp_ports"]["editor"], kcfg)
    vk, py = kcfg["verify_kit"]["toolset"], kcfg["verify_kit"]["python_toolset"]
    if kitmcp.answers(mod, url, kcfg["mcp"]["probe_timeout_sec"]):
        # an editor this verb did not open may be the owner's, so never use it
        raise Fail("an editor already answers on the MCP port, not using it")
    uekit_line = uekit_call(cfg, ["editor"], rec)
    out = Path(args.out)
    frames = []
    try:
        with kitmcp.Session(mod, url, kcfg["mcp"]["timeout_sec"]) as s:
            script = {"content": FRAME_SCRIPT.format(level=args.level, cvars=cfg["frame_cvars"]),
                      "language": "Python"}
            _, loaded = kitmcp.tool(s, py, "execute_python", {"script": script}, rec, time.monotonic)
            if not str(loaded).startswith("loaded"):
                raise Fail(f"could not load {args.level}: {loaded}")
            time.sleep(cfg["frame_settle_sec"])
            route = args.route or cfg["frame_route"]
            rt = cfg["frame_ray_tracing"] if args.ray_tracing is None else args.ray_tracing == "on"

            def shot(p, folder, suffix=""):
                # a view mode other than lit (collision, depth) only the engine's own tool can render
                r = route if p.get("mode", "Lit") == "Lit" else cfg["frame_mode_route"]
                a = capture_args(p, folder, r, cfg["frame_settle_frames"], rt, suffix)
                return kitmcp.tool(s, vk, "capture_frame", a, rec, time.monotonic)[1]

            # the first capture from a pose asks for its textures, the second sees them streamed in
            for p in poses:
                shot(p, run_dir / "warmup")
            time.sleep(cfg["frame_settle_sec"])
            for p in poses:
                frames.append(shot(p, out, args.suffix))
    finally:
        uekit_call(cfg, ["editor", "--stop"], rec)
    rec["metrics"] = {"frames": frames, "editor": uekit_line}
    # the clipping rule is for lit frames, a collision view is flat colour by design
    fails = []
    for p, f in zip(poses, frames, strict=True):
        lit = p.get("mode", "Lit") == "Lit"
        fails += J.frame_fails([p], [f], cfg["min_pixel_spread"], cfg["frame_white_limit"] if lit else 1.0,
                               cfg["frame_black_limit"] if lit else 1.0)
    if fails:
        raise Fail("; ".join(fails))
    return f"{len(frames)} frames in {out} by route {route_used(frames)}: " + ", ".join(
        f"{p['name']} mean {f['mean']:.0f}" for p, f in zip(poses, frames, strict=True))


def main(argv=None):
    sys.stdout.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="verb", required=True)
    v = sub.add_parser("view")
    v.add_argument("pose")
    v.add_argument("--poses", required=True)
    for v in ("build", "check", "frames"):
        p = sub.add_parser(v)
        p.add_argument("package", help="the site package folder, sites/<id>")
        p.add_argument("--level", required=True, help="the level's content path, /Game/Sites/<id>/<id>")
        if v == "build":
            p.add_argument("--steps", help="comma separated build steps, default all")
        if v == "frames":
            p.add_argument("--poses", required=True)
            p.add_argument("--out", required=True)
            p.add_argument("--route", help="capture route by name, default s2sue.json's frame_route")
            p.add_argument("--suffix", default="", help="added to each frame's file name, e.g. __light")
            p.add_argument("--ray-tracing", choices=["on", "off"],
                           help="the capture's hardware ray tracing, default s2sue.json's frame_ray_tracing")
    args = ap.parse_args(argv)
    cfg = load(HERE / "s2sue.json")
    t0, started = time.monotonic(), datetime.now(UTC)
    stamp = started.strftime("%Y%m%dT%H%M%SZ")
    run_dir = ROOT / cfg["runs_dir"] / f"{stamp}-s2sue-{args.verb}"
    run_dir.mkdir(parents=True, exist_ok=True)
    rec = {"runId": run_dir.name, "verb": args.verb, "package": getattr(args, "package", None),
           "level": getattr(args, "level", None),
           "steps": [],
           "startedUtc": started.isoformat()}
    try:
        if args.verb != "view" and not args.level.startswith("/Game/"):
            # git bash rewrites /Game/... into a windows path unless MSYS_NO_PATHCONV=1 is set
            raise Fail(f"level {args.level!r} is not a /Game/ path (from git bash, set MSYS_NO_PATHCONV=1)")
        verbs = {"build": do_build, "check": do_check, "frames": do_frames, "view": do_view}
        note = verbs[args.verb](args, cfg, run_dir, rec)
        ok = True
    except Fail as e:
        ok, note = False, str(e)
    except kitmcp.McpFail as e:
        ok, note = False, f"mcp: {e}"
    except (OSError, ValueError, KeyError) as e:
        ok, note = False, f"setup error: {type(e).__name__}: {e}"
    dur = time.monotonic() - t0
    rec.update(durationSec=round(dur, 2), passed=ok, note=note)
    (run_dir / "run.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    print(f"{'PASS' if ok else 'FAIL'} s2sue {args.verb} ({dur:.1f}s) - {note}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
