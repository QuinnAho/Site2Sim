"""lane gg block 2 part e, the fixture's ground as one of the build's surfaces, pure, no unreal.

surface() finds an installed surface the way the build's ground step does (its tier, texture size and folder
rule, ground_rules.texture_paths), and its real tile size from the build's land use rules, so the fixture
draws it at the size the build tiles it. read only: nothing here writes an asset.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = ROOT / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"
LIFT = Path(__file__).with_name("gg_lift.json")
LAND_USE = ROOT / "pipeline" / "src" / "site2sim" / "rules" / "land_use.json"
sys.path.insert(0, str(PLUGIN))
from site2sim_build import ground_rules as R  # noqa: E402
from site2sim_build import tuning as T  # noqa: E402

# the build's height map drives parallax, which the fixture leaves out
KEYS = ("base_colour", "normal", "orm")


def layer_for(scan_id, rules):
    """the land use layer whose surface is scan_id, or None."""
    for name, s in rules["ground_material"]["layers"].items():
        if s.get("scan_id") == scan_id:
            return name, s
    return None


def lift_target(layer, target):
    """(value, source) of a lift target for a layer: a number, or a name in gg_lift.json ('table' is the
    build's own value). a LookupError that says what is missing."""
    if isinstance(target, (int, float)) and not isinstance(target, bool):
        return float(target), "given on the command line"
    row = json.loads(LIFT.read_text(encoding="utf-8")).get(layer, {}).get(target)
    if row is None:
        raise LookupError(f"{layer}: no lift target named {target!r} in gg_lift.json")
    if target == "table":
        if layer not in T.LAYER_ALBEDO_TARGET:
            raise LookupError(f"{layer}: the build's table has no albedo target")
        return T.LAYER_ALBEDO_TARGET[layer], row["source"]
    return row["value"], row["source"]


def lift_gain(scan_id, target, rules=None):
    """{albedo_target, albedo_measured, albedo_gain, albedo_source} for a scan, by the build's own rule
    (ground_rules.albedo_gain, target over measured). a LookupError that says what is missing."""
    rules = rules or json.loads(LAND_USE.read_text(encoding="utf-8"))
    hit = layer_for(scan_id, rules)
    if hit is None:
        raise LookupError(f"no ground layer uses scan {scan_id}")
    if scan_id not in T.SCAN_ALBEDO_MEASURED:
        raise LookupError(f"{scan_id}: no measured albedo in the build's table, nothing to lift from")
    value, source = lift_target(hit[0], target)
    return {"albedo_target": value, "albedo_measured": T.SCAN_ALBEDO_MEASURED[scan_id],
            "albedo_gain": R.albedo_gain(hit[0], scan_id, T.SCAN_ALBEDO_MEASURED, {hit[0]: value}),
            "albedo_source": source}


def surface(scan_id, asset_paths, rules=None, albedo_target=None):
    """{scan_id, layer, scan_size_m, uv_per_cm, textures} for the fixture, or a LookupError that says what
    is missing. asset_paths are the project's package paths under the surfaces root. with albedo_target
    (a number or a gg_lift.json name) it also holds albedo_target, albedo_measured, albedo_gain (the
    build's rule, target over measured) and albedo_source."""
    rules = rules or json.loads(LAND_USE.read_text(encoding="utf-8"))
    hit = layer_for(scan_id, rules)
    if hit is None:
        raise LookupError(f"no ground layer uses scan {scan_id}")
    layer, s = hit
    suffixes = {k: T.SURFACE_TEXTURES[k] for k in KEYS}
    tex = R.texture_paths(scan_id, asset_paths, T.FAB_SURFACES_ROOT, T.SURFACE_TIER, T.SURFACE_TIER_DIR,
                          T.SURFACE_TEXTURE_SIZE, suffixes)
    if tex is None:
        raise LookupError(f"{layer}: {scan_id} is not installed at {T.SURFACE_TIER} {T.SURFACE_TEXTURE_SIZE}")
    out = {"scan_id": scan_id, "layer": layer, "scan_size_m": s["scan_size_m"],
           "uv_per_cm": R.uv_per_cm(s["scan_size_m"]), "textures": tex}
    if albedo_target is not None:
        out.update(lift_gain(scan_id, albedo_target, rules))
    return out


def asset_paths(content_dir):
    """package paths for every .uasset under the project's surfaces root, read from disk."""
    sub = T.FAB_SURFACES_ROOT.removeprefix("/Game/")
    base = Path(content_dir) / sub
    return [f"{T.FAB_SURFACES_ROOT}/{p.relative_to(base).with_suffix('').as_posix()}"
            for p in base.rglob("*.uasset")]
