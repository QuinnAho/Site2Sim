from pathlib import Path

import pytest


@pytest.fixture
def sites(tmp_path, monkeypatch) -> Path:
    # every fetch in a test writes under tmp, never the repo's sites/
    root = tmp_path / "sites"
    monkeypatch.setenv("S2S_SITES_DIR", str(root))
    return root
