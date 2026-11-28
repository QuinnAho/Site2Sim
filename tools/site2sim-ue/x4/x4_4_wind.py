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


def block_means(png, block):
    """grey mean of each block x block square. averaging removes the per-pixel noise that nanite foliage
    renders differently every frame, and keeps the motion of leaves and branches."""
    w, h, ct, rows = pixels.decode(png)
    bpp = pixels.BYTES_PER_PIXEL[ct]
    out = []
    for by in range(h // block):
        line = []
        for bx in range(w // block):
            tot = 0
            for y in range(by * block, (by + 1) * block):
                r = rows[y]
                for x in range(bx * block, (bx + 1) * block):
                    o = x * bpp
                    tot += r[o] + r[o + 1] + r[o + 2]
            line.append(tot / (3 * block * block))
        out.append(line)
    return out


def block_diff(png_a, png_b, block, threshold):
    """mean absolute difference of the block means, and the share of blocks that changed by more than
    threshold grey levels."""
    a, b = block_means(png_a, block), block_means(png_b, block)
    d = [abs(x - y) for ra, rb in zip(a, b, strict=True) for x, y in zip(ra, rb, strict=True)]
    return {"blocks": len(d), "mean_abs_diff": round(sum(d) / len(d), 3),
            "changed_share": round(sum(v > threshold for v in d) / len(d), 5)}


# engine side, runs inside the editor

def set_wind(direction, speed, amplitude):
    import unreal

    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    # 5.9 python has no getter for a world subsystem, so find the instance whose outer is this world
    wp = world.get_path_name()
    sub = next((o for o in unreal.ObjectIterator(unreal.DynamicWindSubsystem)
                if o.get_outer() is not None and o.get_outer().get_path_name() == wp), None)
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
    import unreal

    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    t = time.perf_counter()
    wt = unreal.GameplayStatics.get_time_seconds(world)
    answer = await execute_tool(VK, "capture_pose", args)
    rv = answer.get("returnValue") if isinstance(answer, dict) else answer
    info = json.loads(rv) if isinstance(rv, str) else rv
    return {"t_start": t, "t_end": time.perf_counter(), "world_t": wt, **(info or {})}


async def pair(pose, folder, stem, gap):
    import asyncio

    a = await shot(pose, folder, f"{stem}_a")
    await asyncio.sleep(gap)
    b = await shot(pose, folder, f"{stem}_b")
    return {"a": a, "b": b, "gap_sec": round(b["t_start"] - a["t_start"], 3),
            "world_gap_sec": round(b["world_t"] - a["world_t"], 3)}


async def engine_wind(level, cvars, wind, off, pose, wind_dir, clip_dir, gap, clip, waits):
    import asyncio

    load_level(level)
    console(cvars)
    await asyncio.sleep(waits["stream_sec"])
    await shot(pose, wind_dir, "warmup")
    await asyncio.sleep(waits["warm_sec"])
    out = {"blend_on": set_wind(wind["direction"], wind["speed_mps"], wind["amplitude"])}
    await asyncio.sleep(wind["settle_sec"])
    # a capture takes over a second of wall time, so world time is slowed to bring the pair's gap near
    # the asked one. the wind reads the world's delta time, so it slows with it
    console([f"slomo {waits['pair_dilation']}"])
    out["on"] = await pair(pose, wind_dir, "on", gap)
    console(["slomo 1"])
    out["blend_off"] = set_wind(wind["direction"], off["speed_mps"], off["amplitude"])
    # the call alone left the trees moving, so the off pair also uses the plugin's override switches
    console([f"DynamicWind.OverrideSpeed {off['speed_mps']}",
             f"DynamicWind.OverrideAmplitude {off['amplitude']}"])
    await asyncio.sleep(off["settle_sec"])
    console([f"slomo {waits['pair_dilation']}"])
    out["off"] = await pair(pose, wind_dir, "off", gap)
    console(["slomo 1"])
    console(["DynamicWind.OverrideSpeed -1", "DynamicWind.OverrideAmplitude -1"])
    set_wind(wind["direction"], wind["speed_mps"], wind["amplitude"])
    await asyncio.sleep(wind["settle_sec"])
    frames = []
    console([f"slomo {waits['clip_dilation']}"])
    for i in range(clip["frames"]):
        frames.append(await shot(pose, clip_dir, f"clip_{i:02d}"))
        await asyncio.sleep(clip["interval_sec"])
    console(["slomo 1"])
    t0, w0 = frames[0]["t_start"], frames[0]["world_t"]
    out["clip"] = [{"t": round(f["t_start"] - t0, 3), "world_t": round(f["world_t"] - w0, 3),
                    "path": f.get("path")} for f in frames]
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
    ap.add_argument("--judge-only", action="store_true", help="judge the frames of the last run again")
    args = ap.parse_args(argv)
    t = C.tuning()
    near = next(p for p in json.loads((C.out_dir() / "poses.json").read_text(encoding="utf-8"))["poses"]
                if p["name"] == "near")
    wind_dir, clip_dir = C.out_dir() / "wind", C.out_dir() / "clip"
    if args.judge_only:
        res = json.loads((C.out_dir() / "wind.json").read_text(encoding="utf-8"))
    else:
        with C.session() as s:
            res = C.call_engine(s, "x4_4_wind", "engine_wind", f"{t['level']}_{args.count}", t["frame_cvars"],
                                t["wind"], t["wind_off"], near, str(wind_dir), str(clip_dir),
                                t["pair_gap_sec"],
                                t["clip"], t["waits"])
    th, blk = t["changed_threshold"], t["block"]
    for k in ("on", "off"):
        a, b = (open(res[k][x]["path"], "rb").read() for x in ("a", "b"))
        res[k]["foliage"] = frame_diff(a, b, th, True)
        res[k]["whole"] = frame_diff(a, b, th, False)
        res[k]["blocks"] = block_diff(a, b, blk["size"], blk["threshold"])
    clip_paths = [f["path"] for f in res["clip"]]
    res["clip_steps"] = [block_diff(open(p, "rb").read(), open(q, "rb").read(), blk["size"],
                                    blk["threshold"])["mean_abs_diff"]
                         for p, q in zip(clip_paths, clip_paths[1:], strict=False)]
    res["gif"] = stitch_gif(clip_paths, clip_dir / "clip.gif")
    C.write_json("wind.json", res)
    on, off = res["on"]["blocks"], res["off"]["blocks"]
    over = t["sway_over_floor"]
    ok = on["mean_abs_diff"] > over * off["mean_abs_diff"] and on["changed_share"] > off["changed_share"]
    print(json.dumps({k: {m: res[k][m] for m in ("foliage", "whole", "blocks", "gap_sec", "world_gap_sec")}
                      for k in ("on", "off")}, indent=1))
    print(f"{'PASS' if ok else 'FAIL'} x4 wind - {blk['size']} px blocks, wind on: mean diff "
          f"{on['mean_abs_diff']}, changed {on['changed_share']:.2%}; "
          f"wind off: mean diff {off['mean_abs_diff']}, "
          f"changed {off['changed_share']:.2%} (world gaps {res['on']['world_gap_sec']} and "
          f"{res['off']['world_gap_sec']} s), clip {len(clip_paths)} frames")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
