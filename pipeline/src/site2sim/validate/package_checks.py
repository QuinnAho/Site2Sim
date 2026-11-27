"""the site package checks: site2sim's own part, registered in the generic registry.

each check reads the package through SitePackage and returns an Outcome with its measured value.
a check is marked gating only when a fault in faults.py turns it red (a test enforces that).
"""

from __future__ import annotations

from site2sim.checks.registry import Outcome, Registry
from site2sim.package import SCHEMA_VERSION
from site2sim.package.schema import SITE_SCHEMA, schema_errors
from site2sim.validate.subject import SitePackage

REGISTRY = Registry()


def _major(v: str) -> str:
    return str(v).split(".", 1)[0]


@REGISTRY.check(
    "manifest.schema", "site.json fits schemas/site.schema.json, at a schema version this validator knows",
    stage="gating", threshold=0, unit="errors",
)
def manifest_schema(pkg: SitePackage) -> Outcome:
    m = pkg.manifest
    errs = schema_errors(m, SITE_SCHEMA)
    if _major(m.get("schema_version", "")) != _major(SCHEMA_VERSION):
        errs.insert(0, f"schema_version {m.get('schema_version')!r} is not major {_major(SCHEMA_VERSION)}")
    return Outcome(not errs, len(errs), "; ".join(errs[:3]) or "fits", "site.json")
