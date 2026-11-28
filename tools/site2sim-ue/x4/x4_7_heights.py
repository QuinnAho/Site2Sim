#!/usr/bin/env python3
"""x4 step 7: how far the oaks must be scaled to cover the table's heights. no unreal.

python tools/site2sim-ue/x4/x4_7_heights.py [--base-m 17.0]
the base height defaults to the tallest measured bounds height of the four trees from step 2 (load.json),
else 17 m. each variant's own scale range is listed too, as step 3 scales every row by its variant's height.
writes .runs/x4/heights.json and prints one PASS line.
"""
import argparse
import csv
import json
import math
import sys

import x4common as C


def scales(heights_cm, base_cm):
    return [h / base_cm for h in heights_cm]


def share_outside(values, low, high):
    return sum(1 for v in values if v < low or v > high) / len(values)


def bands(h_min, h_max, low, high):
    """band heights, smallest first, so every height in [h_min, h_max] sits within [low, high] times a band.

    a band b covers [low*b, high*b], so the next band starts where the last one ends.
    """
    out, covered = [], h_min
    while True:
        b = covered / low
        out.append(b)
        covered = b * high
        if covered >= h_max:
            return out


def bands_needed(h_min, h_max, low, high):
    # closed form of bands(): the count n with h_min * (high/low)^n >= h_max
    return max(1, math.ceil(math.log(h_max / h_min) / math.log(high / low)))


def percentile(sorted_vals, q):
    i = min(len(sorted_vals) - 1, max(0, round(q * (len(sorted_vals) - 1))))
    return sorted_vals[i]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-m", type=float)
    args = ap.parse_args(argv)
    t = C.tuning()
    lo, hi = t["height"]["low"], t["height"]["high"]
    base_m, base_from = args.base_m, "argument"
    load = C.out_dir() / "load.json"
    if base_m is None:
        if load.is_file():
            trees = json.loads(load.read_text(encoding="utf-8"))["trees"]
            base_m = max(tr["height_cm"] for tr in trees) / 100
            base_from = "the tallest of the four trees' bounds heights in load.json"
        else:
            base_m, base_from = 17.0, "the pack's stated 17 m"
    with open(C.ROOT / t["trees_csv"], newline="", encoding="utf-8") as f:
        hs = sorted(float(r["height_cm"]) for r in csv.DictReader(f))
    sc = scales(hs, base_m * 100)
    b_all = bands(hs[0], hs[-1], lo, hi)
    p1, p99 = percentile(hs, 0.01), percentile(hs, 0.99)
    b_core = bands(p1, p99, lo, hi)
    assert len(b_all) == bands_needed(hs[0], hs[-1], lo, hi)
    out = {
        "rows": len(hs), "base_m": round(base_m, 2), "base_from": base_from,
        "height_m": {"min": hs[0] / 100, "p1": p1 / 100, "median": percentile(hs, 0.5) / 100,
                     "p99": p99 / 100, "max": hs[-1] / 100},
        "scale": {"min": round(sc[0], 3), "max": round(sc[-1], 3)},
        "share_outside": round(share_outside(sc, lo, hi), 4),
        "limits": [lo, hi],
        "bands_all_m": [round(b / 100, 2) for b in b_all],
        "bands_p1_p99_m": [round(b / 100, 2) for b in b_core],
    }
    if load.is_file():
        out["per_variant"] = {tr["name"][-1]: {"height_m": tr["height_cm"] / 100,
                                               "scale_min": round(hs[0] / tr["height_cm"], 3),
                                               "scale_max": round(hs[-1] / tr["height_cm"], 3),
                                               "share_outside": round(share_outside(
                                                   scales(hs, tr["height_cm"]), lo, hi), 4)}
                              for tr in json.loads(load.read_text(encoding="utf-8"))["trees"]}
    p = C.write_json("heights.json", out)
    print(json.dumps(out, indent=2))
    print(f"PASS x4 heights - {len(hs)} rows, scale {out['scale']['min']} to {out['scale']['max']}, "
          f"{out['share_outside']:.1%} outside {lo} to {hi}, {len(b_all)} bands for all, "
          f"{len(b_core)} for 1st to 99th percentile ({p.name})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
