"""the json schemas in the repo's schemas/ folder, and a check that lists every way a document misses one."""

from __future__ import annotations

import json
from functools import cache

from jsonschema import Draft202012Validator

from site2sim.fetch import REPO_ROOT

SCHEMAS_DIR = REPO_ROOT / "schemas"
SITE_SCHEMA = "site.schema.json"
BUILD_SCHEMA = "build.schema.json"
REPORT_SCHEMA = "report.schema.json"


@cache
def validator(name: str) -> Draft202012Validator:
    schema = json.loads((SCHEMAS_DIR / name).read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def schema_errors(doc, name: str) -> list[str]:
    """every place doc breaks the schema, as 'path: message', sorted so the list is stable."""
    errs = validator(name).iter_errors(doc)
    return sorted(f"{'/'.join(map(str, e.absolute_path)) or '(top)'}: {e.message}" for e in errs)
