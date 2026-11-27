import socket
import sys
from pathlib import Path

import pytest

KIT = Path(__file__).resolve().parents[1]
for p in (KIT, KIT / "tests", KIT / "VerifyKit" / "Content" / "Python"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import fakes  # noqa: E402
import kitmcp  # noqa: E402
import uekit  # noqa: E402


@pytest.fixture
def kit(monkeypatch, tmp_path):
    """uekit with its runs in tmp_path, no engine folder and the stand-in client."""
    real = uekit.load_config

    def cfg():
        c = real()
        c["root"] = tmp_path
        return c

    monkeypatch.setattr(uekit, "load_config", cfg)
    monkeypatch.setattr(uekit, "find_engine", lambda _uproject: tmp_path / "no-engine")
    monkeypatch.setattr(kitmcp, "load_client_module", lambda _engine: fakes.StandInModule)
    return tmp_path


@pytest.fixture
def dead_port():
    """a port nothing listens on, so a connection is refused."""
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port

