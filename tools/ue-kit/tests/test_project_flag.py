"""the --project flag: it wins for one call, a bad path is refused, and no flag changes nothing."""
import uekit


def line(capsys):
    return capsys.readouterr().out.strip().splitlines()[-1]


def test_no_flag_keeps_the_configured_project(kit, tmp_path, monkeypatch, capsys):
    seen = {}
    monkeypatch.setattr(uekit, "find_engine", lambda p: seen.setdefault("p", p) and tmp_path)
    code = uekit.main(["info"])
    print(line(capsys), seen)
    assert code == 0
    assert seen["p"].name == "Site2Sim.uproject"


def test_flag_wins_over_the_configured_project(kit, tmp_path, monkeypatch, capsys):
    other = tmp_path / "Other.uproject"
    other.write_text("{}", encoding="utf-8")
    seen = {}
    monkeypatch.setattr(uekit, "find_engine", lambda p: seen.setdefault("p", p) and tmp_path)
    code = uekit.main(["info", "--project", str(other)])
    out = line(capsys)
    print(out, seen)
    assert code == 0
    assert seen["p"] == other.resolve()
    assert "project Other.uproject" in out


def test_missing_file_is_refused_with_a_reason(kit, tmp_path, capsys):
    code = uekit.main(["run", "x.py", "--project", str(tmp_path / "Nope.uproject")])
    out = line(capsys)
    print(out)
    assert code == 1
    assert out.startswith("FAIL uekit run")
    assert "not an existing .uproject file" in out


def test_wrong_extension_is_refused(kit, tmp_path, capsys):
    f = tmp_path / "a.txt"
    f.write_text("x", encoding="utf-8")
    code = uekit.main(["info", "--project", str(f)])
    out = line(capsys)
    print(out)
    assert code == 1
    assert "not an existing .uproject file" in out
