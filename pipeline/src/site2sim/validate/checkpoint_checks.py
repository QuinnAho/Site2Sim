"""the checkpoints the engine's level is read back at, held to the package's own images and build.json.

a package without a checkpoints block (build.json before 0.3.0) gives no result.
"""

from __future__ import annotations

import numpy as np

from site2sim.checks.registry import Outcome, no_result
from site2sim.package import read_json
from site2sim.package.schema import schema_errors
from site2sim.package.unreal import read_png8
from site2sim.process import checkpoint_tuning as C
from site2sim.process.checkpoints import slope_deg, vertex_cm
from site2sim.validate import tuning as T
from site2sim.validate.package_checks import REGISTRY, _first
from site2sim.validate.subject import SitePackage

CHECKPOINTS_SCHEMA = "checkpoints.schema.json"


def point_problems(p: dict, build: dict, values: np.ndarray, step_cm: float) -> list[str]:
    n_rows, n_cols = values.shape
    r, c, m = p["row"], p["col"], C.MARGIN_VERTICES
    if not (m <= r < n_rows - m and m <= c < n_cols - m):
        return [f"{p['name']} at row {r}, col {c} is outside the {m} vertex margin"]
    out = []
    if p["value"] != int(values[r, c]):
        out.append(f"{p['name']}: value {p['value']}, height.png has {int(values[r, c])}")
    want = vertex_cm(build, c, r, values[r, c])
    got = (p["x_cm"], p["y_cm"], p["z_cm"])
    for axis, w, g in zip("xyz", want, got, strict=True):
        if abs(w - g) > T.CHECKPOINT_TOL_STEPS * step_cm:
            out.append(f"{p['name']}: {axis} {g} cm, build.json places the vertex at {w} cm")
    return out


@REGISTRY.check(
    "unreal.checkpoints",
    "checkpoints.json fits its schema, every point sits on a landscape vertex inside the margin with the "
    "x, y and z build.json gives it and the weights the paint images give, the counts are the tuning's, "
    "and the points include the steepest vertex and the middle of every paint layer that is strongest "
    "somewhere",
    stage="gating", threshold=0, unit="problems",
)
def checkpoints(pkg: SitePackage) -> Outcome:
    b = pkg.build
    if "checkpoints" not in b:
        return no_result("no result: build.json has no checkpoints block, nothing to check")
    block = b["checkpoints"]
    doc = read_json(pkg.path(block["file"]))
    problems = schema_errors(doc, CHECKPOINTS_SCHEMA)
    if problems:
        return Outcome(False, len(problems), _first(problems, ""), block["file"])
    values = pkg.height_png
    step_cm = b["scale_cm"]["z"] / b["height_encoding"]["steps_per_scale"]
    if abs(doc["height_step_cm"] - step_cm) > 1e-12:
        problems.append(f"height_step_cm {doc['height_step_cm']}, build.json gives {step_cm}")
    paint = [p["name"] for p in b.get("paint_layers", [])]
    if doc["paint_layers"] != paint:
        problems.append(f"paint layers {doc['paint_layers']}, build.json lists {paint}")
    m = C.MARGIN_VERTICES
    inside = max(0, values.shape[0] - 2 * m) * max(0, values.shape[1] - 2 * m)
    want_counts = (min(C.HEIGHT_POINTS, inside), min(C.WEIGHT_POINTS, inside) if paint else 0)
    got_counts = (len(doc["heights"]), len(doc["weights"]))
    if got_counts != want_counts or (block["heights"], block["weights"]) != got_counts:
        problems.append(f"counts {got_counts}, build.json says {(block['heights'], block['weights'])}, "
                        f"the tuning wants {want_counts}")
    for key in ("heights", "weights"):
        names = [p["name"] for p in doc[key]]
        if len(set(names)) != len(names):
            problems.append(f"{key}: names repeat")
    for p in [*doc["heights"], *doc["weights"]]:
        problems += point_problems(p, b, values, step_cm)
    weights = np.stack([read_png8(pkg.path(p["file"])) for p in b.get("paint_layers", [])]) if paint else None
    for p in doc["weights"]:
        if list(p["weights"]) != paint:
            problems.append(f"{p['name']}: weights for {list(p['weights'])}, want {paint}")
            continue
        img = {n: int(weights[i, p["row"], p["col"]]) for i, n in enumerate(paint)}
        if p["weights"] != img:
            problems.append(f"{p['name']}: weights {p['weights']}, the paint images give {img}")
    # the rules the pick promises: the steepest ground, and every layer's middle
    mask = np.zeros(values.shape, bool)
    mask[m:values.shape[0] - m, m:values.shape[1] - m] = True
    s = np.where(mask, slope_deg(values, b), -np.inf)
    steepest = divmod(int(np.argmax(s)), values.shape[1])
    if steepest not in {(p["row"], p["col"]) for p in doc["heights"]}:
        problems.append(f"the steepest vertex, row {steepest[0]}, col {steepest[1]}, is not a checkpoint")
    if weights is not None:
        strongest = np.argmax(weights, axis=0)
        at = {(p["row"], p["col"]) for p in doc["weights"]}
        for i, n in enumerate(paint):
            if (mask & (strongest == i) & (weights[i] > 0)).any() and not any(
                    strongest[r, c] == i for r, c in at):
                problems.append(f"no weight point where {n} is strongest")
    ok = f"{got_counts[0]} height and {got_counts[1]} weight points on their vertices"
    return Outcome(not problems, len(problems), _first(problems, ok), block["file"])
