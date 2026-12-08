"""lane gg block 3b: why a grass step rerun draws wrong. loads the level as the frames verb does, holds the
view at a pose until the grass holds, then writes three reads as json under <out>: what the grass
components near the pose are (1), the same after a grass flush (2), and the cover textures and the
ground material's grass output (3). reuses the frames verb's level load and view scripts.

    cd pipeline
    uv run python ../tools/site2sim-ue/probes/gg_rerun_diag.py <level> <poses.json> <pose> <out>
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import s2sue  # noqa: E402
from site2sim_build import tuning as T  # noqa: E402

GROW_LIMIT_SEC, GROW_STILL, POLL_SEC, TAIL_SEC, NEAR_CM = 120.0, 3, 5.0, 25.0, 3000.0

NEAR = """import unreal
import json
def _near(loc, r):
    c = unreal.Vector(*loc)
    out = []
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if not isinstance(a, unreal.LandscapeProxy):
            continue
        for comp in a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent):
            mesh = comp.get_editor_property("static_mesh")
            try:
                idx = list(comp.get_instances_overlapping_sphere(c, r, True))
            except Exception as e:
                idx = []
                err = str(e)[:120]
            else:
                err = ""
            row = {{"mesh": mesh.get_path_name() if mesh else None, "total": comp.get_instance_count(),
                   "near": len(idx), "err": err}}
            if mesh:
                row["height_cm"] = round(mesh.get_bounds().box_extent.z * 2, 1)
            if idx:
                t = comp.get_instance_transform(idx[0], True)
                s = t.scale3d
                row["scale"] = [round(s.x, 3), round(s.y, 3), round(s.z, 3)]
            out.append(row)
    return json.dumps(out)
_near({loc!r}, {r!r})
"""

FLUSH = """import unreal
def _flush():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for c in ("grass.FlushCache", "grass.FlushCache 1"):
        unreal.SystemLibrary.execute_console_command(w, c)
    return "flushed"
_flush()
"""

# the cover textures under the level's step_grass folder and the ground material's grass output
READ = """import unreal
import json
def _read(folder, mat_path):
    eal = unreal.EditorAssetLibrary
    out = {{"textures": [], "grass_output": None}}
    for p in eal.list_assets(folder, True, False):
        t = eal.load_asset(p)
        if isinstance(t, unreal.Texture2D):
            out["textures"].append({{"path": str(p), "srgb": t.get_editor_property("srgb"),
                "compression": str(t.get_editor_property("compression_settings")),
                "filter": str(t.get_editor_property("filter")),
                "mip_gen": str(t.get_editor_property("mip_gen_settings")),
                "size": [t.blueprint_get_size_x(), t.blueprint_get_size_y()]}})
    mat = eal.load_asset(mat_path)
    mel = unreal.MaterialEditingLibrary
    exprs = list(mel.get_material_expressions(mat))
    for e in exprs:
        if isinstance(e, unreal.MaterialExpressionLandscapeGrassOutput):
            go = {{"types": [{{"name": str(g.get_editor_property("name")),
                              "grass_type": g.get_editor_property("grass_type").get_path_name()
                              if g.get_editor_property("grass_type") else None}}
                             for g in e.get_editor_property("grass_types")], "pins": {{}}}}
            for n in mel.get_material_expression_input_names(e):
                srcs = []
                try:
                    for s in mel.get_inputs_for_material_expression(mat, e):
                        srcs.append([type(s).__name__, s.get_editor_property("texture").get_path_name()
                                     if hasattr(s, "get_editor_property") and isinstance(
                                         s, unreal.MaterialExpressionTextureSample) else None])
                except Exception as ex:
                    srcs.append(str(ex)[:100])
                go["pins"][str(n)] = srcs
                break
            out["grass_output"] = go
    out["expression_count"] = len(exprs)
    return json.dumps(out)
_read({folder!r}, {mat!r})
"""


def kit(args):
    r = subprocess.run([sys.executable, str(s2sue.ROOT / "tools" / "ue-kit" / "uekit.py"), *args],
                       capture_output=True, text=True, env={**os.environ, "MSYS_NO_PATHCONV": "1"})
    print((r.stdout.strip().splitlines() or [r.stderr.strip()[-300:]])[-1])
    return r.returncode


def settled(counts):
    return len(counts) >= GROW_STILL and counts[-1] > 0 and len(set(counts[-GROW_STILL:])) == 1


def main():
    level, poses, name, out = sys.argv[1:5]
    pose = next(p for p in json.loads(Path(poses).read_text(encoding="utf-8"))["poses"] if p["name"] == name)
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    cfg = s2sue.uekit.load_config()
    scfg = s2sue.load(HERE.parent / "s2sue.json")
    mod = s2sue.kitmcp.load_client_module(s2sue.uekit.find_engine(cfg["uproject_path"]))
    url = s2sue.kitmcp.url_for(cfg["mcp_ports"]["editor"], cfg)
    if s2sue.kitmcp.answers(mod, url, cfg["mcp"]["probe_timeout_sec"]):
        print("FAIL gg rerun diag - an editor already answers on the MCP port, not using it")
        return 1
    rec = {"steps": []}
    loc = [pose["location"][k] for k in "xyz"]
    rot = [pose["rotation"][k] for k in ("pitch", "yaw", "roll")]
    base = level.rsplit("/", 1)[0]
    if kit(["editor"]) != 0:
        print("FAIL gg rerun diag - the editor did not start")
        return 1
    err = None
    try:
        with s2sue.kitmcp.Session(mod, url, cfg["mcp"]["timeout_sec"]) as s:
            py = cfg["verify_kit"]["python_toolset"]

            def run(code):
                script = {"content": code, "language": "Python"}
                return s2sue.kitmcp.tool(s, py, "execute_python", {"script": script},
                                         rec, time.monotonic)[1]

            print("load:", run(s2sue.FRAME_SCRIPT.format(level=level, cvars=scfg["frame_cvars"])))
            time.sleep(scfg["frame_settle_sec"])
            vk = cfg["verify_kit"]["toolset"]

            def shot(tag):
                a = s2sue.capture_args(pose, out / "frames", scfg["frame_route"], scfg["frame_settle_frames"],
                                       scfg["frame_ray_tracing"], tag)
                return s2sue.kitmcp.tool(s, vk, "capture_frame", a, rec, time.monotonic)[1]

            # the viewport draws, and so grows grass, only once a capture has asked it to (as frames does)
            shot("__warmup")
            time.sleep(scfg["frame_settle_sec"])

            def grow():
                counts, t0 = [], time.monotonic()
                while time.monotonic() - t0 < GROW_LIMIT_SEC:
                    counts.append(int(run(s2sue.GRASS_VIEW.format(loc=loc, rot=rot))))
                    if settled(counts):
                        break
                    time.sleep(POLL_SEC)
                time.sleep(TAIL_SEC)
                return counts

            for tag, pre in (("1_before_flush", None), ("2_after_flush", FLUSH)):
                if pre:
                    print(tag, run(pre))
                counts = grow()
                shot("__" + tag)
                rows = run(NEAR.format(loc=loc, r=NEAR_CM))  # the kit hands back the parsed json
                (out / f"{tag}.json").write_text(json.dumps({"counts": counts, "components": rows}, indent=2),
                                                 encoding="utf-8")
                print(tag, "components", len(rows), "counts tail", counts[-3:])
            mat = f"{base}/step_ground_material/{T.GROUND_MATERIAL_NAME}"
            (out / "3_textures_material.json").write_text(
                json.dumps(run(READ.format(folder=f"{base}/step_grass", mat=mat)), indent=2),
                encoding="utf-8")
    except Exception as ex:  # noqa: BLE001 - what was read is already written
        err = f"{type(ex).__name__}: {str(ex)[:400]}"
        print("ERROR:", err)
    finally:
        kit(["editor", "--stop"])
    print("FAIL gg rerun diag - " + err if err else "PASS gg rerun diag - reads written")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main())
