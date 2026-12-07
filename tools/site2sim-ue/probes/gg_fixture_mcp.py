"""lane gg block 1, the patch fixture driven from outside the engine. opens the kit's windowed editor (grass
grows only near a view that draws), builds the fixture through gg_probe.py, takes the frames, measures the
cost, stops the editor, then judges with geometry_judge.py.

    cd pipeline && uv run python ../tools/site2sim-ue/probes/gg_fixture_mcp.py <out dir> <nanite mesh path>
env UEKIT_UPROJECT names the project. the card is polled with nvidia-smi the whole run, and the run stops
past the stop line. the frames look north along the fixture's middle, so the left of a frame is the west.
order: the full map with grass on (proof frames, lit frames), grass.Enable 0 (the flat ground), the cost at
end cull 30, 60 and 100 m and with the grass off, then the half map (west 0, east 1).
--variants '[["label", "/Game/mesh", density per 100 m2], ...]' runs only the full map's checks for each mesh
and density instead, and counts the grass instances the engine built from its LogGrass verbose line.
--routes <routes.json> runs block 2's routes instead: a JSON list of {"label", "varieties": [[mesh,
density per 100 m2], ...], "end_cull_m", "poses": [pose names], "occlusion": bool, "place": mesh or null,
"cost": bool, "check_poses": [pose names judged besides the check pose], "cvars": [console lines set first]}.
the before frames (grass off) come first, then for each route its varieties, the checks, the built
count, the cost row, the visible nanite peaks, the lit frames and a before and after sheet per route.
block 2 part c: the routes file may be {"floor_repeats": n, "routes": [...]} for n floor rows first, and a
route takes "shadow" (false: no dynamic shadow from the grass), "jitter" (the grid's placement jitter),
"checks" (false: cost only) and
"ab_repeats" (n: grass off and on in turn n times each, the measure's proof, judged by gg_cost.proof).
part e: a route may take "start_cull_m", and --surface <scan id> draws that build surface as the ground.
part f: a variety row may be [mesh, density, end_m, jitter]. the routes file may take "exposure_from_ev100"
(a manual exposure matched to the level's own on the bare surface, held over every lit frame), and a route
"colour": {"band_m", "mis", "param", "start", "tries", "target"}, the tile's base colour against the bare
surface's over the ground band_m metres away, and with mis the tint loop (gg_colour).
part h: "colour" may take "steps": {"mis", "param", "values"}, a scalar stepped live with reads at the check
and eye poses and the pick of gg_colour.pick_k left set. every colour read gets its gap, mix and cover, and
every lit frame its dark share.
each cost row keeps its raw GPU profiler captures in logs/profile_<tag>.json and the scene render's passes.
the cost row is the CSV profiler's GPUTime and FrameTime means over 6 s at the check pose with the level
viewport invalidated every tick, and the median of 5 GPU profiler captures (gg_probe.measure).
"""

import argparse
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
X4 = HERE.parent / "x4"
sys.path.insert(0, str(ROOT / "tools" / "ue-kit"))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(X4))
sys.path.insert(0, str(HERE))
import geometry_judge  # noqa: E402
import gg_colour  # noqa: E402
import gg_cost  # noqa: E402
import gg_ground  # noqa: E402
import gg_routes  # noqa: E402
import kitmcp  # noqa: E402
import uekit  # noqa: E402
import x4_5_measure as M  # noqa: E402
import x4_8_memory as MEM  # noqa: E402

LEVEL = "/Game/Sites/_probe/gg_fixture/gg_fixture"
N, QUAD = 127, 100.0
MID_X = 6350.0  # the half map's split: column 63 is 0, 64 is 1, so the cover rises over x 63 to 64 m
TARGET_Y = 6300.0
W, H, FOV = 1280, 768, 90.0
FIXTURE = {"vertices": N, "quad_cm": QUAD, "density_per_100m2": 200.0, "end_cull_m": 60.0,
           "soil_rgb": [0.10, 0.075, 0.05], "level": LEVEL,
           "cvars": ["r.Streaming.FullyLoadUsedTextures 1", "grass.GrassMap.MaxComponentsRendering 16",
                     "grass.MaxCreatePerFrame 64", "grass.Enable 1"]}
CULLS_M = (30.0, 60.0, 100.0)
STOP_MIB = 7800
POLL_SEC = 2.0
GROW_POLL_SEC, GROW_STILL, GROW_LIMIT_SEC = 5.0, 3, 300.0
# after the components hold, their instances and the patch's textures still arrive
GROW_TAIL_SEC = 25.0
OFF_WAIT_SEC = 8.0
DEPTH_SETTLE = 16
LIT_SETTLE = 64
PERF_CVARS = ["t.MaxFPS 0", "r.VSync 0", "t.IdleWhenNotForeground 0"]
WARMUP_SEC, MEASURE_SEC = 5.0, 6.0
PROFILES = 5  # GPU profiler captures after each CSV window, the median is kept
BYTES_PER_INSTANCE = 48
# LandscapeGrass.cpp, the verbose line each built grass component writes: component, mesh, cell, instances
BUILT = re.compile(r"ASYNC GRASS INSTANCES COMPLETE (\S+) (\S+) (-?\d+) (-?\d+) \((\d+)\)")
# a thin pool once reported free room and refused a 12 MB capture mid session (D-068), so a write this big
# must go through before the editor starts. a session writes about 2 to 12 MB per frame
WRITE_PROBE_MIB = 64


def pose(name, y, z, pitch):
    return {"name": name, "location": {"x": MID_X, "y": y, "z": z},
            "rotation": {"pitch": pitch, "yaw": -90.0, "roll": 0.0}, "fov": FOV, "width": W, "height": H}


# the check pose looks at the fixture's middle from 10 m back at 20 degrees down
BACK = 1000.0
CHECK = pose("back10_pitch20", TARGET_Y + BACK, BACK * math.tan(math.radians(20.0)), -20.0)
EYE = pose("eye_1p7m", TARGET_Y + BACK, 170.0, -10.0)
UP60 = pose("up_60m", TARGET_Y + 6000.0 / math.tan(math.radians(60.0)), 6000.0, -60.0)
UP120 = pose("up_120m", TARGET_Y + 12000.0 / math.tan(math.radians(60.0)), 12000.0, -60.0)
POSES = {p["name"]: p for p in (CHECK, EYE, UP60, UP120)}
# the nanite feedback logs a new high-water mark only past the buffer's cap, so a low cap for a few frames
# reads the peak visible clusters and assembly parts at a pose (NaniteFeedback.cpp, NaniteClusterCulling.usf)
PEAK_CAP, PEAK_SEC = 64, 3.0
PEAK_CVARS = {"clusters": "r.Nanite.MaxVisibleClusters", "parts": "r.Nanite.MaxVisibleAssemblyParts"}
PEAK = re.compile(r"Nanite visible (cluster|assembly part) buffer overflow detected\. "
                  r"New high-water mark is (\d+)")
ROUTE_GROW_SEC = 600.0


def maps(out):
    full = np.zeros((N, N, 4), np.uint8)
    full[..., 0], full[..., 3] = 255, 255
    half = full.copy()
    half[:, :64, 0] = 0  # columns are engine x, so columns 0 to 63 are the west half
    Image.fromarray(full, "RGBA").save(out / "map_full.png")
    Image.fromarray(half, "RGBA").save(out / "map_half.png")
    return {"full": "map_full.png", "half": "map_half.png"}


class Card:
    """nvidia-smi every POLL_SEC on a thread: the peak, and a flag past the stop line."""

    def __init__(self):
        # win is the peak since the last route started, so each route gets its own peak
        self.peak, self.win, self.over, self.series, self.stop = 0, 0, False, [], False
        self.t = threading.Thread(target=self.run, daemon=True)

    def read(self):
        r = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True)
        return int(r.stdout.strip().splitlines()[0])

    def run(self):
        t0 = time.monotonic()
        while not self.stop:
            v = self.read()
            self.series.append([round(time.monotonic() - t0, 1), v])
            self.peak = max(self.peak, v)
            self.win = max(self.win, v)
            self.over = self.over or v > STOP_MIB
            time.sleep(POLL_SEC)


def kit(*args):
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "ue-kit" / "uekit.py"), *args],
                       capture_output=True, text=True, env={**os.environ, "MSYS_NO_PATHCONV": "1"})
    line = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-300:]
    print(line)
    return r.returncode


CALL = """import sys, importlib, inspect, json
sys.path.insert(0, {d!r}) if {d!r} not in sys.path else None
_m = importlib.import_module({mod!r}) if {keep!r} else importlib.reload(importlib.import_module({mod!r}))
_r = _m.{fn}(*json.loads({args!r}))
_r = (await _r) if inspect.isawaitable(_r) else _r
json.dumps(_r, default=str)
"""


class Engine:
    def __init__(self, s, cfg, card):
        self.s, self.cfg, self.card, self.rec = s, cfg, card, {"steps": []}
        self.used = set()  # cost tags this session, a tag twice would overwrite the captures
        self.ev = None  # part f: a manual exposure held over every lit frame, None keeps the level's own

    def call(self, folder, mod, fn, *args, keep=True):
        if self.card.over:
            raise RuntimeError(f"the card passed {STOP_MIB} MiB (peak {self.card.peak})")
        code = CALL.format(d=str(folder), mod=mod, keep=keep, fn=fn, args=json.dumps(list(args)))
        t0 = time.monotonic()
        while True:
            try:
                v = kitmcp.tool(self.s, self.cfg["verify_kit"]["python_toolset"], "execute_python",
                                {"script": {"content": code, "language": "Python"}}, self.rec,
                                time.monotonic)[1]
                break
            except kitmcp.McpFail as e:
                if self.cfg["mcp"]["busy_marker"] not in str(e) or time.monotonic() - t0 > 900:
                    raise
                time.sleep(self.cfg["mcp"]["ready_retry_sec"])
        try:
            return json.loads(v) if isinstance(v, str) else v
        except ValueError:
            return v

    def gg(self, fn, *args):
        return self.call(HERE, "gg_probe", fn, *args)

    def grow(self, p, limit=GROW_LIMIT_SEC):
        """the viewport held on the pose until the grass components hold, then the tail wait."""
        t0, counts = time.monotonic(), []
        while time.monotonic() - t0 < limit:
            counts.append(int(self.gg("hold", p)))
            if len(counts) >= GROW_STILL and counts[-1] > 0 and len(set(counts[-GROW_STILL:])) == 1:
                break
            time.sleep(GROW_POLL_SEC)
        time.sleep(GROW_TAIL_SEC)
        return {"counts": counts, "sec": round(time.monotonic() - t0, 1)}

    def lit(self, p, folder, name):
        args = {"location": p["location"], "rotation": p["rotation"], "fov": p["fov"], "width": p["width"],
                "height": p["height"], "name": name, "out_dir": str(folder), "route": "view_state",
                "settle_frames": LIT_SETTLE, "ray_tracing": False, "mode": "Lit"}
        if self.ev is not None:
            args["ev100"] = gg_colour.ev_to_send(self.ev)
        return kitmcp.tool(self.s, self.cfg["verify_kit"]["toolset"], "capture_frame", args, self.rec,
                           time.monotonic)[1]

    def checks(self, out, tag):
        """mask and depth at the check pose, the case for the judge."""
        m = self.gg("mask", CHECK, str(out / "frames" / f"mask_{tag}.png"))
        d = self.gg("depth", CHECK, str(out / "frames" / f"depth_{tag}.f32"), DEPTH_SETTLE)
        print(f"{tag}: mask {m}, depth {d}")
        return {"mask": m["path"], "depth": d["path"], "depth_range_cm": [d["min"], d["max"]],
                "meta": {"width": W, "height": H, "fov": FOV}}

    def log_slice(self, log, cmd):
        off = log.stat().st_size if log.exists() else 0
        self.call(X4, "x4_8_memory", "engine_command", cmd, 3.0)
        return MEM.read_log_from(log, off, 3, 0.5)

    def cost(self, out, log, tag, grow=True, invalidate=True):
        """one cost row at the check pose (block 2 part c): the CSV profiler's FrameTime and GPUTime means
        over MEASURE_SEC with the level viewport invalidated every tick, then GPU profiler captures."""
        if tag in self.used:
            raise RuntimeError(f"the cost tag {tag!r} was already used in this session")
        self.used.add(tag)
        if grow:
            self.grow(CHECK)
        else:
            self.gg("hold", CHECK)
        r = self.gg("measure", CHECK, PERF_CVARS, WARMUP_SEC, MEASURE_SEC, invalidate, PROFILES)
        means = M.csv_means(r.pop("csv_lines")) if r.get("csv") else {}
        raw = r.pop("profiles", [])
        # the raw captures kept on disk (part e), so a breakdown can be read again without a session
        (out / "logs" / f"profile_{tag}.json").write_text(json.dumps(raw, indent=1, default=str),
                                                          encoding="utf-8")
        caps = [gg_cost.profile(c) for c in raw]
        gs = MEM.parse_rhi_resources(self.log_slice(log, "rhi.DumpResourceMemory summary Name=GPUScene"))
        shot = self.gg("viewport_shot", str(out / "frames" / f"viewport_{tag}.png"), 1.0)
        row = {"tag": tag, **means, **{k: r.get(k) for k in ("vram_used_mb", "viewport", "ticks_in_window",
                                                              "wall_sec", "invalidate")},
               "profile_graphics_ms": gg_cost.median_of(caps), "profiles_read": sum(1 for c in caps if c),
               "profile_top": next((c["top"] for c in caps if c), None),
               "profile_scene_ms": gg_cost.median_of(caps, "scene_ms"),
               "profile_passes": gg_cost.median_passes(caps),
               "profile_compute_passes": gg_cost.median_passes(caps, "compute_passes"),
               "gpuscene_mib": gs["shown_mib"], "viewport_png": shot.get("path"),
               "card_route_peak_mib": self.card.win, "card_peak_mib": self.card.peak}
        show = ("tag", "frames", "FrameTime", "GPUTime", "profile_graphics_ms", "viewport", "invalidate",
                "card_route_peak_mib")
        print("cost:", {k: row.get(k) for k in show})
        return row


def built_instances(text):
    """the instances per built grass cell in a log slice, the last build of each cell kept, and the sum."""
    cells = {m.group(1, 2, 3, 4): int(m.group(5)) for m in BUILT.finditer(text)}
    return {"cells": len(cells), "instances": sum(cells.values())}


def variants(e, out, log, vs, res):
    e.gg("console", "log LogGrass Verbose")
    for label, mesh, density in vs:
        off = log.stat().st_size
        print(e.gg("variety", mesh, density))
        g = e.grow(CHECK, GROW_LIMIT_SEC * 2)
        built = built_instances(MEM.read_log_from(log, off, 3, 0.5))
        print(f"{label}: {built}, grow {g}")
        res["cases"].append({"name": label, "want": "cover", "mesh": mesh, "density_per_100m2": density,
                             "built": built, "grow": g, **e.checks(out, label)})
        e.lit(EYE, out / "frames" / "variants", f"{label}__{EYE['name']}")


def peaks(e, log, p):
    """the peak visible nanite clusters and assembly parts at a pose, read from the overflow feedback with the
    caps set low for PEAK_SEC, then the caps put back. a peak under the cap logs nothing, so None."""
    e.gg("hold", p)
    was = {k: e.gg("cvar_int", c) for k, c in PEAK_CVARS.items()}
    off = log.stat().st_size
    for c in PEAK_CVARS.values():
        e.gg("console", f"{c} {PEAK_CAP}")
    time.sleep(PEAK_SEC)
    for k, c in PEAK_CVARS.items():
        e.gg("console", f"{c} {was[k]}")
    text = MEM.read_log_from(log, off, 3, 0.5)
    got = {"clusters": None, "parts": None, "caps_restored": was}
    for m in PEAK.finditer(text):
        k = "clusters" if m.group(1) == "cluster" else "parts"
        got[k] = max(got[k] or 0, int(m.group(2)))
    return got


def grass_off_rows(e, out, log, tags, invalidate=True):
    e.gg("console", "grass.Enable 0")
    time.sleep(OFF_WAIT_SEC)
    rows = [e.cost(out, log, t, grow=False, invalidate=invalidate) for t in tags]
    e.gg("console", "grass.Enable 1")
    return rows


def ab(e, out, log, label, n, first):
    """block 2 part c, the measure's proof: grass off and on in turn, n times each, the on rows regrown. the
    first on row is the route's own cost row. the second off and on also read once without the viewport
    invalidated, the measure part a used."""
    on, off = [first], []
    for kind, tag, inv in gg_routes.ab_plan(label, n):
        if kind == "off":
            off += grass_off_rows(e, out, log, [tag], invalidate=inv)
        else:
            on.append(e.cost(out, log, tag, grow=inv, invalidate=inv))
    return off, on


COLOUR_SETTLE = 16
TINT_WAIT_SEC = 2.0
# part g: a capture right after the grass grows can catch nanite's coarse clusters before their pages stream
# in, and read 2 CIEDE2000 off the settled tile. so a read is taken again until two in a row agree
STEADY_DE, STEADY_READS, STEADY_WAIT_SEC = 1.0, 4, 5.0


def colour_read(e, out, tag, band_m, p=CHECK):
    """part f: the base colour at a pose, kept as raw floats and a png to look at, and its stats over the
    ground between band_m metres from the camera. part g: read until two reads in a row sit within
    STEADY_DE, the last one kept, with the earlier reads' gaps to it in "unsteady"."""
    raw = out / "frames" / "base" / f"base_{tag}.f32"
    raw.parent.mkdir(parents=True, exist_ok=True)
    dist = gg_colour.ground_distance(p["location"]["z"], p["rotation"]["pitch"], p["fov"], p["width"],
                                     p["height"])
    reads = []
    for i in range(STEADY_READS):
        if i:
            time.sleep(STEADY_WAIT_SEC)
        e.gg("base_colour", p, str(raw), COLOUR_SETTLE)
        rgb = gg_colour.read_capture(raw, p["width"], p["height"])
        reads.append({**gg_colour.stats(rgb, gg_colour.band(dist, band_m[0] * 100, band_m[1] * 100)),
                      "far": gg_colour.far_stats(rgb, dist)})
        if i and gg_colour.gap(reads[-2], reads[-1]) <= STEADY_DE:
            break
    Image.fromarray(gg_colour.to_srgb8(rgb), "RGB").save(raw.with_suffix(".png"))
    last = reads[-1]
    steady = len(reads) > 1 and gg_colour.gap(reads[-2], last) <= STEADY_DE
    return {**last, "steady": steady, "unsteady": [gg_colour.gap(r, last) for r in reads[:-1]]}


EV_TRIES, EV_MAX_STOPS, EV_CLOSE_STOPS = 6, 1.5, 0.1


def sky_pair(out, label, pose):
    """part h: the lit frame of a route at a pose against the same pose's before frame, on the sky rows."""
    t = gg_colour.tuning()

    def img(folder):
        return np.asarray(Image.open(out / "frames" / folder / f"{pose}.png").convert("RGB"))

    ratio = gg_colour.sky_ratio(img("before"), img(label), t["sky_share"])
    return {"ratio": ratio, "exposure_held": gg_colour.exposure_held(ratio, t["exposure_tol"])}


def near_band():
    return gg_colour.tuning()["bands_m"]["near"]


def band_mask(p, band_m, name="near"):
    """the pixels of a named band (the tuning's rows), band_m being a route's own near band if it has one."""
    dist = gg_colour.ground_distance(p["location"]["z"], p["rotation"]["pitch"], p["fov"], p["width"],
                                     p["height"])
    return gg_colour.band(dist, *gg_colour.band_cm(name, near=band_m))


def base_raw(out, tag):
    return gg_colour.read_capture(out / "frames" / "base" / f"base_{tag}.f32", W, H)


def mix_read(out, tag, band_m, p=CHECK, surface="surface"):
    """part h: the tile's colour mix against the surface's at a pose, both raw captures read again over the
    band, and whether it meets the targets."""
    mask = band_mask(p, band_m)
    t = gg_colour.tuning()
    got = gg_colour.mix_overlap(gg_colour.region_lab(base_raw(out, tag), mask),
                                gg_colour.region_lab(base_raw(out, surface), mask), t)
    return {**got, "ok": gg_colour.mix_ok(got, t["mix_targets"])}


def judged(out, tag, band_m, p, got, surface):
    """part h: a colour read at a pose with its mean gap, colour mix and cover against the bare surface's
    read at the same pose (surface is that read, its capture tag in "tag")."""
    mask = band_mask(p, band_m)
    rgb, bare = base_raw(out, tag), base_raw(out, surface["tag"])
    far = gg_colour.judge_band(rgb, bare, band_mask(p, None, "far"))
    return {**got, "gap": gg_colour.gap(got, surface),
            "mix": mix_read(out, tag, band_m, p, surface["tag"]),
            "cover": gg_colour.cover(rgb, bare, mask), "far": far}


def dark_read(out, folder, pose, band_m):
    """part h: the dark share of a lit frame's band, the holes under the pile."""
    img = np.asarray(Image.open(out / "frames" / folder / f"{pose}.png").convert("RGB"))
    return gg_colour.dark_share(img, band_mask(POSES[pose], band_m), gg_colour.tuning()["dark_frac"])


def k_steps(e, out, label, c, surfaces):
    """part h: steps a scalar (the hue pull's k) live on the leaf instances, a steady read at the check pose
    and at eye height for each value, then the pick (gg_colour.pick_k) with one extra value between if it
    could lower it. the pick is left set and saved, or the last value when nothing passes."""
    s, t, band_m = c["steps"], gg_colour.tuning(), c.get("band_m") or near_band()
    rows = []

    def step(k):
        got = e.gg("set_scalar", s["mis"], s["param"], k)
        if any(abs(v - k) > 1e-4 for v in got.values()):
            raise RuntimeError(f"{s['param']} did not take {k}: {got}")
        time.sleep(TINT_WAIT_SEC)
        reads = {}
        for p, surface in ((CHECK, surfaces[0]), (EYE, surfaces[1])):
            tag = f"{label}_k{k:g}{'' if p is CHECK else '_eye'}"
            reads[p["name"]] = judged(out, tag, band_m, p, colour_read(e, out, tag, band_m, p), surface)
        rows.append({"k": k, "reads": reads})
        print(f"{label} k {k}:", {n: {x: v[x] for x in ("rgb", "gap", "mix", "cover", "steady")}
                                  for n, v in reads.items()}, flush=True)

    for k in s["values"]:
        step(k)
    pick = gg_colour.pick_k(rows, t["mix_targets"], t["gap_max"])
    extra = gg_colour.between_k(rows, pick)
    if extra is not None:
        step(extra)
        pick = gg_colour.pick_k(rows, t["mix_targets"], t["gap_max"])
    use = pick if pick is not None else s["values"][-1]
    if use != rows[-1]["k"]:
        e.gg("set_scalar", s["mis"], s["param"], use)
    return {"steps": rows, "pick": pick, "set": use, "saved": e.gg("save_assets", s["mis"]), "band_m": band_m}


def exposure(e, out, ev0):
    """part f: the manual exposure that matches the level's own on the bare surface at the check pose, in
    held steps from ev0. held for every lit frame after, so before and after share it."""
    d = out / "frames" / "exposure"

    def y(name):
        e.lit(CHECK, d, name)
        return gg_colour.luminance(np.asarray(Image.open(d / f"{name}.png").convert("RGB")))

    e.ev = None
    want = y("auto")
    steps, e.ev = [], ev0
    for i in range(EV_TRIES):
        got = y(f"ev_{i}")
        steps.append([e.ev, round(got, 5)])
        if abs(math.log2(max(got, 1e-9) / want)) < EV_CLOSE_STOPS:
            break
        e.ev = gg_colour.ev_step(e.ev, got, want, EV_MAX_STOPS)
    e.ev = min(steps, key=lambda s: abs(math.log2(max(s[1], 1e-9) / want)))[0]
    row = {"auto_y": round(want, 5), "steps": steps, "ev100": e.ev, "ev100_sent": gg_colour.ev_to_send(e.ev)}
    print("exposure:", row, flush=True)
    return row


def colour(e, out, label, c, surfaces):
    """part f: the tile's base colour against the surface's (surfaces: the check pose's read and the eye
    pose's). with mis, the tint loop: the first step is the
    rule (the neutral tint times the surface's mean over the tile's), then secant steps, until the gap is at
    or under the target or the tries run out. the best tint is set and saved on the instances. part h: with
    steps, k_steps instead."""
    if c.get("steps"):
        return k_steps(e, out, label, c, surfaces)
    band_m, surface = c.get("band_m") or near_band(), surfaces[0]
    first = colour_read(e, out, f"{label}_t0", band_m)
    tries = [{"tint": c.get("start"), **judged(out, f"{label}_t0", band_m, CHECK, first, surface)}]
    print(f"{label} colour t0:", tries[-1], flush=True)
    if c.get("mis"):
        hist = [(c["start"], first["rgb"])]
        for i in range(1, c.get("tries", 6) + 1):
            if tries[-1]["gap"] <= c.get("target", 5.0):
                break
            t = gg_colour.next_tint(hist, surface["rgb"])
            e.gg("set_vector", c["mis"], c["param"], t + [0.0])
            time.sleep(TINT_WAIT_SEC)
            got = colour_read(e, out, f"{label}_t{i}", band_m)
            hist.append((t, got["rgb"]))
            tries.append({"tint": t, **got, "gap": gg_colour.gap(got, surface),
                          "mix": mix_read(out, f"{label}_t{i}", band_m)})
            print(f"{label} colour t{i}:", tries[-1])
        best = min(tries[1:] or tries, key=lambda x: x["gap"])
        if best["tint"] != tries[-1]["tint"]:
            e.gg("set_vector", c["mis"], c["param"], best["tint"] + [0.0])
        saved = e.gg("save_assets", c["mis"])
        return {"tries": tries, "best": best, "saved": saved, "band_m": band_m}
    return {"tries": tries, "best": tries[0], "band_m": band_m}


def routes(e, out, log, rs, res):
    """block 2: the before frames with the grass off, then each route. rs is a list of routes, or
    {"floor_repeats": n, "routes": [...]} for n floor rows at the start."""
    floor_n = rs.get("floor_repeats", 1) if isinstance(rs, dict) else 1
    ev0 = rs.get("exposure_from_ev100") if isinstance(rs, dict) else None
    rs = rs["routes"] if isinstance(rs, dict) else rs
    e.gg("console", "log LogGrass Verbose")
    e.gg("console", "grass.Enable 0")
    time.sleep(OFF_WAIT_SEC)
    if ev0 is not None:
        e.gg("hold", CHECK)
        res["exposure"] = exposure(e, out, ev0)
    band = next((r["colour"].get("band_m") or near_band() for r in rs if r.get("colour")), None)
    if band:
        e.gg("hold", CHECK)
        res["surface_colour"] = {**colour_read(e, out, "surface", band), "tag": "surface"}
        res["surface_colour_eye"] = {**colour_read(e, out, "surface_eye", band, EYE), "tag": "surface_eye"}
        print("surface colour:", res["surface_colour"])
    names = sorted({n for r in rs for n in r["poses"]})
    for n in names:
        e.gg("hold", POSES[n])
        e.lit(POSES[n], out / "frames" / "before", n)
    res["dark_share_before"] = {n: dark_read(out, "before", n, band or near_band()) for n in names}
    # the same session's floor with no grass, the row each route's cost is read against
    for i in range(floor_n):
        res["cost"].append(e.cost(out, log, gg_routes.floor_tag(i), grow=False))
    e.gg("console", "grass.Enable 1")
    for r in rs:
        label = r["label"]
        t0 = time.monotonic()
        e.card.win = 0
        off = log.stat().st_size
        for c in r.get("cvars", []):
            e.gg("console", c)
        print(e.gg("varieties", r["varieties"], r["end_cull_m"], r.get("shadow", True), r.get("jitter"),
                   r.get("start_cull_m", 0.0)))
        g = e.grow(CHECK, ROUTE_GROW_SEC)
        built = built_instances(MEM.read_log_from(log, off, 3, 0.5))
        print(f"{label}: {built}, grow {g}")
        row = {"name": label, "want": "cover", "varieties": r["varieties"], "end_cull_m": r["end_cull_m"],
               "start_cull_m": r.get("start_cull_m", 0.0),
               "shadow": r.get("shadow", True), "built": built, "grow": g,
               "grow_sec": round(time.monotonic() - t0, 1)}
        if r.get("colour"):
            surfaces = (res["surface_colour"], res["surface_colour_eye"])
            row["colour"] = colour(e, out, label, r["colour"], surfaces)
            if not r["colour"].get("steps"):  # the steps read eye height at every value already
                row["colour_eye"] = judged(out, f"{label}_eye", row["colour"]["band_m"], EYE, colour_read(
                    e, out, f"{label}_eye", row["colour"]["band_m"], EYE), surfaces[1])
            (out / "routes_partial.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
        if r.get("checks", True):
            row.update(e.checks(out, label))
            row["peaks"] = peaks(e, log, CHECK)
            print(f"{label}: peaks {row['peaks']}")
        if r.get("cost", True):
            row["cost"] = e.cost(out, log, label)
            res["cost"].append(row["cost"])
        if r.get("ab_repeats"):
            a_off, a_on = ab(e, out, log, label, r["ab_repeats"], row["cost"])
            res["cost"] += a_off + a_on[1:]
            row["ab"] = {"off": [x["tag"] for x in a_off], "on": [x["tag"] for x in a_on]}
        row["card_route_peak_mib"] = e.card.win
        if r.get("occlusion"):
            e.gg("console", "r.InstanceCulling.OcclusionQueries 1")
            row["cost_occlusion_1"] = e.cost(out, log, gg_routes.occ_tag(label))
            e.gg("console", "r.InstanceCulling.OcclusionQueries 0")
        for n in r["poses"]:
            e.grow(POSES[n])
            e.lit(POSES[n], out / "frames" / label, n)
        row["exposure_pairs"] = {n: sky_pair(out, label, n) for n in r["poses"]}
        row["dark_share"] = {n: dark_read(out, label, n, band or near_band()) for n in r["poses"]}
        if r["poses"]:
            print(f"{label}: exposure {row['exposure_pairs']}, dark {row['dark_share']}", flush=True)
        if r.get("place"):
            row["placed"] = e.gg("place", r["place"], MID_X, TARGET_Y)
            e.gg("console", "grass.Enable 0")
            time.sleep(OFF_WAIT_SEC)
            row["placed_checks"] = e.checks(out, f"{label}_placed")
            e.lit(EYE, out / "frames", f"{label}_placed_eye")
            e.gg("unplace")
            e.gg("console", "grass.Enable 1")
        # a cost-only route has no frames to judge, so it is kept apart from the judge's cases
        res.setdefault("cases" if r.get("checks", True) else "cost_only", []).append(row)
        for n in r.get("check_poses", []):
            e.grow(POSES[n])
            m = e.gg("mask", POSES[n], str(out / "frames" / f"mask_{label}@{n}.png"))
            d = e.gg("depth", POSES[n], str(out / "frames" / f"depth_{label}@{n}.f32"), DEPTH_SETTLE)
            res["cases"].append({"name": f"{label}@{n}", "want": "cover", "mask": m["path"],
                                 "depth": d["path"], "meta": {"width": W, "height": H, "fov": FOV}})
        (out / "routes_partial.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
        route_sheet(out, label)


def write_probe(folder, mib=WRITE_PROBE_MIB):
    """writes and flushes mib MiB in folder, then removes it. None if it went through, else the error."""
    p = Path(folder) / "_write_probe.tmp"
    try:
        with open(p, "wb") as f:
            chunk = b"\0" * 2**20
            for _ in range(mib):
                f.write(chunk)
            f.flush()
            os.fsync(f.fileno())
        return None
    except OSError as ex:
        return str(ex)
    finally:
        try:
            p.unlink(missing_ok=True)
        except OSError:
            pass


def summarise(res):
    """each cost row over the session's floor, and the measure's proof for each route with ab rows, by the
    CSV GPU time and by the GPU profiler. the rows read without invalidation are left out of the proof."""
    rows = res["cost"]
    res["over_floor"] = {k: gg_cost.over([r for r in rows if not r["tag"].endswith("_noinv")], k)
                         for k in ("GPUTime", "profile_graphics_ms", "FrameTime")}
    void = sorted({r["tag"] for o in res["over_floor"].values() for r in o["rows"] if r.get("void")})
    g = res["over_floor"]["GPUTime"]
    print(f"cost rows: {len(g['rows'])}, void {g['void']}, post unreadable {g['unreadable']}")
    pairs, bad = gg_colour.unheld(res["cases"] + res.get("cost_only", []))
    print(f"lit pairs: {pairs}, exposure not held {len(bad)}")
    res["exposure_unheld"] = bad
    by = {r["tag"]: r for r in rows}
    floors = [r for r in rows if r["tag"].startswith("grass_off") and not r["tag"].endswith("_noinv")]
    for c in res["cases"] + res.get("cost_only", []):
        if not c.get("ab"):
            continue
        on = [by[t] for t in c["ab"]["on"] if not t.endswith("_noinv") and t in by]
        off = [by[t] for t in c["ab"]["off"] if not t.endswith("_noinv") and t in by]
        # the session's first floor rows and the ab floor rows together, the first three kept
        off = (off + [f for f in floors if f not in off])[:len(on)]
        gone = [x["tag"] for x in off + on if x["tag"] in void]
        c["proof"] = {k: gg_cost.proof([x.get(k) for x in off], [x.get(k) for x in on], void=gone)
                      for k in ("GPUTime", "profile_graphics_ms")}
        print(f"{c['name']} proof:", c["proof"])


def route_sheet(out, label):
    r = subprocess.run([sys.executable, str(HERE / "pair_sheet.py"), str(out / "frames" / "before"),
                        str(out / "frames" / label), str(out / "sheets" / label)],
                       capture_output=True, text=True)
    print(r.stdout.strip()[-300:], r.stderr.strip()[-300:])


def full(e, out, log, res):
    """the whole block 1 sequence on the full map, then the half map."""
    # 1. the full map, grass on: the proof frames and the lit after frames
    res["grow"]["full_on"] = e.grow(CHECK, GROW_LIMIT_SEC * 2)
    print("grow:", res["grow"]["full_on"])
    res["cases"].append({"name": "full_on", "want": "cover", **e.checks(out, "full_on")})
    for p in (CHECK, EYE, UP60):
        res["grow"][f"lit_{p['name']}"] = e.grow(p)
        e.lit(p, out / "frames" / "after", p["name"])
    # 2. grass.Enable 0, the flat ground: true fails, and the lit before frames
    e.gg("console", "grass.Enable 0")
    time.sleep(OFF_WAIT_SEC)
    e.gg("hold", CHECK)
    res["cases"].append({"name": "full_off", "want": "flat", **e.checks(out, "full_off")})
    for p in (CHECK, EYE, UP60):
        e.gg("hold", p)
        e.lit(p, out / "frames" / "before", p["name"])
    # 3. the cost, grass off first, then each end cull
    res["cost"].append(e.cost(out, log, "grass_off"))
    e.gg("console", "grass.Enable 1")
    for r in CULLS_M:
        res["cull_set_cm"] = e.gg("cull", r)
        res["cost"].append({**e.cost(out, log, f"cull_{int(r)}m"), "end_cull_m": r})
    e.gg("cull", FIXTURE["end_cull_m"])
    # 4. the half map
    print(e.gg("swap_map", "half"))
    res["grow"]["half_on"] = e.grow(CHECK, GROW_LIMIT_SEC * 2)
    half = e.checks(out, "half_on")
    for region, want in (("west", "flat"), ("east", "cover")):
        res["cases"].append({"name": f"half_{region}", "want": want, "region": region, **half})
    e.lit(CHECK, out / "frames", "half_map_back10")


def sheets(out):
    before, after = out / "frames" / "before", out / "frames" / "after"
    r = subprocess.run([sys.executable, str(HERE / "pair_sheet.py"), str(before), str(after),
                        str(out / "sheets")], capture_output=True, text=True)
    print(r.stdout.strip()[-400:], r.stderr.strip()[-400:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?")
    ap.add_argument("mesh", nargs="?")
    ap.add_argument("--variants", help="a JSON list of [label, mesh, density per 100 m2], see the top")
    ap.add_argument("--routes", help="a JSON file of block 2 routes, see the top")
    ap.add_argument("--results", default="results.json")
    ap.add_argument("--ue-arg", action="append", default=[], help="an editor switch, repeatable")
    ap.add_argument("--surface", help="part e: a ground scan id drawn in place of the soil colour")
    ap.add_argument("--surface-albedo", help="part g: lift --surface to a number or a gg_lift.json name")
    ap.add_argument("--check-only", action="store_true", help="only check the --routes file, start nothing")
    a = ap.parse_args()
    if a.check_only and not a.routes:
        ap.error("--check-only needs --routes")
    if not a.check_only and not (a.out and a.mesh):
        ap.error("out and mesh are needed")
    if a.surface_albedo and not a.surface:
        ap.error("--surface-albedo needs --surface")
    lift = a.surface_albedo
    if lift is not None:
        try:
            lift = float(lift)
        except ValueError:
            pass
    if lift is not None:
        try:  # a bad name stops here, before anything starts
            print("surface albedo:", gg_ground.lift_gain(a.surface, lift))
        except LookupError as ex:
            print(f"FAIL gg fixture - {ex}")
            return 1
    # the routes file is judged before anything starts, a bad one once stopped a session at its start
    bad = []
    if a.routes:
        try:
            bad = gg_routes.problems(Path(a.routes).read_text(encoding="utf-8"), set(POSES))
        except OSError as ex:
            bad = [f"cannot read it: {ex}"]
    for b in bad:
        print(f"FAIL gg fixture - routes file: {b}")
    if bad:
        return 1
    if a.check_only:
        print("PASS gg fixture - routes file fine")
        return 0
    out = Path(a.out).resolve()
    for d in ("frames/before", "frames/after", "frames/variants", "sheets", "logs"):
        (out / d).mkdir(parents=True, exist_ok=True)
    why = write_probe(out)
    if why:
        print(f"FAIL gg fixture - cannot write {WRITE_PROBE_MIB} MB to {out}: {why}")
        return 1
    fx = {**FIXTURE, "mesh": a.mesh, "dir": str(out), "maps": maps(out), "map": "full"}
    cfg = uekit.load_config()
    if a.surface:
        have = gg_ground.asset_paths(cfg["uproject_path"].parent / "Content")
        try:
            fx["surface"] = gg_ground.surface(a.surface, have, albedo_target=lift)
        except LookupError as ex:
            print(f"FAIL gg fixture - {ex}")
            return 1
        print("surface:", fx["surface"])
    log = cfg["uproject_path"].parent / "Saved" / "Logs" / f"{cfg['uproject_path'].stem}.log"
    mod = kitmcp.load_client_module(uekit.find_engine(cfg["uproject_path"]))
    url = kitmcp.url_for(cfg["mcp_ports"]["editor"], cfg)
    if kitmcp.answers(mod, url, cfg["mcp"]["probe_timeout_sec"]):
        print("FAIL gg fixture - an editor already answers on the MCP port, not using it")
        return 1
    card = Card()
    card.peak = card.read()
    res = {"fixture": {k: v for k, v in fx.items() if k != "dir"}, "card_before_mib": card.peak,
           "poses": [CHECK, EYE, UP60], "cases": [], "cost": [], "grow": {}}
    card.t.start()
    if kit("editor", *[f"--ue-arg={u}" for u in a.ue_arg]) != 0:
        print("FAIL gg fixture - the editor did not start")
        return 1
    err = None
    try:
        with kitmcp.Session(mod, url, cfg["mcp"]["timeout_sec"]) as s:
            e = Engine(s, cfg, card)
            res["build"] = e.call(HERE, "gg_probe", "build", fx, keep=False)
            print("build:", res["build"])
            if a.routes:
                routes(e, out, log, json.loads(Path(a.routes).read_text(encoding="utf-8")), res)
            elif a.variants:
                variants(e, out, log, json.loads(a.variants), res)
            else:
                full(e, out, log, res)
    except Exception as ex:  # noqa: BLE001 - the run's finished parts are still judged
        err = f"{type(ex).__name__}: {str(ex)[:400]}"
        print("ERROR:", err)
    finally:
        kit("editor", "--stop")
        card.stop = True
        res.update(card_peak_mib=card.peak, card_series=card.series, error=err)
        base = next((c for c in res["cost"] if c["tag"] == "grass_off"), None)
        for c in res["cost"]:
            if base and c.get("GPUSceneInstanceCount") is not None:
                c["grass_instances"] = c["GPUSceneInstanceCount"] - base["GPUSceneInstanceCount"]
                c["grass_mib_at_48b"] = round(c["grass_instances"] * BYTES_PER_INSTANCE / 2**20, 3)
        summarise(res)
        (out / a.results).write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    if not (a.variants or a.routes):
        sheets(out)
    for n, p, ratio in res["exposure_unheld"]:
        print(f"FAIL gg fixture - exposure not held on {n} {p}: ratio {ratio}")
    code = geometry_judge.judge(out / a.results) if res["cases"] else 1
    if err:
        print(f"FAIL gg fixture - {err}")
        return 1
    return 1 if res["exposure_unheld"] else code


if __name__ == "__main__":
    sys.exit(main())
