"""pure helpers shared by the x3 landscape probes. standard library only, unreal's python has no numpy.

the fixture's grid is row 0 = north, and the landscape's data is index = y * res + x from its min corner.
"as_is" means stored row r is fixture row r, "flipped" means stored row r is fixture row (n - 1 - r).
"""

import json
import os
import time


def load_fixture(folder):
    with open(os.path.join(folder, "fixture.json"), encoding="utf-8") as f:
        fx = json.load(f)
    fx["dir"] = folder
    return fx


def stored_index(n, col, row, order):
    r = row if order == "as_is" else n - 1 - row
    return r * n + col


def height_errors_cm(data_cm, fx):
    """max height error in cm at the named vertices under each row order."""
    n = fx["vertices"]
    if len(data_cm) != n * n:
        raise ValueError(f"expected {n * n} heights, got {len(data_cm)}")
    out = {}
    for order in ("as_is", "flipped"):
        errs = [abs(data_cm[stored_index(n, v["col"], v["row"], order)] - v["height_m"] * 100)
                for v in fx["named"].values()]
        out[order] = max(errs)
    return out


def best_order(errors_cm, fx):
    """the row order whose error is within half an encoding step, else None."""
    order = min(errors_cm, key=errors_cm.get)
    return order if errors_cm[order] <= fx["step_cm"] / 2 else None


def weight_error(data, fx, layer):
    """max weight error (0..1) at the named vertices. the masks split west and east, so row order is moot."""
    n = fx["vertices"]
    if len(data) != n * n:
        raise ValueError(f"expected {n * n} weights, got {len(data)}")
    return max(abs(data[stored_index(n, v["col"], v["row"], "as_is")] - v["weights"][layer])
               for v in fx["named"].values())


def engine_xy_cm(east_m, north_m):
    # engine x = east, y = south, as site_to_engine in the pipeline's frames
    return east_m * 100, -north_m * 100


class Timer:
    """records seconds per named call into a dict."""

    def __init__(self, seconds):
        self.seconds = seconds

    def __call__(self, name, fn, *args):
        # a log line per call names the step if the engine hangs in it
        print(f"probe step: {name}", flush=True)
        t = time.perf_counter()
        try:
            return fn(*args)
        finally:
            self.seconds[name] = round(time.perf_counter() - t, 3)


def write_sentinel(payload):
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
