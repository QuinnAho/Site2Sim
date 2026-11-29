"""the tree form baseline: the T1 to T8 measures over every authored tree, and the pass bands they set.

    python tree_form_baseline.py --dumps <folder of skeleton dumps> --samples <folder of PVE growth jsons>

reads tree_form_bands.json for the params, the margin and the group map, measures every tree, and writes the
file back with a per-tree table and a band per species group: the 5th to 95th percentile of the group, widened
by the margin. the margin is the larger of rel_of_span times the span and a floor per unit family, both in the
bands file. groups in excluded_groups (plants and ferns) are in the table and out of the bands.
a tree whose name matches no group_map key is listed as unmapped and left out.
only the derived numbers are written. no dump, point list or pack file goes in the output.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tree_form as T  # noqa: E402

BANDS_FILE = Path(__file__).resolve().parent / "tree_form_bands.json"
KEEP = ("name", "group", "source", "points", "branches", "max_order", "height_m", "has_radius")


def make_bands(rows: list[dict], cfg: dict, bones_only: tuple | list = ()) -> dict:
    """a band per group and measure from rows (measure dicts with a "group"). a measure in bones_only takes
    only rows whose source is bones. pure."""
    out: dict = {}
    for group in sorted({r["group"] for r in rows} - set(cfg["excluded_groups"])):
        mine = [r for r in rows if r["group"] == group]
        band = {}
        for key, unit in T.UNITS.items():
            v = [r[key] for r in mine if r.get(key) is not None and (key not in bones_only
                                                                     or r.get("source") == "bones")]
            if len(v) < cfg["params"]["min_trees_per_band"]:
                continue
            lo, hi = (float(x) for x in np.percentile(v, [5, 95]))
            w = max(cfg["margin"]["rel_of_span"] * (hi - lo), cfg["margin"]["floor"][unit])
            lo, hi = lo - w, hi + w
            if unit == "share":
                lo, hi = max(lo, 0.0), min(hi, 1.0)
            elif key not in T.SIGNED:
                lo = max(lo, 0.0)
            band[key] = {"lo": round(lo, 4), "hi": round(hi, 4), "n": len(v)}
        out[group] = band
    return out


def read_all(dumps: Path | None, samples: Path | None, cfg: dict) -> tuple[list, list, list]:
    rows, unmapped, failed = [], [], []
    files = ([(f, T.load_dump) for f in sorted(dumps.glob("*.json"))] if dumps else []) + \
            ([(f, T.load_growth_json) for f in sorted(samples.rglob("*.json"))] if samples else [])
    for f, loader in files:
        try:
            m = T.measure_tree(loader(f), cfg["params"])
        except Exception as e:  # a dump that does not load is counted, not hidden
            failed.append(f"{f.name}: {e}")
            continue
        m["group"] = T.group_of(m["name"], cfg)
        (rows if m["group"] else unmapped).append(m if m["group"] else m["name"])
    return rows, unmapped, failed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dumps", type=Path)
    ap.add_argument("--samples", type=Path)
    ap.add_argument("--bands", type=Path, default=BANDS_FILE)
    ap.add_argument("--source-check", action="store_true", help="compare bones and growth json per species")
    a = ap.parse_args()
    cfg = json.loads(a.bands.read_text(encoding="utf-8"))
    rows, unmapped, failed = read_all(a.dumps, a.samples, cfg)
    cfg["bands"] = make_bands(rows, cfg)
    cfg["trees"] = [{**{k: r[k] for k in KEEP},
                     **{k: (None if r[k] is None else round(r[k], 4)) for k in T.UNITS}} for r in rows]
    per_group = {g: sum(1 for r in rows if r["group"] == g) for g in sorted({r["group"] for r in rows})}
    cfg["baseline"] = {"trees_read": len(rows), "unmapped": unmapped, "failed": failed,
                       "per_group": per_group}
    if a.source_check and "source_check" in cfg:
        cfg["source_check_result"] = T.source_check(rows, cfg["bands"], cfg["source_check"])
        # where the two sources disagree, the band follows the bones, which is what a grown tree is judged by
        cfg["bands_bones_only"] = T.bones_only(cfg["source_check_result"])
        if cfg["bands_bones_only"]:
            cfg["bands"] = make_bands(rows, cfg, cfg["bands_bones_only"])
    a.bands.write_text(json.dumps(cfg, indent=1) + "\n", encoding="utf-8")
    print(f"read {len(rows)} trees, unmapped {len(unmapped)}, failed {len(failed)}")
    for g, b in cfg["bands"].items():
        print(f"  {g}: {sum(1 for r in rows if r['group'] == g)} trees, {len(b)} bands")
    sc = cfg.get("source_check_result")
    if sc:
        print("  source check, mixable:", {k: v for k, v in sc["mixable"].items()})
        print("  banded from bones only:", cfg.get("bands_bones_only"))
    for line in failed + [f"unmapped {u}" for u in unmapped]:
        print("  " + line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
