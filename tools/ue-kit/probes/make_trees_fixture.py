"""lane 2e step 8: a scratch site package of 20 trees for the x3 fixture landscape, for step_trees alone.

run with the pipeline's python, from pipeline/:
    uv run python ../tools/ue-kit/probes/make_trees_fixture.py <x3 fixture folder> <out package folder>
writes <out>/unreal/build.json (a trees block like 0.6.0's, with the oak's four variants, and the landscape
corner the tiles count from) and <out>/unreal/trees.csv. the trees stand on a 5 x 4 grid over the fixture, the
variants in turn, heights 6 to 25 m, each base the fixture's exact ground at its centre minus the sink.
"""

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_landscape_fixture import height_at_m  # noqa: E402

from site2sim.process import tree_assets  # noqa: E402
from site2sim.process import tree_tuning as TT  # noqa: E402

EAST_M = (-40.0, -20.0, 0.0, 20.0, 40.0)
NORTH_M = (-30.0, -10.0, 10.0, 30.0)
COLUMNS = ["id", "origin", "x_cm", "y_cm", "z_cm", "height_cm", "crown_radius_cm", "species", "variant",
           "yaw_deg", "scale", "base_z_cm"]


def main():
    fx_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    fx = json.loads((fx_dir / "fixture.json").read_text(encoding="utf-8"))
    n, pitch = fx["vertices"], fx["pitch_m"]
    # the oak's four variants only, so the fixture stays what it was when the default mix gained the grown row
    assets = [a for a in tree_assets.assets_block() if a["asset"] == "english_oak"]
    rows = []
    for k, (e, nn) in enumerate((e, nn) for nn in NORTH_M for e in EAST_M):
        a = assets[k % len(assets)]
        h_cm = 600.0 + k * 100.0
        ground_cm = float(height_at_m(e, nn, n, pitch)) * 100
        rows.append({"id": k, "origin": "detected", "x_cm": e * 100, "y_cm": -nn * 100 + 0.0,
                     "z_cm": round(ground_cm, 1), "height_cm": h_cm, "crown_radius_cm": 300.0,
                     "species": "oak",
                     "variant": a["variant"], "yaw_deg": round(18.0 * k + 7.5, 3),
                     "scale": f"{h_cm / (a['bounds_height_m'] * 100):.6f}",
                     "base_z_cm": round(ground_cm - TT.SINK_CM, 1)})
    (out / "unreal").mkdir(parents=True, exist_ok=True)
    with open(out / "unreal" / "trees.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    half = (n - 1) * pitch * 100 / 2
    build = {"schema_version": "0.6.0", "site_id": "t2e_fixture",
             "location_cm": {"x": -half, "y": -half, "z": fx["z0_m"] * 100},
             "trees": {"file": "unreal/trees.csv", "count": len(rows), "columns": COLUMNS, "assets": assets,
                       "bounds": None}}
    (out / "unreal" / "build.json").write_text(json.dumps(build, indent=1), encoding="utf-8")
    print(f"{len(rows)} trees in {out}, variants {sorted({r['variant'] for r in rows})}")


if __name__ == "__main__":
    main()
