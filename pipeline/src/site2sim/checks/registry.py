"""a check registry: each check has an id, a rule in words, a severity and a stage in its life.

generic on purpose (decision d-002): nothing here knows what a site or a layer is. a check is a
function from a subject to an Outcome. one that raises is a failed check with the error as its
evidence, never a crash of the whole run.
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

SEVERITIES = ("error", "warning", "info")
# a check's life: written down, prints a number, went green and red on a fault, fails the build
STAGES = ("proposed", "measured", "proven", "gating")


@dataclass(frozen=True)
class Outcome:
    passed: bool
    measured: Any = None  # a number where there is one, else a short structure
    evidence: str = ""
    where: str | None = None  # a file, a tile or a pose


@dataclass(frozen=True)
class Check:
    id: str
    rule: str
    severity: str
    stage: str
    fn: Callable[[Any], Outcome]
    threshold: Any = None
    unit: str | None = None

    def __post_init__(self) -> None:
        if self.severity not in SEVERITIES:
            raise ValueError(f"check {self.id}: severity {self.severity!r} is not one of {SEVERITIES}")
        if self.stage not in STAGES:
            raise ValueError(f"check {self.id}: stage {self.stage!r} is not one of {STAGES}")
        if not self.rule.strip():
            raise ValueError(f"check {self.id} has no rule in words")


@dataclass(frozen=True)
class Result:
    check: Check
    passed: bool | None  # none: proposed, so not run
    measured: Any
    evidence: str
    where: str | None
    seconds: float

    @property
    def gates(self) -> bool:
        """true when this result fails the run: a gating error check that did not pass."""
        return self.check.stage == "gating" and self.check.severity == "error" and self.passed is False


def plain(v):
    """numbers and containers as plain json values. nan and inf become strings, json has neither."""
    if isinstance(v, dict):
        return {str(k): plain(x) for k, x in v.items()}
    if isinstance(v, list | tuple):
        return [plain(x) for x in v]
    if hasattr(v, "item") and callable(v.item):  # numpy scalars
        v = v.item()
    if isinstance(v, float) and not math.isfinite(v):
        return str(v)
    return v


class Registry:
    def __init__(self) -> None:
        self._checks: dict[str, Check] = {}

    def add(self, check: Check) -> Check:
        if check.id in self._checks:
            raise ValueError(f"check id {check.id!r} is registered twice")
        self._checks[check.id] = check
        return check

    def check(self, id: str, rule: str, *, severity: str = "error", stage: str = "measured",
              threshold=None, unit: str | None = None):
        """decorator form of add."""
        def wrap(fn):
            self.add(Check(id, rule, severity, stage, fn, threshold, unit))
            return fn
        return wrap

    @property
    def checks(self) -> list[Check]:
        return list(self._checks.values())

    def get(self, id: str) -> Check:
        return self._checks[id]

    def run(self, subject) -> list[Result]:
        out = []
        for c in self._checks.values():
            t0 = time.perf_counter()
            if c.stage == "proposed":
                out.append(Result(c, None, None, "proposed, not run yet", None, 0.0))
                continue
            try:
                o = c.fn(subject)
            except Exception as e:  # noqa: BLE001 - a broken input is a failed check, not a crash
                o = Outcome(False, None, f"error: {type(e).__name__}: {e}")
            dt = time.perf_counter() - t0
            out.append(Result(c, bool(o.passed), plain(o.measured), o.evidence, o.where, dt))
        return out
