"""the surface each paint layer shows, held to the surface table and to the manifest's record of it.

a package whose build.json has no surface field (before 0.4.0) gives no result.
"""

from __future__ import annotations

from site2sim.checks.registry import Outcome, no_result
from site2sim.package.manifest import ground_materials_block
from site2sim.process import surface_tuning
from site2sim.validate.package_checks import REGISTRY, _first
from site2sim.validate.subject import SitePackage


def surface_problems(paint_layers: list[dict], table: dict, manifest_block: list | None) -> list[str]:
    """pure: what is wrong between build.json's paint layers, the surface table and the manifest block."""
    out = []
    names = [p["name"] for p in paint_layers]
    for layer in table:
        if layer not in names:
            out.append(f"the surface table names {layer}, which is not a paint layer")
    for p in paint_layers:
        if "surface" not in p:
            out.append(f"{p['name']}: no surface field, want a surface or null")
            continue
        want = surface_tuning.surface_for(p["name"]) if p["name"] in table else None
        got = p["surface"]
        if got != want:
            g = got["scan_id"] if got else None
            w = want["scan_id"] if want else None
            out.append(f"{p['name']}: surface {g}, the table gives {w}")
    if manifest_block is None:
        out.append("site.json has no ground_materials block")
    elif manifest_block != ground_materials_block(paint_layers):
        out.append("site.json's ground_materials do not match build.json's surfaces")
    return out


@REGISTRY.check(
    "unreal.surfaces",
    "every paint layer in build.json names the surface the surface table gives it, or null for no pick, "
    "the table names only paint layers, and site.json records the source, date and license of each",
    stage="gating", threshold=0, unit="problems",
)
def surfaces(pkg: SitePackage) -> Outcome:
    paint = pkg.build.get("paint_layers")
    if not paint:
        return no_result("no result: build.json has no paint layers")
    if not any("surface" in p for p in paint):
        return no_result("no result: build.json has no surface field, before schema 0.4.0")
    problems = surface_problems(paint, surface_tuning.SURFACE_ASSETS, pkg.manifest.get("ground_materials"))
    n = sum(1 for p in paint if p.get("surface"))
    ok = f"{n} of {len(paint)} paint layers show a surface, {len(paint) - n} keep their colour"
    return Outcome(not problems, len(problems), _first(problems, ok), "unreal/build.json")
