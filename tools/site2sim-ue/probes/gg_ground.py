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


def surface(scan_id, asset_paths, rules=None):
    """{scan_id, layer, scan_size_m, uv_per_cm, textures} for the fixture, or a LookupError that says what
    is missing. asset_paths are the project's package paths under the surfaces root."""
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
    return {"scan_id": scan_id, "layer": layer, "scan_size_m": s["scan_size_m"],
            "uv_per_cm": R.uv_per_cm(s["scan_size_m"]), "textures": tex}


def asset_paths(content_dir):
    """package paths for every .uasset under the project's surfaces root, read from disk."""
    sub = T.FAB_SURFACES_ROOT.removeprefix("/Game/")
    base = Path(content_dir) / sub
    return [f"{T.FAB_SURFACES_ROOT}/{p.relative_to(base).with_suffix('').as_posix()}"
            for p in base.rglob("*.uasset")]
