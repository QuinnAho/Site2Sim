#!/usr/bin/env python3
"""the light fixture's proofs for a capture route, run from outside the engine. standard library only.

python tools/ue-kit/probes/light_proof.py --out <absolute folder> [--attach] [--config <json>]

opens a kit editor (or, with --attach, uses the one already answering, which must be the kit's own),
builds light_fixture.py's level in it, and runs three proofs, each with its true FAIL:
- exposure is held: one pose at two ev100, neither clipped, the luminance falls inside a ratio. the
  true FAIL is the old route, which takes no exposure.
- bounce is shown: a face only bounce light reaches is brighter and redder with lumen on than off.
  the true FAIL is the old route as the "on" frame.
- it settles: two renders in a row differ by under a limit. the true FAIL is one settle frame.
- the sky fills the shade: on light_fixture_sky.py's level, open shade over sunlit floor falls inside a
  ratio. the true FAIL is the view_state route, whose scene capture never refreshes the sky light.
plus a sweep of settle frames against that difference. --proofs picks some of them.
ends on PASS|FAIL light_proof (time) - note.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(KIT / "VerifyKit" / "Content" / "Python"))
import kitmcp  # noqa: E402
import uekit  # noqa: E402
from verify_kit import pixels, rules  # noqa: E402

FIXTURE = HERE / "light_fixture.py"
PROOFS = ("exposure", "bounce", "settle", "fill")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--attach", action="store_true")
    ap.add_argument("--config", default=str(HERE / "light_proof.json"))
    ap.add_argument("--proofs", default=",".join(PROOFS), help="comma separated, default all")
    args = ap.parse_args(argv)
    which = set(args.proofs.split(","))
    if not which or which - set(PROOFS):
        print(f"FAIL light_proof (0.0s) - --proofs takes some of {','.join(PROOFS)}")
        return 1
    t0 = time.monotonic()
    out = Path(args.out)
    if not out.is_absolute():
        print("FAIL light_proof (0.0s) - --out must be absolute, the editor writes to its own folder")
        return 1
    out.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    kcfg = uekit.load_config()
    mod = kitmcp.load_client_module(uekit.find_engine(kcfg["uproject_path"]))
    url = kitmcp.url_for(kcfg["mcp_ports"]["editor"], kcfg)
    rec = {"steps": []}
    opened = False
    try:
        if not args.attach:
            if kitmcp.answers(mod, url, kcfg["mcp"]["probe_timeout_sec"]):
                raise RuntimeError("an editor already answers on the MCP port, not using it")
            uekit_verb(["editor"])
            opened = True
        with kitmcp.Session(mod, url, kcfg["mcp"]["timeout_sec"]) as s:
            result = prove(s, kcfg, cfg, out, rec, which)
    except (RuntimeError, kitmcp.McpFail) as e:
        result = {"passed": False, "note": str(e)}
    finally:
        if opened:
            uekit_verb(["editor", "--stop"])
    result["steps"] = rec["steps"]
    (out / "proof.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    verdict = "PASS" if result["passed"] else "FAIL"
    print(f"{verdict} light_proof ({time.monotonic() - t0:.1f}s) - {result['note']}")
    return 0 if result["passed"] else 1


def uekit_verb(verb):
    r = subprocess.run([sys.executable, str(KIT / "uekit.py"), *verb], capture_output=True, text=True)
    print(r.stdout, end="")
    if r.returncode != 0:
        raise RuntimeError(f"uekit {' '.join(verb)} failed: {r.stdout.strip()[-300:]}")


def build(s, py, path, cfg, rec):
    content = f"exec(compile(open(r'{path}').read(), r'{path}', 'exec'))\n_out"
    _, fixture = kitmcp.tool(s, py, "execute_python", {"script": {"content": content, "language": "Python"}},
                             rec, time.monotonic)
    if not isinstance(fixture, dict) or fixture.get("fixture") not in ("built", "loaded"):
        raise RuntimeError(f"the fixture {path.name} did not build: {fixture}")
    time.sleep(cfg["shader_wait_sec"])  # the fixture's materials compile before a frame counts
    return fixture


def prove(s, kcfg, cfg, out, rec, which):
    py, vk = kcfg["verify_kit"]["python_toolset"], kcfg["verify_kit"]["toolset"]
    fixture = build(s, py, FIXTURE, cfg, rec) if which - {"fill"} else None

    def frame(pose, name, **opts):
        p = cfg["poses"][pose]
        a = {"location": p["location"], "rotation": p["rotation"], "out_dir": str(out), "name": name,
             "fov": cfg["fov"], "width": cfg["width"], "height": cfg["height"],
             "route": opts.pop("route", cfg["route"]), **opts}
        _, fr = kitmcp.tool(s, vk, "capture_frame", a, rec, time.monotonic)
        png = Path(fr["path"]).read_bytes()
        return {"facts": fr, "png": png,
                "stats": {k: fr[k] for k in ("width", "height", "mean", "spread", "white", "black")}}

    res = {"fixture": fixture, "proofs": {}}
    e, b, st = cfg["exposure"], cfg["bounce"], cfg["settle"]

    def exp_case(bright, dark):
        for f in (bright, dark):
            f["region"] = pixels.region(f["png"], e["region"])
        fails, ratio = rules.exposure_fails(bright, dark, e["ratio"], e["white_limit"], e["black_limit"])
        return {"fails": fails, "ratio": ratio, "bright": slim(bright), "dark": slim(dark)}

    if "exposure" in which:
        res["proofs"]["exposure"] = {
            "check": exp_case(frame("lit", "exposure_ev13", ev100=e["bright_ev100"]),
                              frame("lit", "exposure_ev15", ev100=e["dark_ev100"])),
            "true_fail": exp_case(frame("lit", "exposure_old_a", route=cfg["old_route"]),
                                  frame("lit", "exposure_old_b", route=cfg["old_route"]))}

    def bounce_case(on, off):
        r_on, r_off = pixels.region(on["png"], b["region"]), pixels.region(off["png"], b["region"])
        fails, facts = rules.bounce_fails(r_on, r_off, b["min_gain"], b["min_redder"], b["dark_floor"])
        return {"fails": fails, **facts, "on": r_on, "off": r_off}

    if "bounce" in which:
        off = frame("shade", "bounce_off", ev100=b["ev100"], global_illumination=False)
        res["proofs"]["bounce"] = {
            "check": bounce_case(frame("shade", "bounce_on", ev100=b["ev100"]), off),
            "true_fail": bounce_case(frame("shade", "bounce_old", route=cfg["old_route"]), off)}

    def settle_case(frames):
        f = frame("shade", f"settle_{frames}", ev100=st["ev100"], settle_frames=frames, again=True)
        diff = f["facts"]["again_diff"]
        return {"fails": rules.settle_fails(diff, st["limit"]), "settle_frames": frames, "diff": diff,
                "seconds": f["facts"]["seconds"], "stats": f["stats"]}

    if "settle" in which:
        res["proofs"]["settle"] = {"check": settle_case(0), "true_fail": settle_case(st["fail_frames"])}
        res["settle_sweep"] = [settle_case(n) for n in st["sweep"]]

    if "fill" in which:
        fl = cfg["fill"]
        res["fill_fixture"] = build(s, py, HERE / fl["fixture"], cfg, rec)

        def fill_case(route, name):
            f = frame("fill", name, route=route, ev100=fl["ev100"])
            shade = {"stats": f["stats"], "region": pixels.region(f["png"], fl["shade_region"])}
            sun = {"stats": f["stats"], "region": pixels.region(f["png"], fl["sun_region"])}
            fails, ratio = rules.fill_fails(shade, sun, fl["ratio"], fl["white_limit"], fl["black_limit"])
            return {"fails": fails, "route": route, "ratio": ratio, "one_over": 1 / ratio if ratio else None,
                    "seconds": f["facts"]["seconds"], "shade": shade["region"], "sun": sun["region"],
                    "stats": f["stats"]}

        res["proofs"]["fill"] = {"check": fill_case(fl["route"], "fill_" + fl["route"]),
                                 "true_fail": fill_case(fl["old_route"], "fill_" + fl["old_route"])}
    bad =[f"{k} check: {'; '.join(v['check']['fails'])}"
           for k, v in res["proofs"].items() if v["check"]["fails"]]
    bad += [f"{k} true FAIL did not fail" for k, v in res["proofs"].items() if not v["true_fail"]["fails"]]
    res["passed"] = not bad
    res["note"] = "; ".join(bad) if bad else ", ".join(
        f"{k} PASS and its true FAIL fails" for k in res["proofs"])
    return res


def slim(f):
    return {"facts": f["facts"], "region": f["region"]}


if __name__ == "__main__":
    sys.exit(main())
