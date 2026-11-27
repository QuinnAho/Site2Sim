import os
from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def karma_mp4() -> Path:
    # data folder is not in git, so tests that need the clip skip when it is absent
    root = Path(__file__).resolve().parents[3]
    data = Path(os.environ.get("S2S_DATA_DIR", root / "data"))
    p = data / "flights" / "gopro_karma" / "karma.mp4"
    if not p.is_file():
        pytest.skip(f"karma.mp4 not found at {p} (set S2S_DATA_DIR)")
    return p
