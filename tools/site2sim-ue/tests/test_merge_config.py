"""the project's editor config holds the same landscape merge variables the terrain step sets (D-038).

the build sets them itself. the config line is for a paint stroke by hand in the owner's editor, which
merges the same way. [SystemSettingsEditor] is read by the editor only (SystemSettings.cpp, GetSectionName),
so a packaged game keeps the engine's default.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "ue" / "Plugins" / "Site2SimBuild" / "Content" / "Python"))
from site2sim_build import tuning as T  # noqa: E402

SECTION = "SystemSettingsEditor"


def section(text: str, name: str) -> dict:
    """key=value lines under [name], up to the next section. comments and blank lines are skipped"""
    out, inside = {}, False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("[") and line.endswith("]"):
            inside = line[1:-1] == name
        elif inside and line and not line.startswith(";") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def missing(text: str, want: dict) -> list:
    got = section(text, SECTION)
    return [f"{k}={v}" for k, v in want.items() if got.get(k) != str(v)]


def test_the_parser_reads_one_section_only():
    text = "[SystemSettings]\nr.A=1\n\n[SystemSettingsEditor]\n; a note\nr.A = 0\n[Other]\nr.A=5\n"
    assert section(text, SECTION) == {"r.A": "0"}
    assert missing(text, {"r.A": 0}) == []
    assert missing(text, {"r.A": 1}) == ["r.A=1"]
    assert missing("[SystemSettings]\nr.A=0\n", {"r.A": 0}) == ["r.A=0"]


def test_the_editor_config_has_the_merge_variables():
    text = (ROOT / "ue" / "Config" / "DefaultEngine.ini").read_text(encoding="utf-8-sig")
    gap = missing(text, T.LANDSCAPE_MERGE_CVARS)
    print(gap)
    assert T.LANDSCAPE_MERGE_CVARS, "the terrain step sets no merge variables"
    assert gap == [], f"ue/Config/DefaultEngine.ini [{SECTION}] is missing {gap}"
