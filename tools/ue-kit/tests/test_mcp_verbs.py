"""the mcp and smoke verbs against a fake server: every pass and fail path gives its reason in the line."""
import base64
import json
import time

import fakes
import kitmcp
import pytest
import uekit
from fakes import text, verdict

PNG_B64 = base64.b64encode(b"\x89PNG\r\n\x1a\nnot really").decode()
VK = "verify_kit.toolset.VerifyKit"


def mcp_answer(name, args):
    if name == "list_toolsets":
        return {"content": [text({"returnValue": [VK, "SceneCaptureToolset.SceneCaptureToolset"]})]}
    tool = args.get("tool_name")
    if tool == "good":
        return {"content": [text({"returnValue": json.dumps({"echo": args["arguments"]})}),
                            {"type": "image", "mimeType": "image/png", "data": PNG_B64}]}
    if tool == "empty":
        return {"content": []}
    return {"content": [{"type": "text", "text": f"Error: no tool named {tool}"}], "isError": True}


@pytest.fixture
def server():
    srv, port = fakes.serve(mcp_answer)
    yield port
    srv.shutdown()


def run(argv):
    t = time.monotonic()
    code = uekit.main(argv)
    return code, time.monotonic() - t


def run_record(root, verb):
    recs = sorted((root / ".runs").glob(f"*-uekit-{verb}/run.json"))
    return json.loads(recs[-1].read_text(encoding="utf-8"))


def test_good_call_passes_and_saves_the_image(kit, server, capsys):
    code, _ = run(["mcp", "call", "TS", "good", "--args", '{"n": 3}', "--port", str(server)])
    out = capsys.readouterr().out
    line = out.strip().splitlines()[-1]
    print(line)
    assert code == 0 and line.startswith("PASS uekit mcp (") and "call TS.good ok" in line
    assert '\\"n\\": 3' in out  # the reply text is printed before the verdict
    rec = run_record(kit, "mcp")
    assert rec["pass"] is True and rec["exitCode"] == 0
    saved = rec["metrics"]["images"]
    assert len(saved) == 1 and open(saved[0], "rb").read().startswith(b"\x89PNG")


def test_tool_error_fails_with_its_message(kit, server, capsys):
    code, _ = run(["mcp", "call", "TS", "nope", "--port", str(server)])
    line = verdict(capsys)
    assert code == 1 and line.startswith("FAIL uekit mcp (")
    assert "tool error: Error: no tool named nope" in line
    assert run_record(kit, "mcp")["pass"] is False


def test_reply_with_no_content_fails(kit, server, capsys):
    code, _ = run(["mcp", "call", "TS", "empty", "--port", str(server)])
    line = verdict(capsys)
    assert code == 1 and "reply has no content" in line


def test_refused_connection_fails_fast(kit, dead_port, capsys):
    code, secs = run(["mcp", "list", "--port", str(dead_port), "--timeout-sec", "5"])
    line = verdict(capsys)
    assert code == 1 and f"no MCP server at http://127.0.0.1:{dead_port}/mcp" in line
    assert secs < 10


def test_list_expect(kit, server, capsys):
    assert run(["mcp", "list", "--port", str(server), "--expect", VK])[0] == 0
    capsys.readouterr()
    code, _ = run(["mcp", "list", "--port", str(server), "--expect", "NoSuchToolset"])
    line = verdict(capsys)
    assert code == 1 and "reply does not contain 'NoSuchToolset'" in line


def test_bad_args_json_fails(kit, server, capsys):
    code, _ = run(["mcp", "call", "TS", "good", "--args", "{not json", "--port", str(server)])
    assert code == 1 and "--args is not JSON" in verdict(capsys)


def test_epic_client_against_the_fake_server(monkeypatch, tmp_path, server, capsys):
    """the same good call through Epic's own client, where an engine is installed."""
    try:
        engine = uekit.find_engine(uekit.load_config()["uproject_path"])
        mod = kitmcp.load_client_module(engine)
    except (uekit.Refuse, kitmcp.McpFail, OSError) as e:
        pytest.skip(f"no engine folder here, Epic's client not tested: {e}")
    real = uekit.load_config
    monkeypatch.setattr(uekit, "load_config", lambda: {**real(), "root": tmp_path})
    monkeypatch.setattr(kitmcp, "load_client_module", lambda _e: mod)
    code, _ = run(["mcp", "call", "TS", "good", "--port", str(server)])
    line = verdict(capsys)
    assert code == 0 and "call TS.good ok, 1 text, 1 image parts" in line


# readiness: a fresh editor answers but refuses tools while a slow task runs

BUSY = "Not run: the Unreal Editor is running a slow task, which blocks editor tools."
READY_CFG = {"timeout_sec": 5, "busy_marker": "running a slow task", "ready_wait_sec": 2,
             "ready_retry_sec": 0.01}


def busy_server(busy_calls):
    """a fake editor that refuses the first busy_calls tool calls with the slow task message."""
    seen = []

    def answer(name, args):
        seen.append(name)
        if len(seen) <= busy_calls:
            return {"content": [{"type": "text", "text": BUSY}], "isError": True}
        return mcp_answer(name, args)
    srv, port = fakes.serve(answer)
    return srv, f"http://127.0.0.1:{port}/mcp", seen


def test_wait_ready_retries_while_busy():
    srv, url, seen = busy_server(3)
    waited = kitmcp.wait_ready(fakes.StandInModule, url, READY_CFG, time.monotonic, time.sleep)
    srv.shutdown()
    print("calls", seen, "waited", waited)
    assert seen == ["list_toolsets"] * 4 and waited < 2


def test_wait_ready_gives_up_on_a_busy_editor():
    srv, url, seen = busy_server(10_000)
    with pytest.raises(kitmcp.McpFail, match="running a slow task") as e:
        kitmcp.wait_ready(fakes.StandInModule, url, READY_CFG, time.monotonic, time.sleep)
    srv.shutdown()
    print("calls", len(seen), "reason", e.value)
    assert len(seen) > 1


def test_wait_ready_does_not_retry_other_errors(dead_port):
    sleeps = []
    with pytest.raises(kitmcp.McpFail, match="no MCP server"):
        kitmcp.wait_ready(fakes.StandInModule, f"http://127.0.0.1:{dead_port}/mcp", READY_CFG,
                          time.monotonic, sleeps.append)
    assert sleeps == []  # failed on the first try, no retry


def test_ask_quit_sends_quit_editor_and_ignores_the_canceled_reply():
    asked = []

    def answer(name, args):
        asked.append(args)
        return {"content": [{"type": "text", "text": "Canceled"}], "isError": True}
    srv, port = fakes.serve(answer)
    reason = kitmcp.ask_quit(fakes.StandInModule, f"http://127.0.0.1:{port}/mcp", "PY.Tools", 5)
    srv.shutdown()
    print("asked", asked, "reason", reason)
    assert reason is None and asked[0]["tool_name"] == "execute_python"
    assert "quit_editor()" in asked[0]["arguments"]["script"]["content"]


def test_ask_quit_reports_a_dead_server(dead_port):
    reason = kitmcp.ask_quit(fakes.StandInModule, f"http://127.0.0.1:{dead_port}/mcp", "PY.Tools", 5)
    assert reason and "no MCP server" in reason


# smoke

SCENARIO = {"level": "/Game/Probe/flat", "height_tol_cm": 5.0, "landscape_resolution": 127,
            "points": [{"name": "a", "x_cm": 0.0, "y_cm": 0.0, "z_cm": 1000.0},
                       {"name": "b", "x_cm": 100.0, "y_cm": 0.0, "z_cm": 2000.0}],
            "poses": [{"name": "p", "location": {"x": 0, "y": 0, "z": 0}, "rotation": {"pitch": 0, "yaw": 0,
                                                                                       "roll": 0},
                       "fov": 60.0, "mode": "Unlit", "width": 64, "height": 32}]}


def smoke_server(ground_z, spread=30.0):
    """a fake editor with VerifyKit, whose ground sits at ground_z(x) cm."""
    def answer(name, args):
        if name == "list_toolsets":
            return {"content": [text({"returnValue": [VK]})]}
        tool, a = args["tool_name"], args["arguments"]
        if tool == "execute_python":
            assert "/Game/Probe/flat" in a["script"]["content"]
            rv = "loaded 2 actor descs"
        elif tool == "level_summary":
            rv = json.dumps({"level": "/Game/Probe/flat.flat", "landscapes": [{"resolution": [127, 127]}]})
        elif tool == "trace_points":
            pts = zip(a["xs"], a["ys"], strict=True)
            rv = json.dumps({"points": [{"x": x, "y": y, "hit": True,
                                         "location": {"x": x, "y": y, "z": ground_z(x)}} for x, y in pts]})
        elif tool == "capture_pose":
            rv = json.dumps({"path": "p.png", "width": a["width"], "height": a["height"], "spread": spread})
        else:
            return {"content": [{"type": "text", "text": "unknown"}], "isError": True}
        return {"content": [text({"returnValue": rv})]}
    return fakes.serve(answer)


def smoke(kit, monkeypatch, port, *extra):
    real = uekit.load_config
    monkeypatch.setattr(uekit, "load_config", lambda: {**real(), "mcp_ports": {"editor": port}})
    scn = kit / "scenario.json"
    scn.write_text(json.dumps(SCENARIO), encoding="utf-8")
    return run(["smoke", str(scn), *extra])


def test_smoke_passes_on_the_right_ground(kit, monkeypatch, capsys):
    srv, port = smoke_server(lambda x: 1000.0 + x * 10 + 1.5)  # 1.5 cm off at both points
    code, _ = smoke(kit, monkeypatch, port, "--no-open")
    srv.shutdown()
    line = verdict(capsys)
    assert code == 0 and line.startswith("PASS uekit smoke (")
    assert "resolution 127" in line and "2/2 heights within 5 cm (worst 1.5 cm)" in line
    assert "frame p 64x32 spread 30.0" in line


def test_smoke_fails_on_flat_ground(kit, monkeypatch, capsys):
    srv, port = smoke_server(lambda x: 1600.0)  # 600 cm above a, 400 cm below b
    code, _ = smoke(kit, monkeypatch, port, "--no-open")
    srv.shutdown()
    line = verdict(capsys)
    assert code == 1 and "heights 0/2 within 5 cm, worst a off by 600.0 cm" in line


def test_smoke_fails_without_an_editor_and_does_not_open_one(kit, monkeypatch, dead_port, capsys):
    monkeypatch.setattr(uekit, "do_editor", lambda *a: pytest.fail("smoke tried to open an editor"))
    code, secs = smoke(kit, monkeypatch, dead_port, "--no-open")
    line = verdict(capsys)
    assert code == 1 and f"no editor answers on port {dead_port} and --no-open was given" in line
    assert secs < 15
