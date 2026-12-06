"""the editor verb's --ue-arg: each switch reaches the editor's command line in order, none adds nothing."""
import uekit


class Started(Exception):
    """stops do_editor right after Popen, so no editor is waited for."""


def start(kit, monkeypatch, argv):
    seen, real = {}, uekit.subprocess.Popen

    def popen(cmd, **kw):
        # git and tasklist still run, only the editor start is caught
        if not str(cmd[0]).endswith("UnrealEditor.exe"):
            return real(cmd, **kw)
        seen["argv"] = cmd
        raise Started

    monkeypatch.setattr(uekit, "take_mutex", lambda: None)
    monkeypatch.setattr(uekit, "refuse_if_unreal_running", lambda *a: None)
    monkeypatch.setattr(uekit.subprocess, "Popen", popen)
    try:
        uekit.main(argv)
    except Started:
        pass
    print(argv, "->", seen.get("argv"))
    return seen["argv"]


def test_switches_reach_the_editor_in_order(kit, monkeypatch):
    got = start(kit, monkeypatch, ["editor", "--ue-arg", "-EnablePlugins=NaniteAssemblyEditorUtils",
                                   "--ue-arg", "-ini:Engine:[/Script/Engine.RendererSettings]:r.X=1"])
    # the kit's own switches come first, then the two given, in the order given
    assert got[-2:] == ["-EnablePlugins=NaniteAssemblyEditorUtils",
                        "-ini:Engine:[/Script/Engine.RendererSettings]:r.X=1"]
    assert "-ModelContextProtocolStartServer" in got[:-2]


def test_no_switch_adds_nothing(kit, monkeypatch):
    got = start(kit, monkeypatch, ["editor"])
    assert got[-1] == "-LiveCoding=0"
