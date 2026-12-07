"""lane gg block 3 run: one cost read on a site level with trees on, the grass on against off at one pose.
reuses the fixture driver's card watch, engine calls and measure (gg_fixture_mcp, gg_probe.measure) and the
frames verb's level load (s2sue.FRAME_SCRIPT, every world partition actor loaded), so nothing is copied.

    cd pipeline && uv run python ../tools/site2sim-ue/probes/gg_site_cost.py <level> <poses.json> <pose> <out>
the grass is turned off by grass.Enable 0, which turns off every grass group of the level, not only the
leaf litter. the card is polled the whole run and the run stops past the fixture's stop line."""

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gg_fixture_mcp as F  # noqa: E402
import s2sue  # noqa: E402  (gg_fixture_mcp puts tools/site2sim-ue on the path)

LOAD_SETTLE_SEC = 20.0


def row(e, pose, tag):
    r = e.gg("measure", pose, F.PERF_CVARS, F.WARMUP_SEC, F.MEASURE_SEC, True, F.PROFILES)
    means = F.M.csv_means(r.pop("csv_lines")) if r.get("csv") else {}
    caps = [F.gg_cost.profile(c) for c in r.pop("profiles", [])]
    out = {"tag": tag, **means, "vram_used_mb": r.get("vram_used_mb"),
           "ticks_in_window": r.get("ticks_in_window"),
           "profile_graphics_ms": F.gg_cost.median_of(caps), "profiles_read": sum(1 for c in caps if c),
           "card_peak_mib": e.card.peak}
    print("cost:", {k: out.get(k) for k in ("tag", "GPUTime", "FrameTime", "profile_graphics_ms",
                                            "vram_used_mb", "card_peak_mib")})
    return out


def main():
    level, poses, name, out = sys.argv[1:5]
    pose = next(p for p in json.loads(Path(poses).read_text(encoding="utf-8"))["poses"] if p["name"] == name)
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    cfg = F.uekit.load_config()
    scfg = s2sue.load(HERE.parent / "s2sue.json")
    mod = F.kitmcp.load_client_module(F.uekit.find_engine(cfg["uproject_path"]))
    url = F.kitmcp.url_for(cfg["mcp_ports"]["editor"], cfg)
    if F.kitmcp.answers(mod, url, cfg["mcp"]["probe_timeout_sec"]):
        print("FAIL gg site cost - an editor already answers on the MCP port, not using it")
        return 1
    card = F.Card()
    card.peak = card.read()
    res = {"level": level, "pose": pose, "card_before_mib": card.peak, "rows": []}
    card.t.start()
    if F.kit("editor") != 0:
        print("FAIL gg site cost - the editor did not start")
        return 1
    err = None
    try:
        with F.kitmcp.Session(mod, url, cfg["mcp"]["timeout_sec"]) as s:
            e = F.Engine(s, cfg, card)
            script = s2sue.FRAME_SCRIPT.format(level=level, cvars=scfg["frame_cvars"] + ["grass.Enable 1"])
            loaded = F.kitmcp.tool(s, cfg["verify_kit"]["python_toolset"], "execute_python",
                                   {"script": {"content": script, "language": "Python"}}, e.rec,
                                   time.monotonic)[1]
            print("load:", loaded)
            time.sleep(LOAD_SETTLE_SEC)
            res["grow"] = e.grow(pose)
            res["rows"].append(row(e, pose, "leaf_on"))
            e.gg("console", "grass.Enable 0")
            time.sleep(F.OFF_WAIT_SEC)
            e.gg("hold", pose)
            res["rows"].append(row(e, pose, "grass_off"))
    except Exception as ex:  # noqa: BLE001 - the finished rows are still written
        err = f"{type(ex).__name__}: {str(ex)[:400]}"
        print("ERROR:", err)
    finally:
        F.kit("editor", "--stop")
        card.stop = True
        res.update(card_peak_mib=card.peak, card_series=card.series, error=err)
        (out / "cost.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    if err or len(res["rows"]) != 2:
        print(f"FAIL gg site cost - {err}")
        return 1
    on, off = res["rows"]
    print(f"PASS gg site cost - GPUTime on {on.get('GPUTime')} off {off.get('GPUTime')} ms, profile "
          f"{on.get('profile_graphics_ms')} vs {off.get('profile_graphics_ms')} ms, "
          f"card peak {card.peak} MiB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
