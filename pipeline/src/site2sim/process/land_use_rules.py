"""the land-use rule file: one json that says which paint layer each map class paints, which surface
each layer shows, which scatter assets sit on which layers, and which tree assets each species draws from.

the default ships inside the package (rules/land_use.json). a request can name its own copy. the three
tuning modules (ground_tuning, surface_tuning, scatter_tuning) and the tree table (tree_assets) read their
tables from here, so every importer keeps working. a file with no trees section takes the default's.
thresholds and ramps are not here, they stay in code.

load_rules reads and checks a file and says which file and which key broke. use_rules applies a checked
rules dict to the tuning modules for the length of a with block and puts the default back after.
"""

from __future__ import annotations

import hashlib
import json
from contextlib import contextmanager
from functools import cache
from pathlib import Path

from jsonschema import Draft202012Validator

from site2sim.fetch import REPO_ROOT

DEFAULT_FILE = Path(__file__).resolve().parent.parent / "rules" / "land_use.json"
SCHEMA_FILE = REPO_ROOT / "schemas" / "land_use_rules.schema.json"


class RulesError(ValueError):
    pass


@cache
def _validator() -> Draft202012Validator:
    schema = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def _where(parts) -> str:
    return ".".join(str(p) for p in parts) or "(top)"


def rules_problems(doc) -> list[tuple[str, str]]:
    """every place doc breaks the schema or names a layer that is not in the surface table, as
    (key path, message), in a stable order. pure."""
    errs = sorted((_where(e.absolute_path), e.message) for e in _validator().iter_errors(doc))
    if errs:
        return errs
    out = []
    table = doc["surfaces"]["table"]
    names = [s["name"] for s in table]
    ids = [s["id"] for s in table]
    for i, s in enumerate(table):
        if names.count(s["name"]) > 1:
            out.append((f"surfaces.table.{i}.name", f"{s['name']!r} is listed twice"))
        if ids.count(s["id"]) > 1:
            out.append((f"surfaces.table.{i}.id", f"id {s['id']} is used twice"))
    known = ", ".join(names)
    for layer in doc["ground_material"]["layers"]:
        if layer not in names:
            out.append((f"ground_material.layers.{layer}",
                        f"{layer!r} is not a layer in surfaces.table ({known})"))
    for cname, row in doc["scatter"]["classes"].items():
        for i, layer in enumerate(row["layers"]):
            if layer not in names:
                out.append((f"scatter.classes.{cname}.layers.{i}",
                            f"{layer!r} is not a layer in surfaces.table ({known})"))
        for key in ("scale", "cull_m", "weight"):
            if row[key][0] > row[key][1]:
                out.append((f"scatter.classes.{cname}.{key}", f"{row[key]} runs backwards"))
        if row["weight"][1] > 1:
            out.append((f"scatter.classes.{cname}.weight", f"{row['weight']} is above 1"))
    if "ground_cover" in doc:
        out += cover_problems(doc["ground_cover"], names)
    if "trees" in doc:
        out += tree_problems(doc["trees"])
    return sorted(out)


def cover_problems(c: dict, layer_names: list[str]) -> list[tuple[str, str]]:
    """the ground_cover section's cross checks, on a section that fits the schema: a group's layers are
    paint layers, a class names a group, a megaplant is a ground_plants instance, a pcg group's classes
    are ground_plants, a class with no scan id is not enabled, an enabled one has a published date, and
    the ranges run forward. pure."""
    out = []
    known = ", ".join(layer_names)
    for g, row in c["groups"].items():
        for i, layer in enumerate(row["layers"]):
            if layer not in layer_names:
                out.append((f"ground_cover.groups.{g}.layers.{i}",
                            f"{layer!r} is not a layer in surfaces.table ({known})"))
    for n, row in c["classes"].items():
        key = f"ground_cover.classes.{n}"
        route = c["groups"].get(row["group"], {}).get("route")
        if route is None:
            out.append((f"{key}.group", f"{row['group']!r} is not a group in ground_cover.groups"))
        if row["enabled"] and row["scan_id"] is None:
            out.append((f"{key}.enabled", "enabled with no scan_id, a class that is not installed stays off"))
        if row["enabled"] and row["published"] is None:
            out.append((f"{key}.published", "enabled with no published date"))
        if row["kind"] == "megaplant" and row["branch"] != "ground_plants":
            out.append((f"{key}.branch", "a megaplant is skeletal, its branch is ground_plants"))
        if route == "pcg" and row["branch"] != "ground_plants":
            out.append((f"{key}.branch", "a pcg group's class is placed by the ground_plants branch"))
        for k in ("scale", "cull_m", "weight"):
            if row[k][0] > row[k][1]:
                out.append((f"{key}.{k}", f"{row[k]} runs backwards"))
        if row["weight"][1] > 1:
            out.append((f"{key}.weight", f"{row['weight']} is above 1"))
    return out


def tree_problems(t: dict) -> list[tuple[str, str]]:
    """the trees section's cross checks, on a section that fits the schema: every row named in species
    and mix is in assets, a variant name is used once, the band runs forward, below_m rises to a last row
    of null, no mix row is all 0, every species has a row with a weight above 0 in every mix row, no row is
    in two of one species' groups, and with form_sigma every variant of a row in use has a width. pure."""
    from site2sim.process.tree_assets import groups_of
    from site2sim.process.tree_tuning import SPECIES

    out = []
    rows = list(t["assets"])
    known = ", ".join(rows)
    seen: dict[str, str] = {}
    for r, a in t["assets"].items():
        for v in a["variants"]:
            if v in seen:
                out.append((f"trees.assets.{r}.variants.{v}", f"{v!r} is also a variant of {seen[v]!r}"))
            seen.setdefault(v, r)
    lo, hi = t["scale_band"]
    if lo > hi:
        out.append(("trees.scale_band", f"{t['scale_band']} runs backwards"))
    species = {s: groups_of(e) for s, e in t["species"].items()}
    for s, entry in t["species"].items():
        grouped = bool(entry) and isinstance(entry[0], list)
        seen_in: dict[str, int] = {}
        for gi, g in enumerate(species[s]):
            for i, r in enumerate(g):
                key = f"trees.species.{s}.{gi}.{i}" if grouped else f"trees.species.{s}.{i}"
                if r not in t["assets"]:
                    out.append((key, f"{r!r} is not a row in trees.assets ({known})"))
                elif r in seen_in:
                    out.append((key, f"{r!r} is also in group {seen_in[r]}"))
                seen_in.setdefault(r, gi)
    for s in SPECIES:
        if s not in t["species"]:
            out.append((f"trees.species.{s}", f"species {s!r} has no rows"))
    mix = t["mix"]
    last = None
    for i, m in enumerate(mix):
        below = m["below_m"]
        if below is None and i != len(mix) - 1:
            out.append((f"trees.mix.{i}.below_m", "null before the last row, only the last holds the rest"))
        elif below is not None and i == len(mix) - 1:
            out.append((f"trees.mix.{i}.below_m", f"{below} on the last row, which must be null"))
        if below is not None:
            if last is not None and below <= last:
                out.append((f"trees.mix.{i}.below_m", f"{below} does not rise past {last}"))
            last = below
        for r in m["weights"]:
            if r not in t["assets"]:
                out.append((f"trees.mix.{i}.weights.{r}", f"{r!r} is not a row in trees.assets ({known})"))
        if not any(w > 0 for w in m["weights"].values()):
            out.append((f"trees.mix.{i}.weights", "every weight is 0"))
            continue
        for s, groups in species.items():
            names = [r for g in groups for r in g]
            if not any(m["weights"].get(r, 0) > 0 for r in names):
                out.append((f"trees.species.{s}", f"no row of {names} has a weight above 0 in trees.mix.{i}"))
    if t.get("form_sigma") is not None:
        for r, a in t["assets"].items():
            if not any(m["weights"].get(r, 0) > 0 for m in mix):
                continue
            for v, x in a["variants"].items():
                if "width_m" not in x:
                    out.append((f"trees.assets.{r}.variants.{v}.width_m",
                                f"{v!r} has no width, and form_sigma weights by width over height"))
    return out


def check_rules(doc, label: str) -> dict:
    problems = rules_problems(doc)
    if problems:
        shown = "; ".join(f"{k}: {m}" for k, m in problems[:5])
        more = f" (and {len(problems) - 5} more)" if len(problems) > 5 else ""
        raise RulesError(f"land-use rules {label}: {shown}{more}")
    return doc


def load_rules(path: Path) -> dict:
    """read and check a rules file. raises RulesError naming the file and the key."""
    path = Path(path)
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except OSError as e:
        raise RulesError(f"land-use rules {path}: cannot read: {e}") from e
    except json.JSONDecodeError as e:
        raise RulesError(f"land-use rules {path}: not json: {e}") from e
    return check_rules(doc, str(path))


@cache
def default_rules() -> dict:
    return load_rules(DEFAULT_FILE)


def rules_sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def apply_rules(rules: dict) -> None:
    """put these rules into the tuning modules and the tree table, in place, so a name imported earlier
    sees them."""
    from site2sim.process import (
        ground_cover_tuning,
        ground_tuning,
        scatter_tuning,
        surface_tuning,
        tree_assets,
    )

    ground_tuning.apply(rules)
    surface_tuning.apply(rules)
    scatter_tuning.apply(rules)
    ground_cover_tuning.apply(rules)
    tree_assets.apply(rules)


def package_rules(folder: Path, block: dict | None) -> dict | None:
    """the rules a package was built with: its own copy, checked against the hash the manifest records.
    None when the manifest names none. raises RulesError naming the copy when it is missing or changed."""
    if not block:
        return None
    copy = Path(folder) / block["path"]
    if not copy.is_file():
        raise RulesError(f"land-use rules {copy}: the package's copy is missing")
    if rules_sha256(copy) != block["sha256"]:
        raise RulesError(f"land-use rules {copy}: changed since the build, its sha256 differs from site.json")
    return load_rules(copy)


@contextmanager
def use_rules(rules: dict | None):
    """apply rules for the block, then put the default back. None keeps whatever is applied."""
    if rules is None:
        yield
        return
    apply_rules(rules)
    try:
        yield
    finally:
        apply_rules(default_rules())
