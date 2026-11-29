"""the land-use rule file: one json that says which paint layer each map class paints, which surface
each layer shows, and which scatter assets sit on which layers.

the default ships inside the package (rules/land_use.json). a request can name its own copy. the three
tuning modules (ground_tuning, surface_tuning, scatter_tuning) read their tables from here, so every
importer keeps working. thresholds and ramps are not here, they stay in code.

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
    return sorted(out)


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
    """put these rules into the three tuning modules, in place, so a name imported earlier sees them."""
    from site2sim.process import ground_tuning, scatter_tuning, surface_tuning

    ground_tuning.apply(rules)
    surface_tuning.apply(rules)
    scatter_tuning.apply(rules)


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
