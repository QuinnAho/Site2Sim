"""python -m site2sim <verb> ...: the pipeline's command line. the verbs are an interface."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from site2sim.fetch import FetchError, run_slot
from site2sim.process import ProcessError, run_process
from site2sim.request import RequestError, load_request


def summary(slot: str, rec, target: Path, seconds: float) -> str:
    f = rec.files[0]
    return (
        f"ok   {slot}: {rec.module} v{rec.module_version}, {f.name} {f.bytes} bytes, "
        f"sha256 {f.sha256[:12]}, data {(f.data_sha256 or '-')[:12]}, {seconds:.1f} s -> {target}"
    )


def cmd_fetch(a) -> int:
    try:
        req = load_request(a.request)
    except RequestError as e:
        print(f"FAIL request: {e}")
        return 2
    slots = [a.slot] if a.slot else sorted(req.modules)
    failed = 0
    for slot in slots:
        t0 = time.perf_counter()
        try:
            rec, target = run_slot(req, slot)
        except FetchError as e:
            failed += 1
            print(f"FAIL {slot}: {e}")
            continue
        print(summary(slot, rec, target, time.perf_counter() - t0))
    return 1 if failed else 0


def cmd_process(a) -> int:
    try:
        req = load_request(a.request)
    except RequestError as e:
        print(f"FAIL request: {e}")
        return 2
    t0 = time.perf_counter()
    try:
        res = run_process(req)
    except ProcessError as e:
        print(f"FAIL process: {e}")
        return 1
    seconds = time.perf_counter() - t0
    for lay in res.layers:
        d = lay.layer.data
        bands = f" x {d.shape[0]} bands" if d.ndim == 3 else ""
        print(
            f"ok   layer {lay.rule.layer}: {d.shape[-1]} x {d.shape[-2]}{bands} {d.dtype}, "
            f"{float(d.min()):.2f} .. "
            f"{float(d.max()):.2f}, mean {float(d.mean(dtype='float64')):.2f} {lay.rule.units}, "
            f"sha256 {lay.sha256[:12]}, data {lay.data_sha256[:12]}"
        )
    for v in res.vectors:
        kept, raw = v.vf.features_kept, v.vf.features_raw
        print(f"ok   vectors {v.vf.id}: {kept} of {raw} features inside the square, sha256 {v.sha256[:12]}")
    if res.ground:
        shares = ", ".join(f"{s['name']} {s['share'] * 100:.1f}%" for s in res.ground.surfaces)
        print(f"ok   ground: {shares}, {res.ground.seconds:.1f} s")
    if res.trees:
        t = res.trees.table
        det, under = int((t.origin == 0).sum()), int((t.origin == 2).sum())
        extra = f", {under} understory" if t.understory is not None else ""
        if t.trunk_offset is not None:
            o = t.trunk_offset
            extra += (f", {o['offset'] + o['off_road']} trunks offset ({o['direction']}, mean "
                      f"{o['mean_offset_m']:.2f} m, {o['left_total']} left)")
        print(f"ok   trees: {len(t)} ({det} detected, {len(t) - det - under} filled{extra}), "
              f"tallest {float(t.height.max()):.2f} m, parquet {res.trees.sha256[:12]}, "
              f"csv {res.trees.csv_sha256[:12]}, {res.trees.seconds:.1f} s")
    enc = res.engine.encoding
    print(
        f"ok   unreal: z scale {enc.scale_z:g}, step {enc.step_cm * 10:.3f} mm, z0 {enc.z0_m:.3f} m, "
        f"height.png {res.engine.png_sha256[:12]}, build.json {res.engine.build_sha256[:12]}"
    )
    print(f"ok   process: {req.site_id}, {seconds:.1f} s -> {res.site}")
    return 0


def cmd_validate(a) -> int:
    # imported here so fetch and process never pay for the validator's imports
    from site2sim.validate import exit_code, run_validate

    if not (a.site / "site.json").exists():
        print(f"FAIL validate {a.site.name} - no site.json in {a.site}")
        return 1
    report = run_validate(a.site)
    for row in report["checks"]:
        mark = {"pass": "ok  ", "fail": "FAIL", "no_result": "none", "not_run": "--  "}[row["result"]]
        unit = row["unit"] or ""
        print(f"{mark} {row['id']} [{row['stage']}]: {row['measured']} {unit} {row['evidence'][:160]}")
    print(report["summary"]["line"])
    return exit_code(report)


def cmd_report(a) -> int:
    from site2sim.report import ReportError, run_report
    from site2sim.report.pictures import PictureTooBig

    t0 = time.perf_counter()
    try:
        res = run_report(a.site)
    except (ReportError, PictureTooBig) as e:
        print(f"FAIL report {a.site.name} - {e}")
        return 1
    for name, size in res.files:
        print(f"ok   {name} {size} bytes")
    for lid, kind in res.layers:
        print(f"ok   layer {lid}: {kind}")
    print(f"ok   report: {time.perf_counter() - t0:.1f} s -> {res.page}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="site2sim")
    sub = ap.add_subparsers(dest="verb", required=True)
    f = sub.add_parser("fetch", help="bring each slot's source window into sites/<id>/raw/")
    f.add_argument("request", type=Path)
    f.add_argument("--slot", help="fetch only this slot")
    p = sub.add_parser("process", help="build the site package beside sites/<id>/raw/")
    p.add_argument("request", type=Path)
    v = sub.add_parser("validate", help="run the package checks, write validation/report.json")
    v.add_argument("site", type=Path, help="the site folder, sites/<id>")
    r = sub.add_parser("report", help="write report/index.html and its pictures inside the package")
    r.add_argument("site", type=Path, help="the site folder, sites/<id>")
    a = ap.parse_args(argv)
    verbs = {"fetch": cmd_fetch, "process": cmd_process, "validate": cmd_validate, "report": cmd_report}
    return verbs[a.verb](a)


if __name__ == "__main__":
    sys.exit(main())
