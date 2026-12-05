"""s2sue from a worktree: --project hands the main checkout's project to the kit, and a build that ran
another checkout's steps fails. no unreal, the kit call is stubbed."""
import argparse
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import s2sue  # noqa: E402

CFG = json.loads((Path(s2sue.HERE) / "s2sue.json").read_text(encoding="utf-8"))


def build_with(tmp_path, monkeypatch, code_from):
    """runs do_build with a kit stub that writes code_from where the runner would."""
    seen = {}

    def fake_call(cfg, argv, rec):
        env = dict(a.split("=", 1) for a in argv[argv.index("--env") + 1::2] if "=" in a)
        seen["env"] = env
        if code_from is not None:
            info = json.dumps({"code_from": str(code_from)})
            Path(env["S2S_CODE_FROM_OUT"]).write_text(info, encoding="utf-8")
        return "PASS uekit run (1.0s) - built"

    monkeypatch.setattr(s2sue, "uekit_call", fake_call)
    pkg = tmp_path / "pkg"
    (pkg / "unreal").mkdir(parents=True)
    (pkg / "unreal" / "build.json").write_text("{}", encoding="utf-8")
    args = argparse.Namespace(package=str(pkg), level="/Game/Sites/x/x", steps="step_terrain",
                              scatter_params=None)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    rec = {"steps": []}
    return s2sue.do_build(args, CFG, run_dir, rec), rec, seen


def test_own_code_is_this_checkouts_plugin():
    want = s2sue.ROOT / "ue/Plugins/Site2SimBuild/Content/Python/site2sim_build"
    print(s2sue.own_code(CFG), want)
    assert s2sue.same_folder(s2sue.own_code(CFG), want)
    assert (want / "__init__.py").is_file()


def test_build_passes_when_the_steps_are_this_checkouts(tmp_path, monkeypatch):
    line, rec, seen = build_with(tmp_path, monkeypatch, s2sue.own_code(CFG))
    print(line, rec["code_from"])
    assert line.startswith("PASS")
    assert "S2S_CODE_FROM_OUT" in seen["env"]


def test_build_fails_when_the_steps_came_from_another_checkout(tmp_path, monkeypatch):
    other = tmp_path / "main" / "ue/Plugins/Site2SimBuild/Content/Python/site2sim_build"
    with pytest.raises(s2sue.Fail) as e:
        build_with(tmp_path, monkeypatch, other)
    print(e.value)
    assert "not this checkout's" in str(e.value)


def test_build_fails_when_the_runner_says_nothing(tmp_path, monkeypatch):
    with pytest.raises(s2sue.Fail) as e:
        build_with(tmp_path, monkeypatch, None)
    print(e.value)
    assert "did not say where" in str(e.value)


def test_project_flag_is_handed_to_the_kit(tmp_path, monkeypatch, capsys):
    proj = tmp_path / "Main.uproject"
    proj.write_text("{}", encoding="utf-8")
    monkeypatch.setenv(s2sue.uekit.PROJECT_ENV, "x")
    monkeypatch.delenv(s2sue.uekit.PROJECT_ENV)
    monkeypatch.setattr(s2sue, "ROOT", tmp_path)
    got = {}

    def fake_build(args, cfg, run_dir, rec):
        got["env"] = s2sue.os.environ.get(s2sue.uekit.PROJECT_ENV)
        return "built"

    monkeypatch.setattr(s2sue, "do_build", fake_build)
    code = s2sue.main(["build", str(tmp_path), "--level", "/Game/Sites/x/x", "--project", str(proj)])
    out = capsys.readouterr().out.strip().splitlines()[-1]
    print(out, got)
    assert code == 0
    assert got["env"] == str(proj.resolve())


def test_project_flag_with_a_bad_path_fails(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv(s2sue.uekit.PROJECT_ENV, "x")
    monkeypatch.delenv(s2sue.uekit.PROJECT_ENV)
    monkeypatch.setattr(s2sue, "ROOT", tmp_path)
    code = s2sue.main(["build", str(tmp_path), "--level", "/Game/Sites/x/x",
                       "--project", str(tmp_path / "Nope.uproject")])
    out = capsys.readouterr().out.strip().splitlines()[-1]
    print(out)
    assert code == 1
    assert "not an existing .uproject file" in out
