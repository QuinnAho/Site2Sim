"""python -m site2sim <verb> ...: the pipeline's command line. one verb so far, fetch."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from site2sim.fetch import FetchError, run_slot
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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="site2sim")
    sub = ap.add_subparsers(dest="verb", required=True)
    f = sub.add_parser("fetch", help="bring each slot's source window into sites/<id>/raw/")
    f.add_argument("request", type=Path)
    f.add_argument("--slot", help="fetch only this slot")
    a = ap.parse_args(argv)
    return cmd_fetch(a)


if __name__ == "__main__":
    sys.exit(main())
