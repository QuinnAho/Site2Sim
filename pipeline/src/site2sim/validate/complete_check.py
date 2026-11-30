"""layers.complete: everything the request names a module for has produced what the package should hold.

a check that has nothing to compare says no result, so a package with a whole layer missing would
otherwise pass with a row of no result lines. this one gates on the missing files themselves. the
expected outputs come from the build's own rule tables, so a new module is covered without a change here.
"""

from __future__ import annotations

import importlib

from site2sim.checks.registry import Outcome
from site2sim.package import BUILD_JSON, HEIGHT_PNG, LAYERS_DIR, RAW_DIR, VECTORS_DIR
from site2sim.process import LAYERS, REFERENCES, REQUIRED, SWITCHED, VECTORS
from site2sim.process import ground as ground_step
from site2sim.process import trees as tree_step
from site2sim.process.ground_tuning import NAMES
from site2sim.process.site_grid import DerivedRule
from site2sim.validate.package_checks import REGISTRY
from site2sim.validate.subject import SitePackage

RECORD = "fetch.json"


def expected_outputs(slots: set[str], layer_rules: dict, vector_rules: dict,
                     references=REFERENCES, switched_on: frozenset = frozenset()) -> list[str]:
    """the files a package must hold for a request naming these slots, in build order. pure.

    layer_rules: layer id -> its RasterRule or DerivedRule. vector_rules: source id -> its VectorRule.
    a raster layer is due when its slot is named (height always), a derived one when its inputs are due,
    the ground masks when their layers are, the tree table with the ground. a reference is a raw record.
    a layer behind a switch (process.SWITCHED) is due only when it is in switched_on.
    """
    due: list[str] = []
    for lid, rule in layer_rules.items():
        if isinstance(rule, DerivedRule):
            if all(i in due for i in rule.inputs) and (lid not in SWITCHED or lid in switched_on):
                due.append(lid)
        elif rule.slot in slots or lid in REQUIRED:
            due.append(lid)
    out = [f"{LAYERS_DIR}/{lid}.tif" for lid in due]
    for rule in vector_rules.values():
        if rule.slot in slots:
            out += [f"{VECTORS_DIR}/{f.rsplit('.', 1)[0]}.parquet" for f in rule.files]
    out += [HEIGHT_PNG, BUILD_JSON]
    if all(n in due for n in ground_step.NEEDS):
        out += [ground_step.surface_file(n) for n in NAMES] + [ground_step.CLASS_FILE]
        out += [ground_step.paint_file(n) for n in NAMES]
        out += [tree_step.TREES_FILE, tree_step.TREES_CSV]
    out += [f"{RAW_DIR}/{s}/{RECORD}" for s in references if s in slots]
    return out


def switched_on(m: dict) -> frozenset:
    """the switched layers the package was built with: the scores when it lists one, moisture also when
    rule n2 ran."""
    scores = any(lay["id"] == "light" for lay in m.get("layers", []))
    n2 = "species" in m.get("trees", {}).get("nature", {})
    return frozenset(k for k in SWITCHED if scores or (n2 and k == "moisture"))


def listed_outputs(m: dict) -> set[str]:
    """every file site.json lists as built. a file on disk the manifest forgot still counts as missing."""
    g = m.get("ground", {})
    files = [lay["file"] for lay in m.get("layers", [])] + [v["file"] for v in m.get("vectors", [])]
    files += [s["file"] for s in g.get("surfaces", [])] + [s["png"]["file"] for s in g.get("surfaces", [])]
    files += [g["class_layer"]["file"]] if g else []
    files += [m["trees"]["file"], m["trees"]["csv"]["file"]] if "trees" in m else []
    files += [r["record"] for r in m.get("references", [])]
    return set(files) | {HEIGHT_PNG, BUILD_JSON}  # the engine files are listed in build.json, not here


def missing(expected: list[str], listed: set[str], on_disk) -> list[str]:
    """expected files the manifest does not list or that are not on disk. pure but for on_disk."""
    return [f for f in expected if f not in listed or not on_disk(f)]


def rules() -> tuple[dict, dict]:
    layers = {lid: importlib.import_module(mod).RULE for lid, mod in LAYERS.items()}
    vectors = {sid: importlib.import_module(mod).RULE for sid, mod in VECTORS.items()}
    return layers, vectors


@REGISTRY.check(
    "layers.complete", "every slot the request names a module for produced what the package should hold: "
    "its raster layer, its vector files, the ground masks and tree table they lead to, the engine's files, "
    "and a reference's raw record",
    stage="gating", threshold=0, unit="missing files",
)
def layers_complete(pkg: SitePackage) -> Outcome:
    layer_rules, vector_rules = rules()
    # rule n2's switch is on when the package's tree block says it ran
    on = switched_on(pkg.manifest)
    want = expected_outputs(set(pkg.request.modules), layer_rules, vector_rules, switched_on=on)
    gone = missing(want, listed_outputs(pkg.manifest), lambda f: pkg.path(f).is_file())
    if gone:
        note = f"{len(gone)} of {len(want)} expected files missing: {', '.join(gone)}"
        return Outcome(False, len(gone), note)
    return Outcome(True, 0, f"all {len(want)} expected files listed and present")
