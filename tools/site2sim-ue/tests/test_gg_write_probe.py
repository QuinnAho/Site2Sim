"""the fixture's write probe, run before the editor starts (D-068). no unreal."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "probes"))
import gg_fixture_mcp as F  # noqa: E402


def test_a_writable_folder_passes_and_keeps_nothing(tmp_path):
    why = F.write_probe(tmp_path, 4)
    left = list(tmp_path.iterdir())
    print("why:", why, "left:", left)
    assert why is None
    assert left == []


def test_a_folder_under_a_file_fails_with_the_reason(tmp_path):
    # a folder inside a plain file can never be written, on any os
    f = tmp_path / "a_file"
    f.write_text("x", encoding="utf-8")
    why = F.write_probe(f / "out", 4)
    print("why:", why)
    assert why
    assert list(tmp_path.iterdir()) == [f]


def test_the_default_size_is_64_mib():
    assert F.WRITE_PROBE_MIB == 64
