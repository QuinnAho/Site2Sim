#!/usr/bin/env python3
"""x4 step 4: prove the sway by frames. wind on, two frames a quarter second apart must differ in the
foliage. wind off, two frames the same gap apart must not, and that pair is the noise floor. then a clip.

python tools/site2sim-ue/x4/x4_4_wind.py [--count 1000], with an editor the kit started and step 3's levels.
the frames come from VerifyKit's capture (a scene capture) at the near pose, inside one editor call, so the
editor ticks between frames through asyncio and the gap is measured, not assumed.
writes .runs/x4/wind.json, frames to .runs/x4/wind/ and the clip to .runs/x4/clip/, prints PASS or FAIL.
"""
import argparse
import json
import sys

import x4common as C

sys.path.insert(0, str(C.ROOT / "tools/ue-kit/VerifyKit/Content/Python"))
from verify_kit import pixels  # noqa: E402

VK = "verify_kit.toolset.VerifyKit"


def foliage_mask(rows, bpp):
    """pixels where green leads red and blue, which is the leaves in these frames."""
    mask = []
    for line in rows:
        m = bytearray(len(line) // bpp)
        for i in range(len(m)):
            r, g, b = line[i * bpp], line[i * bpp + 1], line[i * bpp + 2]
            m[i] = 1 if g > r and g > b else 0
        mask.append(m)
    return mask


def frame_diff(png_a, png_b, threshold, use_mask=True):
    """mean absolute difference (0 to 255, over rgb) and the share of pixels whose largest channel change
    passes threshold. over the foliage mask of frame a when use_mask, else over the whole frame."""
    wa, ha, ca, ra = pixels.decode(png_a)
    wb, hb, cb, rb = pixels.decode(png_b)
    if (wa, ha, ca) != (wb, hb, cb):
        raise ValueError("frames differ in size or colour type")
    bpp = pixels.BYTES_PER_PIXEL[ca]
    mask = foliage_mask(ra, bpp) if use_mask else None
    total, n, changed = 0, 0, 0
    for y in range(ha):
        la, lb = ra[y], rb[y]
        for x in range(wa):
            if mask is not None and not mask[y][x]:
                continue
            o = x * bpp
            d = [abs(la[o + k] - lb[o + k]) for k in range(3)]
            total += sum(d)
            n += 1
            changed += max(d) > threshold
    return {"pixels": n, "mean_abs_diff": round(total / (3 * n), 3) if n else None,
            "changed_share": round(changed / n, 5) if n else None}


# engine side, runs inside the editor

def set_wind(direction, speed, amplitude):
    import unreal

    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    sub = unreal.SubsystemBlueprintLibrary.get_world_subsystem(world, unreal.DynamicWindSubsystem)
    if sub is None:
        raise RuntimeError("no DynamicWindSubsystem on the editor world")
    p = unreal.DynamicWindParameters()
    p.set_editor_property("wind_direction", unreal.Vector(*direction))
    p.set_editor_property("wind_speed", speed)
    p.set_editor_property("wind_amplitude", amplitude)
    sub.update_wind_parameters(p)
    return sub.get_blended_wind_amplitude()


def console(cmds):
    import unreal

    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for c in cmds:
        unreal.SystemLibrary.execute_console_command(world, c)


def load_level(level):
    import unreal

    if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(level):
        raise RuntimeError(f"load_level failed for {level}")


async def shot(pose, folder, name):
    import time

    from toolset_registry import execute_tool

    args = {"location": pose["location"], "rotation": pose["rotation"], "fov": pose["fov"],
            "mode": "Lit", "width": pose["width"], "height": pose["height"], "name": name, "out_dir": folder}
    t = time.perf_counter()
    answer = await execute_tool(VK, "capture_pose", args)
    rv = answer.get("returnValue") if isinstance(answer, dict) else answer
    info = json.loads(rv) if isinstance(rv, str) else rv
    return {"t_start": t, "t_end": time.perf_counter(), **(info or {})}


async def pair(pose, folder, stem, gap):
    import asyncio

    a = await shot(pose, folder, f"{stem}_a")
    await asyncio.sleep(gap)
    b = await shot(pose, folder, f"{stem}_b")
    return {"a": a, "b": b, "gap_sec": round(b["t_start"] - a["t_start"], 3)}


async def engine_wind(level, cvars, wind, off, pose, wind_dir, clip_dir, gap, clip, waits):
    import asyncio

    load_level(level)
    console(cvars)
    await asyncio.sleep(waits["stream_sec"])
    await shot(pose, wind_dir, "warmup")
    await asyncio.sleep(waits["warm_sec"])
    out = {"blend_on": set_wind(wind["direction"], wind["speed_mps"], wind["amplitude"])}
    await asyncio.sleep(wind["settle_sec"])
    out["on"] = await pair(pose, wind_dir, "on", gap)
    out["blend_off"] = set_wind(wind["direction"], off["speed_mps"], off["amplitude"])
    await asyncio.sleep(off["settle_sec"])
    out["off"] = await pair(pose, wind_dir, "off", gap)
    set_wind(wind["direction"], wind["speed_mps"], wind["amplitude"])
    await asyncio.sleep(wind["settle_sec"])
    frames = []
    for i in range(clip["frames"]):
        frames.append(await shot(pose, clip_dir, f"clip_{i:02d}"))
        await asyncio.sleep(clip["interval_sec"])
    t0 = frames[0]["t_start"]
    out["clip"] = [{"t": round(f["t_start"] - t0, 3), "path": f.get("path")} for f in frames]
    return out


def stitch_gif(paths, out):
    """a gif from the clip with the pipeline environment's Pillow, if there. returns the path or why not."""
    import subprocess

    code = ("import sys\nfrom PIL import Image\nims=[Image.open(p).convert('P', palette=Image.ADAPTIVE) "
            "for p in sys.argv[2:]]\nims[0].save(sys.argv[1], save_all=True, append_images=ims[1:], "
            "duration=100, loop=0)\n")
    r = subprocess.run(["uv", "run", "--locked", "python", "-c", code, str(out), *map(str, paths)],
                       cwd=C.ROOT / "pipeline", capture_output=True, text=True)
    return str(out) if r.returncode == 0 else f"no gif: {r.stderr.strip()[-200:]}"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=1000)
    args = ap.parse_args(argv)
    t = C.tuning()
    near = next(p for p in json.loads((C.out_dir() / "poses.json").read_text(encoding="utf-8"))["poses"]
                if p["name"] == "near")
    wind_dir, clip_dir = C.out_dir() / "wind", C.out_dir() / "clip"
    with C.session() as s:
        res = C.call_engine(s, "x4_4_wind", "engine_wind", f"{t['level']}_{args.count}", t["frame_cvars"],
                            t["wind"], t["wind_off"], near, str(wind_dir), str(clip_dir), t["pair_gap_sec"],
                            t["clip"], t["waits"])
    th = t["changed_threshold"]
    for k in ("on", "off"):
        a, b = (open(res[k][x]["path"], "rb").read() for x in ("a", "b"))
        res[k]["foliage"] = frame_diff(a, b, th, True)
        res[k]["whole"] = frame_diff(a, b, th, False)
    clip_paths = [f["path"] for f in res["clip"]]
    res["clip_steps"] = [frame_diff(open(p, "rb").read(), open(q, "rb").read(), th, False)["mean_abs_diff"]
                         for p, q in zip(clip_paths, clip_paths[1:], strict=False)]
    res["gif"] = stitch_gif(clip_paths, clip_dir / "clip.gif")
    C.write_json("wind.json", res)
    on, off = res["on"]["foliage"], res["off"]["foliage"]
    over = t["sway_over_floor"]
    ok = ((on["mean_abs_diff"] or 0) > over * (off["mean_abs_diff"] or 0)
          and on["changed_share"] > off["changed_share"])
    print(json.dumps({k: res[k] for k in ("on", "off")}, indent=1)[:3000])
    print(f"{'PASS' if ok else 'FAIL'} x4 wind - foliage on: mean diff {on['mean_abs_diff']}, changed "
          f"{on['changed_share']:.2%} (gap {res['on']['gap_sec']} s); off: mean diff {off['mean_abs_diff']}, "
          f"changed {off['changed_share']:.2%} (gap {res['off']['gap_sec']} s), "
          f"clip {len(clip_paths)} frames")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
