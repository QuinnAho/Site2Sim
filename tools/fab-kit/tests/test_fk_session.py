"""the real session's own rules, against a stand-in for the MCP client. no editor."""
import fksession
import pytest


class Kit:
    def __init__(self, fail_times, msg):
        self.n, self.msg = 0, msg
        self.fail_times = fail_times

    def tool(self, s, toolset, tool, args, rec, clock):
        self.n += 1
        if self.n <= self.fail_times:
            raise RuntimeError(self.msg)
        return None, {"ok": True}


def session(kit):
    s = fksession.EditorSession({})
    s.kitmcp, s.s = kit, None
    return s


def test_a_busy_editor_is_asked_again(monkeypatch):
    monkeypatch.setattr(fksession.time, "sleep", lambda x: None)
    kit = Kit(2, "Not run: the Unreal Editor is running a slow task, which blocks editor tools.")
    assert session(kit)._call("T", "t", {}) == {"ok": True} and kit.n == 3


def test_any_other_error_is_not_retried(monkeypatch):
    monkeypatch.setattr(fksession.time, "sleep", lambda x: None)
    kit = Kit(5, "Fab has no such download")
    with pytest.raises(RuntimeError):
        session(kit)._call("T", "t", {})
    assert kit.n == 1


def test_a_busy_editor_that_stays_busy_gives_up(monkeypatch):
    monkeypatch.setattr(fksession.time, "sleep", lambda x: None)
    s = session(Kit(10 ** 6, "slow task"))
    s.busy_wait_sec = -1
    with pytest.raises(RuntimeError):
        s._call("T", "t", {})
