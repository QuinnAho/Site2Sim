#!/usr/bin/env python3
"""site2sim's own unreal verbs, on top of the generic kit. standard library only, but the scatter line,
which needs numpy and pillow.

build <package> --level <path> [--steps a,b] [--scatter-params json]: run the Site2SimBuild steps on a site
    package. when build.json has a scatter block, an editor process then runs the scatter graph and saves it.
    the build fails when the steps that ran are not this checkout's own.
build, check and frames take --project <uproject> to work in another checkout's project (env UEKIT_UPROJECT),
    so a worktree builds its own plugin code in the main checkout's project, which holds the installed packs.
check <package> --level <path> [--tuning json] [--scatter-repeat dump] [--trees-repeat dump]: read the
    built level back in a second process and judge it against the package's unreal/checkpoints.json,
    the scatter's instances against its masks and the trees against the tree table.
frames <package> --level <path> --poses <poses.json> --out <folder> [--route r] [--suffix s] [--ev100 e]
    [--ray-tracing on|off] [--wait-sec n] [--cvar 'name value']...: open an editor, load the level, let its
    textures stream in, take each pose once to warm it and once for real through a named capture route, and
    stop the editor. a frame fails when it is blank or clips past s2sue.json's white and black limits.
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
from site2sim_build import (  # noqa: E402
    cover_rules,
    ground_rules,
    light_rules,
    tuning,
    tuning_override,
)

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


# grass grows only near a view that draws, and the kit's editor draws its viewport only when asked. so for
# grass frames the viewport is made realtime, set to the pose, and the grass components on the landscape are
# counted until they hold
GRASS_VIEW = """import unreal
def _view(loc, rot):
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_set_viewport_realtime(True)
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(
        unreal.Vector(*loc), unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1]))
    n = 0
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if isinstance(a, unreal.LandscapeProxy):
            n += len(a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent))
    return n
_view({loc!r}, {rot!r})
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


def wants_generate(build, steps):
    """the scatter graph runs after a build that made it: build.json has a scatter block and the steps
    are the default ones or name step_scatter."""
    return bool(build.get("scatter")) and (not steps or "step_scatter" in steps.split(","))


def generate_args(cfg, level, params):
    a = ["run", str(ROOT / cfg["generate_runner"]), "--form", "editor", "--no-progress-sec",
         str(cfg["no_progress_sec"]), "--timeout-sec", str(cfg["timeout_sec"]), "--env", f"S2S_LEVEL={level}"]
    return a + (["--env", f"S2S_SCATTER_PARAMS={params}"] if params else [])


def own_code(cfg, root=ROOT):
    """the build steps' folder in the checkout that runs this verb."""
    return Path(root, cfg["build_runner"]).parent / "site2sim_build"


def same_folder(a, b):
    return os.path.normcase(str(Path(a).resolve())) == os.path.normcase(str(Path(b).resolve()))


def check_code_from(info_path, want):
    """the runner wrote where its steps were imported from. a build from another checkout's plugin is a
    build of the wrong code, so it fails (a worktree builds in the main checkout's project)."""
    info = load(info_path) if Path(info_path).is_file() else None
    if not info or not info.get("code_from"):
        raise Fail("the build runner did not say where its steps came from")
    if not same_folder(info["code_from"], want):
        raise Fail(f"the build ran the steps in {info['code_from']}, not this checkout's {want}")
    return info["code_from"]


def do_build(args, cfg, run_dir, rec):
    code_info = run_dir / "code_from.json"
    env = {"S2S_PACKAGE": str(Path(args.package).resolve()), "S2S_LEVEL": args.level,
           "S2S_CODE_FROM_OUT": str(code_info)}
    if args.steps:
        env["S2S_STEPS"] = args.steps
    if getattr(args, "tuning", None):
        env["S2S_TUNING"] = args.tuning
    line = uekit_call(cfg, run_args(cfg, cfg["build_runner"], env), rec)
    rec["code_from"] = check_code_from(code_info, own_code(cfg))
    if not wants_generate(load(Path(args.package) / "unreal" / "build.json"), args.steps):
        return line
    # a PCG graph runs only in a ticking editor, so the scatter is generated by its own editor process
    gen = uekit_call(cfg, generate_args(cfg, args.level, args.scatter_params), rec)
    if "scatter generate failed" in gen:
        raise Fail(gen)
    return f"{line}; {gen}"


def scatter_line(build, cfg, dump_path, pkg_dir, repeat_path):
    """the judge's verdict on the instances the read-back dumped, against the package's masks."""
    import scatter_judge as SJ  # numpy and pillow, needed only when a package has a scatter block

    dump = load(dump_path)
    again = load(repeat_path) if repeat_path else None
    plants = {"on": bool(tuning.SCATTER_PLANTS and build.get("ground_cover")),
              "replaced": list(tuning.SCATTER_PLANTS_REPLACES),
              "grass_drawn": list(cover_rules.grass_groups_wanted(
                  tuning.GRASS_GROUPS, tuning.GRASS_LEAF_LITTER, tuning.GRASS_LEAF_LITTER_GROUP)
                  if tuning.SCATTER_GRASS else ())}
    ok, line = SJ.judge(dump, SJ.load_package(pkg_dir), cfg["scatter"], again, plants)
    return ok, line


def weights_line(build, cfg, weights_dir, pkg_dir):
    """the full weight judge's verdict on the merged weights the read-back wrote, against the masks."""
    import weights_judge as WJ  # numpy and pillow

    masks, merged = WJ.load(weights_dir, pkg_dir, build.get("paint_layers", []),
                            build["landscape"]["vertices"])
    return WJ.judge(masks, merged, cfg["weight_tol_255"])


def trees_line(cfg, dump_path, pkg_dir, repeat_path):
    """the trees judge's verdict on the instances the read-back dumped, against the package's tree table."""
    import trees_judge as TJ  # numpy, needed only when a package has a trees block with assets

    again = load(repeat_path) if repeat_path else None
    return TJ.judge(load(dump_path), TJ.load_package(pkg_dir), cfg["trees"], again)


def wants_trees(build):
    """build.json 0.6.0 names the tree assets, and then the trees are checked. a 0.5.0 package is not."""
    return bool((build.get("trees") or {}).get("assets"))


def ground_want(cfg, build, t=tuning):
    """what the material line holds the ground material to: s2sue.json's surface rules, plus the noise and
    wet textures the tuning's switches turn on, and the wet texture's size from build.json."""
    want = {**cfg["ground_material"], "extra": ground_rules.extra_textures(t)}
    if t.GROUND_WET and build.get("wet"):
        want["wet"] = {"name": t.WET_TEXTURE_NAME, "width": build["wet"]["width"],
                       "height": build["wet"]["height"]}
    return want


def exposure_want(t=tuning):
    """how the build held the exposure, from its tuning: what the light judge wants of the volume."""
    if t.EXPOSURE_MODE not in light_rules.EXPOSURE_MODES:
        raise Fail(f"EXPOSURE_MODE {t.EXPOSURE_MODE!r} is not one of {', '.join(light_rules.EXPOSURE_MODES)}")
    return {"mode": t.EXPOSURE_MODE, "min_ev100": t.EXPOSURE_AUTO_MIN_EV100,
            "max_ev100": t.EXPOSURE_AUTO_MAX_EV100}


def apply_tuning(text, t=tuning):
    """the build's own --tuning on this process's tuning, as the build runner does it: set the names,
    then work out the derived ones (the light preset). the check reads the tuning the level was built with,
    not the file's defaults. returns the names set."""
    try:
        overrides = tuning_override.parse(text)
        done = tuning_override.apply(t, overrides)
    except ValueError as e:
        raise Fail(f"--tuning: {e}") from e
    tuning_override.derive(t, overrides)
    return done


def do_check(args, cfg, run_dir, rec):
    rec["tuning_set"] = apply_tuning(getattr(args, "tuning", None))
    pkg = Path(args.package).resolve()
    build = load(pkg / "unreal" / "build.json")
    if "checkpoints" not in build:
        raise Fail("build.json has no checkpoints block, process the package again")
    cps_path = pkg / build["checkpoints"]["file"]
    out = run_dir / "readback.json"
    weights_dir = run_dir / "weights"
    weights_dir.mkdir(parents=True, exist_ok=True)
    env = {"S2S_CHECKPOINTS": str(cps_path), "S2S_LEVEL": args.level, "S2S_READBACK_OUT": str(out),
           "S2S_WEIGHTS_OUT": str(weights_dir)}
    dump = run_dir / "scatter_dump.json"
    if build.get("scatter"):
        env["S2S_SCATTER_OUT"] = str(dump)
    trees_dump = run_dir / "trees_dump.json"
    if wants_trees(build):
        env["S2S_TREES_OUT"] = str(trees_dump)
        env["S2S_TREES_VARIANTS"] = json.dumps({a["variant"]: a["path"] for a in build["trees"]["assets"]})
    uekit_call(cfg, run_args(cfg, cfg["readback_script"], env), rec)
    drop = cfg["start_drop_cm"] if "start" in build else None
    paint = build.get("paint_layers", [])
    # build.json 0.4.0 names a surface per paint layer, and then the ground material is checked too
    ground = (paint, ground_want(cfg, build)) if any(p.get("surface") for p in paint) else None
    rb = load(out)
    # the light line is judged when the level holds what the light step made
    tagged = (rb.get("light") or {}).get("tagged")
    light = light_rules.preset(tuning.LIGHT_PRESETS, tuning.LIGHT_PRESET) if tagged else None
    fails, facts, nums = J.judge(load(cps_path), rb, build["landscape"]["vertices"],
                                 cfg["height_tol_steps"], cfg["weight_tol_255"], drop, ground, light,
                                 exposure_want())
    nums["light"] = rb.get("light")
    # every vertex of every paint layer against the masks, beside the 20 point weight line
    ok, line, wnums = weights_line(build, cfg, weights_dir, pkg)
    nums["full_weights"] = {"line": line, **wnums}
    (fails if not ok else facts).insert(0, line)
    if build.get("scatter"):
        # the judge needs a second build's dump for its repeat rule, and fails without one on purpose
        ok, line = scatter_line(build, cfg, dump, pkg, args.scatter_repeat)
        nums["scatter"] = {"line": line, "dump": str(dump), "repeat": args.scatter_repeat,
                           "components": (rb.get("scatter") or {}).get("components")}
        (fails if not ok else facts).insert(0, line)
    if wants_trees(build):
        ok, line = trees_line(cfg, trees_dump, pkg, args.trees_repeat)
        nums["trees"] = {"line": line, "dump": str(trees_dump), "repeat": args.trees_repeat,
                         "read": rb.get("trees")}
        (fails if not ok else facts).insert(0, line)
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


def capture_args(pose, out_dir, route, settle_frames, ray_tracing, suffix="", ev100=None):
    """capture_frame's arguments for a pose: the route by name, and what the view_state route needs. ev100
    holds the exposure for a measurement frame, None leaves the key out so the level's own exposure stays."""
    keys = ("location", "rotation", "fov", "mode", "width", "height")
    return {**{k: pose[k] for k in keys}, "name": pose["name"] + suffix, "out_dir": str(out_dir),
            "route": route, "settle_frames": settle_frames, "ray_tracing": ray_tracing,
            **({} if ev100 is None else {"ev100": ev100})}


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
    # the editor resolves a relative folder from its own, the engine binaries
    out = Path(args.out).resolve()
    frames = []
    try:
        with kitmcp.Session(mod, url, kcfg["mcp"]["timeout_sec"]) as s:
            cvars = cfg["frame_cvars"] + args.cvar
            script = {"content": FRAME_SCRIPT.format(level=args.level, cvars=cvars),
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
                settle = args.settle_frames or cfg["frame_settle_frames"]
                a = capture_args(p, folder, r, settle, rt, suffix, args.ev100)
                return kitmcp.tool(s, vk, "capture_frame", a, rec, time.monotonic)[1]

            # the first capture from a pose asks for its textures, the second sees them streamed in
            for p in poses:
                shot(p, run_dir / "warmup")
            # the warm-up pass also makes the engine set a material's usage flag (grass on a fab material it
            # was never instanced with) and compile it, minutes on a cold start: --wait-sec waits that out
            time.sleep(args.wait_sec or cfg["frame_settle_sec"])
            grass = rec.setdefault("grass_counts", {})

            def grow(p):
                """the view held on the pose until its grass components hold, or --grass-wait-sec passes."""
                loc = [p["location"][k] for k in "xyz"]
                rot = [p["rotation"][k] for k in ("pitch", "yaw", "roll")]
                t0, counts = time.monotonic(), []
                while time.monotonic() - t0 < args.grass_wait_sec:
                    _, n = kitmcp.tool(s, py, "execute_python",
                                       {"script": {"content": GRASS_VIEW.format(loc=loc, rot=rot),
                                                   "language": "Python"}}, rec, time.monotonic)
                    counts.append(int(n))
                    if J.grass_settled(counts, cfg["grass_still_polls"]):
                        break
                    time.sleep(cfg["grass_poll_sec"])
                # the grass meshes' textures are asked for only once the grass is there. shot sooner, a near
                # blade draws its lowest mips: a flat grey card with no cut-out
                time.sleep(cfg["grass_stream_sec"])
                grass[p["name"]] = {"counts": counts, "sec": round(time.monotonic() - t0, 1)}

            for p in poses:
                if args.grass_wait_sec:
                    grow(p)
                frames.append(shot(p, out, args.suffix))
    finally:
        uekit_call(cfg, ["editor", "--stop"], rec)
    rec["metrics"] = {"frames": frames, "editor": uekit_line, "grass": rec.get("grass_counts")}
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
        p.add_argument("--project", help="a .uproject to build in instead of this checkout's, e.g. the main "
                                         "checkout's from a worktree. sets env UEKIT_UPROJECT for the kit")
        if v == "build":
            p.add_argument("--steps", help="comma separated build steps, default all")
            p.add_argument("--tuning", help="a JSON object of tuning names this build sets, e.g. "
                                            "'{\"SCATTER_GRASS\": true}'. tuning.py's defaults stay")
            p.add_argument("--scatter-params", help="a JSON object of scatter graph parameters to set on the "
                                                    "volume before it runs, for a scratch build")
        if v == "check":
            p.add_argument("--tuning", help="the JSON object of tuning names the level was built with, the "
                                            "same text build took. the light judge and plants read it")
            p.add_argument("--scatter-repeat",
                           help="the scatter dump of an earlier check of a build with the same seed, "
                                "for the judge's repeat rule")
            p.add_argument("--trees-repeat",
                           help="the trees dump of an earlier check of a build with the same seed, for the "
                                "trees judge's repeat rule")
        if v == "frames":
            p.add_argument("--poses", required=True)
            p.add_argument("--out", required=True)
            p.add_argument("--route", help="capture route by name, default s2sue.json's frame_route")
            p.add_argument("--suffix", default="", help="added to each frame's file name, e.g. __light")
            p.add_argument("--settle-frames", type=int,
                           help="run-up frames before each shot, default s2sue.json's frame_settle_frames. "
                                "grass grows near the view over these frames")
            p.add_argument("--wait-sec", type=float,
                           help="seconds between the warm-up pass and the frames, default s2sue.json's "
                                "frame_settle_sec")
            p.add_argument("--grass-wait-sec", type=float, default=0.0,
                           help="before each frame, hold a realtime view on the pose until the landscape's "
                                "grass components hold, at most this long. 0 skips it")
            p.add_argument("--cvar", action="append", default=[],
                           help="a console variable set after s2sue.json's frame_cvars, e.g. "
                                "'grass.Enable 0' for the frames before the grass. repeat for more")
            p.add_argument("--ev100", type=float,
                           help="hold this exposure for a measurement frame, default the level's own")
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
        if getattr(args, "project", None):
            # checked here, then handed on: the kit verbs this runs and its own config read both take it
            uekit.use_project({}, args.project)
            os.environ[uekit.PROJECT_ENV] = str(Path(args.project).resolve())
        rec["project"] = os.environ.get(uekit.PROJECT_ENV)
        verbs = {"build": do_build, "check": do_check, "frames": do_frames, "view": do_view}
        note = verbs[args.verb](args, cfg, run_dir, rec)
        ok = True
    except Fail as e:
        ok, note = False, str(e)
    except kitmcp.McpFail as e:
        ok, note = False, f"mcp: {e}"
    except uekit.Refuse as e:
        ok, note = False, f"kit refused: {e}"
    except (OSError, ValueError, KeyError) as e:
        ok, note = False, f"setup error: {type(e).__name__}: {e}"
    dur = time.monotonic() - t0
    rec.update(durationSec=round(dur, 2), passed=ok, note=note)
    (run_dir / "run.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    print(f"{'PASS' if ok else 'FAIL'} s2sue {args.verb} ({dur:.1f}s) - {note}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
