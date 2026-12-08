"""the read-back judge: what a second process read off the built level, against the package's checkpoints.

pure and standard library only. heights in engine cm, weights out of 255 in the package and 0 to 1 as
the engine reads them. a height off by more than the tolerance in height steps fails, by either read:
the landscape's merged data or a straight-down trace. a weight off by more than its tolerance fails.
"""


def _worst(rows, key):
    got = [r for r in rows if r.get(key) is not None]
    return max(got, key=lambda r: r[key]) if got else None


def height_rows(cps, rb):
    step = cps["height_step_cm"]
    read = {h["name"]: h for h in rb.get("heights") or []}
    rows = []
    for p in cps["heights"]:
        h = read.get(p["name"]) or {}
        row = {"name": p["name"], "want_cm": p["z_cm"]}
        for src in ("merged", "trace"):
            z = h.get(f"{src}_cm")
            row[f"{src}_cm"] = z
            row[f"{src}_err_cm"] = None if z is None else abs(z - p["z_cm"])
            row[f"{src}_err_steps"] = None if z is None else abs(z - p["z_cm"]) / step
        rows.append(row)
    return rows


def weight_rows(cps, rb):
    read = {w["name"]: w for w in rb.get("weights") or []}
    rows = []
    for p in cps["weights"]:
        got = (read.get(p["name"]) or {}).get("merged") or {}
        for layer, want in p["weights"].items():
            w = got.get(layer)
            v = None if w is None else w * 255
            rows.append({"name": p["name"], "layer": layer, "want": want, "got": v,
                         "err": None if v is None else abs(v - want)})
    return rows


def start_fails(rb, drop_cm):
    """the level's one player start must have ground under it, between drop_cm[0] and drop_cm[1] below."""
    starts = rb.get("starts") or []
    if len(starts) != 1:
        return [f"{len(starts)} player starts, want 1"], None
    s = starts[0]
    if s.get("ground_cm") is None:
        return [f"no ground under the player start at {s['location_cm']}"], None
    drop = s["location_cm"][2] - s["ground_cm"]
    if not drop_cm[0] <= drop <= drop_cm[1]:
        return [f"the ground is {drop / 100:.2f} m under the player start, want "
                f"{drop_cm[0] / 100:g} to {drop_cm[1] / 100:g} m"], drop
    return [], drop


def material_fails(mat, paint_layers, want):
    """the landscape's material against build.json's surfaces. want holds the material's name, the size
    and suffixes of a surface's textures, and the sampler limit. (fails, fact)."""
    if mat is None:
        return ["the landscape has no material"], None
    fails = []
    name = mat["path"].rsplit(".", 1)[-1]
    if name != want["name"]:
        fails.append(f"the landscape's material is {name}, want {want['name']}")
    if mat["errors"]:
        fails.append(f"the material has {len(mat['errors'])} compile errors, first {mat['errors'][0][:200]}")
    used = {t.rsplit("/", 1)[-1].split(".")[0] for t in mat["textures"]}
    used_lower = {u.lower() for u in used}
    surfaced = [p for p in paint_layers if p.get("surface")]
    for p in surfaced:
        sid = p["surface"]["scan_id"]
        # fab names some sizes 4k, others 4K, and unreal paths ignore case
        lack = [s for s in want["suffixes"] if f"T_{sid}_{want['size']}_{s}".lower() not in used_lower]
        if lack:
            fails.append(f"{p['name']}: the material does not read {sid}'s {', '.join(lack)}")
    if mat["samplers"] > want["max_samplers"]:
        fails.append(f"the material takes {mat['samplers']} own samplers, "
                     f"the limit is {want['max_samplers']}")
    extra = want.get("extra", [])
    for t in extra:
        if t.lower() not in used_lower:
            fails.append(f"the material does not read {t}")
    wet = want.get("wet")
    if wet is not None:
        got = (mat.get("made") or {}).get(wet["name"])
        size = [wet["width"], wet["height"]]
        if got is None:
            fails.append(f"no {wet['name']} beside the material")
        elif got["size"] != size or got["srgb"]:
            fails.append(f"{wet['name']} is {got['size']} srgb {got['srgb']}, want {size} linear")
    fact = (f"material {name} compiled clean, {len(surfaced)}/{len(surfaced)} surfaces read their "
            f"{len(want['suffixes'])} textures" + (f" plus {', '.join(extra)}" if extra else "") +
            f", {len(used)} textures on {mat['samplers']} own samplers")
    return fails, None if fails else fact


def frame_fails(poses, frames, min_spread, white_limit, black_limit):
    """a frame fails when it looks blank, or when more than white_limit of its pixels are pure white or
    more than black_limit pure black."""
    fails = []
    for p, f in zip(poses, frames, strict=True):
        f = f or {}
        if f.get("spread", 0) < min_spread:
            fails.append(f"{p['name']} looks blank")
        if f.get("white", 0) > white_limit:
            fails.append(f"{p['name']} is {f['white']:.1%} pure white, the limit is {white_limit:.0%}")
        if f.get("black", 0) > black_limit:
            fails.append(f"{p['name']} is {f['black']:.1%} pure black, the limit is {black_limit:.0%}")
    return fails


def grass_settled(counts, still_polls):
    """True once the last still_polls grass component counts are equal and over 0: the engine makes one
    grass component a frame near the view, so a count that holds means the view's grass is all made."""
    tail = counts[-still_polls:]
    return len(tail) == still_polls and tail[0] > 0 and len(set(tail)) == 1


AUTO_EV_TOL = 0.01


def light_fails(read, want, tol=1e-3, exposure=None):
    """the light line: what the read-back found tagged by step_light against the preset. read holds
    suns, sky_lights, fogs, volumes as lists of dicts, want is the preset. exposure is how the build held it:
    None or {"mode": "manual"} wants the preset's one fixed ev100, {"mode": "auto", "min_ev100", "max_ev100"}
    wants the histogram method inside that EV100 range, whatever the preset's ev100. (fails, fact)."""
    auto = bool(exposure) and exposure.get("mode") == "auto"
    fails = []
    suns = read.get("suns") or []
    if want["sun"]["on"]:
        flagged = [s for s in suns if s.get("atmosphere_sun")]
        if len(suns) != 1 or len(flagged) != 1:
            fails.append(f"{len(suns)} suns, {len(flagged)} flagged for the atmosphere, want 1 and 1")
        elif abs(flagged[0]["lux"] - want["sun"]["lux"]) > tol * want["sun"]["lux"]:
            fails.append(f"the sun is at {flagged[0]['lux']:g} lux, want {want['sun']['lux']:g}")
    skies = read.get("sky_lights") or []
    if want["sky_light"]["on"]:
        rt = [s for s in skies if s.get("real_time_capture")]
        if len(skies) != 1 or (want["sky_light"]["real_time_capture"] and len(rt) != 1):
            fails.append(f"{len(skies)} sky lights, {len(rt)} with real-time capture, want 1")
    fogs = read.get("fogs") or []
    if want["fog"]["on"] and len(fogs) != 1:
        fails.append(f"{len(fogs)} height fogs, want 1")
    vols = read.get("volumes") or []
    if want["exposure"]["on"] and auto:
        hist = [v for v in vols if v.get("unbound") and v.get("method") == "histogram"]
        if len(vols) != 1 or len(hist) != 1:
            fails.append(f"{len(vols)} post-process volumes, {len(hist)} unbound with histogram exposure, "
                         f"want 1")
        else:
            got = (hist[0].get("min_ev100"), hist[0].get("max_ev100"))
            lo, hi = exposure["min_ev100"], exposure["max_ev100"]
            if None in got or abs(got[0] - lo) > AUTO_EV_TOL or abs(got[1] - hi) > AUTO_EV_TOL:
                fails.append(f"the volume's auto exposure range is {got[0]} to {got[1]} ev100, "
                             f"want {lo:g} to {hi:g}")
    elif want["exposure"]["on"]:
        manual = [v for v in vols if v.get("unbound") and v.get("method") == "manual"
                  and v.get("physical_camera")]
        if len(vols) != 1 or len(manual) != 1:
            fails.append(f"{len(vols)} post-process volumes, {len(manual)} unbound with manual physical "
                         f"exposure, want 1")
        elif abs(manual[0]["ev100"] - want["exposure"]["ev100"]) > 0.01:
            fails.append(f"the volume's exposure is ev100 {manual[0]['ev100']:.2f}, "
                         f"want {want['exposure']['ev100']:g}")
    if fails:
        return fails, None
    held = (f"auto ev100 {exposure['min_ev100']:g} to {exposure['max_ev100']:g}" if auto
            else f"manual ev100 {want['exposure']['ev100']:g}")
    fact = (f"light: sun {want['sun']['lux']:g} lux for the atmosphere, sky light real-time, "
            f"{len(fogs)} fog, {held}")
    return [], fact


def judge(cps, rb, vertices, height_tol_steps, weight_tol, start_drop_cm=None, ground=None, light=None,
          exposure=None):
    """(fails, facts, numbers) for a read-back rb against checkpoints cps on a landscape of vertices.
    with start_drop_cm, the player start is held to it too. with ground, (paint layers, want), the
    landscape's material is held to build.json's surfaces. with light, a light preset, what the light
    step made is held to it, and exposure says how the build held the exposure (light_fails)."""
    fails, facts = [], []
    if light is not None:
        lf, fact = light_fails(rb.get("light") or {}, light, exposure=exposure)
        fails += lf
        if fact:
            facts.append(fact)
    if ground is not None:
        mf, fact = material_fails(rb.get("material"), *ground)
        fails += mf
        if fact:
            facts.append(fact)
    if start_drop_cm is not None:
        sf, drop = start_fails(rb, start_drop_cm)
        fails += sf
        if not sf:
            facts.append(f"player start {drop / 100:.2f} m above the ground")
    if rb.get("landscapes", 1) != 1:
        fails.append(f"{rb['landscapes']} landscapes in the level, want 1")
    res = list(rb.get("resolution") or [])
    if res != [vertices, vertices]:
        fails.append(f"landscape resolution {res or 'unknown'}, want {vertices} x {vertices}")
    hs, ws = height_rows(cps, rb), weight_rows(cps, rb)
    nums = {"heights": len(hs), "weights": len(cps["weights"]), "step_cm": cps["height_step_cm"],
            "starts": rb.get("starts"), "material": rb.get("material")}
    for src in ("merged", "trace"):
        missing = [r["name"] for r in hs if r[f"{src}_cm"] is None]
        errs = [(r, r[f"{src}_err_steps"]) for r in hs]
        off = [r for r, e in errs if e is not None and e > height_tol_steps]
        worst = _worst(hs, f"{src}_err_steps")
        nums[f"{src}_worst_cm"] = worst[f"{src}_err_cm"] if worst else None
        nums[f"{src}_worst_steps"] = worst[f"{src}_err_steps"] if worst else None
        nums[f"{src}_worst_at"] = worst["name"] if worst else None
        nums[f"{src}_off"] = len(off)
        if missing:
            fails.append(f"{src}: no height read at {len(missing)} points, first {missing[0]}")
        if off:
            w = max(off, key=lambda r: r[f"{src}_err_steps"])
            fails.append(f"{src}: {len(off)}/{len(hs)} heights off by more than {height_tol_steps:g} steps, "
                         f"worst {w['name']} {w[f'{src}_err_cm']:.2f} cm ({w[f'{src}_err_steps']:.1f} steps)")
        elif worst and not missing:
            facts.append(f"{src} {len(hs)}/{len(hs)} heights within {height_tol_steps:g} steps "
                         f"(worst {worst[f'{src}_err_cm']:.3f} cm, {worst[f'{src}_err_steps']:.2f} steps)")
    missing = [r for r in ws if r["got"] is None]
    off = [r for r in ws if r["err"] is not None and r["err"] > weight_tol]
    worst = _worst(ws, "err")
    nums["weight_worst"] = worst["err"] if worst else None
    nums["weight_worst_at"] = f"{worst['name']}:{worst['layer']}" if worst else None
    nums["weight_off"] = len(off)
    if missing:
        first = f"{missing[0]['name']}:{missing[0]['layer']}"
        fails.append(f"weights: {len(missing)} of {len(ws)} not read, first {first}")
    if off:
        w = max(off, key=lambda r: r["err"])
        fails.append(f"weights: {len(off)}/{len(ws)} off by more than {weight_tol:g} of 255, worst "
                     f"{w['name']}:{w['layer']} {w['got']:.1f} want {w['want']}")
    elif worst and not missing:
        facts.append(f"{len(ws)} weights within {weight_tol:g} of 255 (worst {worst['err']:.2f})")
    return fails, facts, nums
