"""The smoke verb: prove the editor, MCP and VerifyKit chain on a level whose answers are known.

A scenario names a level, points with the ground height expected under each, a height limit,
the landscape resolution and poses to capture. judge() holds every rule and is pure.
Standard library only. Engine units throughout: centimetres and degrees.
"""
import json
from pathlib import Path

import kitmcp
from kitmcp import McpFail, Session, answers, read_reply, tool, url_for

# loads the level, then every world partition actor, as reads need them loaded first.
# execute_python returns the last expression, and only allows top level imports.
LOAD_SCRIPT = """import unreal
def _load(path):
    if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(path):
        return "load_level failed"
    try:
        descs = unreal.WorldPartitionBlueprintLibrary.get_actor_descs() or []
    except Exception:
        descs = []
    guids = [d.get_editor_property("guid") for d in descs]
    if guids:
        unreal.WorldPartitionBlueprintLibrary.load_actors(guids)
    return f"loaded {{len(guids)}} actor descs"
_load({level!r})
"""
SCENARIO_KEYS = ("level", "points", "height_tol_cm", "landscape_resolution", "poses")


def read_scenario(path):
    try:
        scn = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise McpFail(f"scenario unreadable: {e}") from None
    missing = [k for k in SCENARIO_KEYS if k not in scn]
    if missing:
        raise McpFail(f"scenario lacks {', '.join(missing)}")
    return scn


def package_of(path):
    return str(path or "").split(".")[0]


def judge(scn, level, summary, traces, frames, min_spread):
    """(fails, facts) from the three tools' answers against the scenario."""
    fails, facts = [], []
    got_level = package_of((summary or {}).get("level"))
    if got_level != package_of(level):
        fails.append(f"loaded level is {got_level or 'unknown'}, want {level}")

    want = scn["landscape_resolution"]
    lands = (summary or {}).get("landscapes") or []
    if not lands:
        fails.append("no landscape in the level")
    else:
        res = list(lands[0].get("resolution") or [])
        if res != [want, want]:
            fails.append(f"landscape resolution {'x'.join(map(str, res)) or 'unknown'}, want {want}")
        else:
            facts.append(f"resolution {want}")

    tol, pts = scn["height_tol_cm"], scn["points"]
    got = (traces or {}).get("points") or []
    if len(got) != len(pts):
        fails.append(f"trace_points answered {len(got)} of {len(pts)} points")
    errs = []
    for p, h in zip(pts, got, strict=False):
        z = (h.get("location") or {}).get("z") if h.get("hit") else None
        errs.append((p["name"], None if z is None else abs(z - p["z_cm"])))
    missed = [n for n, e in errs if e is None]
    off = [(n, e) for n, e in errs if e is not None and e > tol]
    worst = max((e for _, e in errs if e is not None), default=None)
    good = len(errs) - len(missed) - len(off)
    if missed:
        fails.append(f"no ground hit at {', '.join(missed)}")
    if off:
        n, e = max(off, key=lambda x: x[1])
        fails.append(f"heights {good}/{len(pts)} within {tol:g} cm, worst {n} off by {e:.1f} cm")
    elif not missed and errs:
        facts.append(f"{good}/{len(pts)} heights within {tol:g} cm (worst {worst:.1f} cm)")

    if len(frames) != len(scn["poses"]):
        fails.append(f"{len(frames)} of {len(scn['poses'])} frames captured")
    for pose, fr in zip(scn["poses"], frames, strict=False):
        fr = fr or {}
        size = (fr.get("width"), fr.get("height"))
        if size != (pose["width"], pose["height"]):
            want_size = f"{pose['width']}x{pose['height']}"
            fails.append(f"frame {pose['name']} is {size[0]}x{size[1]}, want {want_size}")
        elif (fr.get("spread") or 0) < min_spread:
            fails.append(f"frame {pose['name']} looks blank (spread {fr.get('spread')}, min {min_spread:g})")
        else:
            facts.append(f"frame {pose['name']} {size[0]}x{size[1]} spread {fr['spread']:.1f}")
    return fails, facts


def pose_args(pose, out_dir):
    return {"location": pose["location"], "rotation": pose["rotation"], "fov": pose["fov"],
            "mode": pose["mode"], "width": pose["width"], "height": pose["height"],
            "out_dir": str(out_dir), "name": pose["name"]}


def do_smoke(args, cfg, engine, run_dir, rec, clock, open_editor, stop_editor):
    scn = read_scenario(args.scenario)
    level = args.level or scn["level"]
    mod = kitmcp.load_client_module(engine)  # the seam tests replace
    port = cfg["mcp_ports"]["editor"]
    url = url_for(port, cfg)
    vk, py = cfg["verify_kit"]["toolset"], cfg["verify_kit"]["python_toolset"]
    opened = False
    if not answers(mod, url, cfg["mcp"]["probe_timeout_sec"]):
        if args.no_open:
            raise McpFail(f"no editor answers on port {port} and --no-open was given")
        open_editor()
        opened = True
    rec["metrics"] = {"openedEditor": opened, "level": level}
    try:
        with Session(mod, url, cfg["mcp"]["timeout_sec"]) as s:
            listed = "\n".join(read_reply(s.call("list_toolsets", {}))["texts"])
            if vk not in listed:
                raise McpFail(f"toolset {vk} is not listed")
            script = {"content": LOAD_SCRIPT.format(level=level), "language": "Python"}
            _, loaded = tool(s, py, "execute_python", {"script": script}, rec, clock)
            if not str(loaded).startswith("loaded"):
                raise McpFail(f"could not load {level}: {loaded}")
            _, summary = tool(s, vk, "level_summary", {}, rec, clock)
            pts = scn["points"]
            _, traces = tool(s, vk, "trace_points", {"xs": [p["x_cm"] for p in pts],
                                                     "ys": [p["y_cm"] for p in pts]}, rec, clock)
            frames = [tool(s, vk, "capture_pose", pose_args(p, run_dir / "frames"), rec, clock)[1]
                      for p in scn["poses"]]
    finally:
        if opened:
            stop_editor()
    rec["metrics"].update(summary=summary, traces=traces, frames=frames)
    fails, facts = judge(scn, level, summary, traces, frames, cfg["smoke"]["min_pixel_spread"])
    if fails:
        raise McpFail("; ".join(fails))
    return ", ".join(facts)
