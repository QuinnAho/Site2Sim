import json
import sys
from pathlib import Path

import pytest

KIT = Path(__file__).resolve().parents[1]
for p in (KIT, KIT / "tests"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

FIX = KIT / "tests" / "fixtures"
ASSETS = KIT.parents[0] / "site2sim-ue" / "assets"


@pytest.fixture
def tuning():
    """the real tuning, with one seller so a fake's scripted pages are asked once."""
    t = json.loads((KIT / "tuning.json").read_text(encoding="utf-8"))
    t["seller_ids"] = t["seller_ids"][:1]
    return t


@pytest.fixture
def details():
    return json.loads((FIX / "details.json").read_text(encoding="utf-8"))


@pytest.fixture
def install_first():
    return json.loads((FIX / "install_first_call.json").read_text(encoding="utf-8"))
