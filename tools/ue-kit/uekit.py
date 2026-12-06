#!/usr/bin/env python3
"""Generic Unreal kit: run an editor Python script headless and tell the truth.

Standard library only, Windows only. Project facts live in tools/ue-kit.json.
Verbs: info, run <script.py> [--ue-arg <switch>]... [--env KEY=VALUE]... [--no-progress-sec N],
editor [--stop] [--ue-arg <switch>]...,
mcp list|describe <toolset>|call <toolset> <tool> [--args <json>] [--expect <text>]...,
smoke <scenario.json> [--level <path>] [--no-open].
info and run take --project <uproject> to replace the configured project for that call. env
UEKIT_UPROJECT does the same for every verb, so a worktree can use the main checkout's project.
A run passes only when the exit code is 0, the engine's result file says "ok"
and the script wrote its own sentinel JSON (path in env UEKIT_SENTINEL).
An mcp call passes only on a reply with content and no tool error. A smoke passes only
when every expectation in its scenario holds.
The last output line is PASS|FAIL uekit <verb> (time) - note, exit 0 only on PASS.
Epic's agent tools are called from the engine folder, never copied.
"""
import argparse
import ctypes
import json
import os
import subprocess
import sys
import time
from ctypes import wintypes
from datetime import UTC, datetime
from pathlib import Path

import kitmcp
import kitsmoke

HERE = Path(__file__).resolve().parent
MUTEX_NAME = "Local\\uekit-one-unreal-at-a-time"
LAUNCHER_DAT = Path(os.environ.get("ProgramData", "C:/ProgramData")) / \
    "Epic/UnrealEngineLauncher/LauncherInstalled.dat"
UNREAL_EXES = ("unrealeditor.exe", "unrealeditor-cmd.exe")
CODES = {1: "error", 3: "fatal or crash", 124: "engine timeout", 125: "no progress",
         126: "hang", 130: "killed"}


class Refuse(Exception):
    """A failure with a plain reason, shown in the verdict line."""


def git(args, cwd):
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=30)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


PROJECT_ENV = "UEKIT_UPROJECT"


def load_config():
    """the kit's config, its runs under the checkout it runs from. env UEKIT_UPROJECT names another
    project, so a worktree can build in the main checkout's project, which holds the installed packs."""
    root = Path(git(["rev-parse", "--show-toplevel"], HERE) or HERE.parents[1])
    cfg = json.loads((HERE.parent / "ue-kit.json").read_text(encoding="utf-8"))
    cfg["root"] = root
    cfg["uproject_path"] = (root / cfg["uproject"]).resolve()
    use_project(cfg, os.environ.get(PROJECT_ENV), f"env {PROJECT_ENV}")
    return cfg


def use_project(cfg, project, said="--project"):
    """--project (or the env) replaces the configured project for this call only."""
    if project:
        path = Path(project).resolve()
        if path.suffix.lower() != ".uproject" or not path.is_file():
            raise Refuse(f"{said} is not an existing .uproject file: {project}")
        cfg["uproject_path"] = path


def find_engine(uproject):
    """Engine root: env UE_ROOT, else the launcher's record for EngineAssociation."""
    env = os.environ.get("UE_ROOT")
    if env:
        return Path(env)
    assoc = json.loads(uproject.read_text(encoding="utf-8")).get("EngineAssociation", "")
    try:
        entries = json.loads(LAUNCHER_DAT.read_text(encoding="utf-8"))["InstallationList"]
    except (OSError, ValueError, KeyError):
        raise Refuse("no UE_ROOT and the launcher install record is unreadable") from None
    for e in entries:
        if e.get("AppName") == f"UE_{assoc}":
            return Path(e["InstallLocation"])
    raise Refuse(f"engine {assoc} not found in the launcher record (set UE_ROOT)")


def engine_version(engine):
    try:
        v = json.loads((engine / "Engine/Build/Build.version").read_text(encoding="utf-8"))
        return f"{v['MajorVersion']}.{v['MinorVersion']}.{v['PatchVersion']}"
    except (OSError, ValueError, KeyError):
        return "unknown"


def running_unreal():
    """pids of any Unreal editor process on the machine."""
    r = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True)
    pids = []
    for line in r.stdout.splitlines():
        parts = [p.strip('"') for p in line.split('","')]
        if len(parts) > 1 and parts[0].lower() in UNREAL_EXES:
            pids.append(int(parts[1]))
    return pids


def registry_list(engine, project):
    """Epic's instance registry, called from the engine folder."""
    tool = engine / "Engine/Extras/AgentTools/ue_instances.py"
    r = subprocess.run([sys.executable, str(tool), "list", "--project", str(project), "--json"],
                       capture_output=True, text=True)
    try:
        return json.loads(r.stdout) if r.stdout.strip() else []
    except ValueError:
        return []


def kill_tree(pid, force=True):
    subprocess.run(["taskkill", "/T", *(["/F"] if force else []), "/PID", str(pid)], capture_output=True)


def take_mutex():
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = wintypes.HANDLE
    k32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    h = k32.CreateMutexW(None, True, MUTEX_NAME)
    if not h:
        raise Refuse("could not create the one-unreal mutex")
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        k32.CloseHandle(h)
        raise Refuse("another uekit verb holds the one-unreal lock")
    return h  # held until the process exits


def refuse_if_unreal_running(cfg, engine):
    pids = running_unreal()
    if pids:
        raise Refuse(f"an Unreal process is already running (pid {', '.join(map(str, pids))})")
    if registry_list(engine, cfg["uproject_path"]):
        raise Refuse("Unreal's instance registry lists an instance on this project")


def proc_facts(pid):
    """(start time as FILETIME int, exe path) of a live pid, or None."""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    h = k32.OpenProcess(0x1000, False, pid)
    if not h:
        return None
    try:
        c, e, k, u = (wintypes.FILETIME() for _ in range(4))
        if not k32.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(k), ctypes.byref(u)):
            return None
        buf = ctypes.create_unicode_buffer(1024)
        n = wintypes.DWORD(1024)
        if not k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
            return None
        return (c.dwHighDateTime << 32) | c.dwLowDateTime, buf.value
    finally:
        k32.CloseHandle(h)


def first_error(result):
    """The script's own error from the engine's result file (last LogPython line)."""
    log = (result or {}).get("log")
    errors = [str(e) for e in (log.get("first_errors") or [])] if isinstance(log, dict) else []
    py = [e for e in errors if e.startswith("LogPython:") and "Traceback" not in e and "File \"" not in e]
    pick = py[-1] if py else (errors[0] if errors else None)
    return pick[:200] if pick else None


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def do_run(args, cfg, engine, run_dir, rec):
    script = Path(args.script).resolve()
    if not script.is_file():
        raise Refuse(f"script not found: {args.script}")
    timeout = args.timeout_sec or cfg["run_timeout_sec"]
    exe = engine / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
    if not exe.is_file():
        raise Refuse("UnrealEditor-Cmd.exe not found in the engine folder")
    log, result_file, sentinel = (run_dir / n for n in ("unreal.log", "result.json", "sentinel.json"))
    argv = [str(exe), str(cfg["uproject_path"]), "-AgentMode"]
    if args.form == "commandlet":
        argv += ["-run=pythonscript", f"-script={script}"]
    else:
        argv += [f"-ExecutePythonScript={script}"]
    argv += [f"-ResultFile={result_file}", f"-abslog={run_dir / 'engine.log'}",
             f"-ExitTimeout={timeout}",
             f"-NoProgressTimeout={args.no_progress_sec or cfg['no_progress_sec']}"]
    argv += args.ue_arg
    extra = {}
    for kv in args.env:
        key, sep, value = kv.partition("=")
        if not sep or not key:
            raise Refuse(f"--env wants KEY=VALUE, got {kv!r}")
        extra[key] = value
    env = {**os.environ, **extra, "UEKIT_SENTINEL": str(sentinel), "MSYS_NO_PATHCONV": "1"}
    rec["steps"].append({"name": "unreal", "command": " ".join(argv), "env": extra})
    outer_hit = False
    with open(log, "wb") as lf:
        proc = subprocess.Popen(argv, env=env, stdout=lf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
        try:
            code = proc.wait(timeout=timeout + 60)
        except subprocess.TimeoutExpired:
            outer_hit = True
            code = -1
    kill_tree(proc.pid)  # always sweep helpers (zenserver, shader workers)
    proc.wait()
    rec["steps"][0].update(exitCode=code, outerTimeout=outer_hit, logPath=str(log))
    result = read_json(result_file)
    rec["resultReason"] = (result or {}).get("reason")
    sent = read_json(sentinel)
    if isinstance(sent, dict) and isinstance(sent.get("metrics"), dict):
        rec["metrics"] = sent["metrics"]
    detail = first_error(result)
    suffix = f": {detail}" if detail else ""
    if outer_hit:
        raise Refuse(f"timed out, outer limit {timeout + 60}s hit and the process tree was killed")
    if code != 0:
        code = -1 if code == 0xFFFFFFFF else code
        raise Refuse(f"exit {code} ({CODES.get(code, 'failed')}), result reason "
                     f"{rec['resultReason']}{suffix}")
    if result is None:
        raise Refuse("exit 0 but no result file")
    if result.get("reason") != "ok":
        raise Refuse(f"exit 0 but result reason is {result.get('reason')}{suffix}")
    if not sentinel.is_file():
        raise Refuse("script ended clean but wrote no sentinel")
    if not isinstance(sent, dict):
        raise Refuse("sentinel is not valid JSON")
    return sent.get("note") or "sentinel ok"


def finish(verb, ok, t0, started, rec, run_dir, root, note):
    duration = time.monotonic() - t0
    rec.update(schema=1, verb=verb, gitCommit=git(["rev-parse", "HEAD"], root),
               gitDirty=bool(git(["status", "--porcelain"], root)), startedUtc=started.isoformat(),
               durationSec=round(duration, 2), exitCode=0 if ok else 1, reason=None if ok else note)
    rec["pass"] = ok
    if run_dir is not None:
        try:
            (run_dir / "run.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
            with open(run_dir.parent / "history.jsonl", "a", encoding="utf-8") as h:
                h.write(json.dumps(rec) + "\n")
        except OSError as e:
            ok, note = False, f"could not write run record: {e}"
    print(f"{'PASS' if ok else 'FAIL'} uekit {verb} ({duration:.1f}s) - {note}")
    return 0 if ok else 1


def do_editor(args, cfg, engine):
    root, port = cfg["root"], cfg["mcp_ports"]["editor"]
    pidfile = root / cfg["runs_dir"] / "editor.pid.json"
    if args.stop:
        info = read_json(pidfile)
        if not info:
            raise Refuse("no editor pid file, nothing of ours to stop")
        facts = proc_facts(info["pid"])
        if facts is None:
            pidfile.unlink(missing_ok=True)
            return "recorded editor already gone"
        if facts[0] != info["startTime"] or facts[1].lower() != info["exe"].lower():
            raise Refuse(f"pid {info['pid']} no longer matches the recorded editor, not stopping it")
        # taskkill without /F never closed the editor in 30 s, quit_editor closes it in about 6
        wait = cfg["editor_quit_wait_sec"]
        kitmcp.ask_quit(kitmcp.load_client_module(engine), kitmcp.url_for(info.get("port", port), cfg),
                        cfg["verify_kit"]["python_toolset"], wait)
        t = time.monotonic()
        while proc_facts(info["pid"]) is not None and time.monotonic() - t < wait:
            time.sleep(1)
        how = "quit"
        if proc_facts(info["pid"]) is not None:
            kill_tree(info["pid"])
            time.sleep(2)
            how = "killed after no quit"
        pidfile.unlink(missing_ok=True)
        return f"stopped editor pid {info['pid']} ({how})"
    refuse_if_unreal_running(cfg, engine)
    exe = engine / "Engine/Binaries/Win64/UnrealEditor.exe"
    argv = [str(exe), str(cfg["uproject_path"]), "-ModelContextProtocolStartServer",
            f"-ModelContextProtocolPort={port}", "-LiveCoding=0"]
    # a plugin or setting a trial needs goes on the command line, never in the project's files
    argv += getattr(args, "ue_arg", [])
    flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    proc = subprocess.Popen(argv, env={**os.environ, "MSYS_NO_PATHCONV": "1"}, creationflags=flags,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    facts = proc_facts(proc.pid)
    pidfile.parent.mkdir(parents=True, exist_ok=True)
    pidfile.write_text(json.dumps({"pid": proc.pid, "startTime": facts[0] if facts else 0,
                                   "exe": facts[1] if facts else str(exe), "port": port}), encoding="utf-8")
    smoke = engine / "Engine/Extras/AgentTools/mcp/mcp_smoke.py"
    wait = cfg["editor_wait_sec"]
    try:
        r = subprocess.run([sys.executable, str(smoke), "wait", "--port", str(port),
                            "--seconds", str(wait)], capture_output=True, text=True, timeout=wait + 30)
        ok = r.returncode == 0
    except subprocess.TimeoutExpired:
        ok = False
    if not ok:
        kill_tree(proc.pid)
        pidfile.unlink(missing_ok=True)
        raise Refuse(f"editor MCP port {port} did not answer within {wait}s, editor killed")
    try:
        busy = kitmcp.wait_ready(kitmcp.load_client_module(engine), kitmcp.url_for(port, cfg), cfg["mcp"],
                                 time.monotonic, time.sleep)
    except kitmcp.McpFail as e:
        kill_tree(proc.pid)
        pidfile.unlink(missing_ok=True)
        raise Refuse(f"editor MCP port {port} answers but runs no tools: {e}, editor killed") from None
    return f"editor pid {proc.pid} on MCP port {port}, tools ready after {busy:.0f}s busy"


def add_mcp_parser(sub):
    m = sub.add_parser("mcp")
    acts = m.add_subparsers(dest="action", required=True)
    acts.add_parser("list")
    acts.add_parser("describe").add_argument("toolset")
    c = acts.add_parser("call")
    c.add_argument("toolset")
    c.add_argument("tool")
    c.add_argument("--args", default="", help="the tool's arguments as a JSON object")
    for p in acts.choices.values():
        p.add_argument("--port", type=int, help="MCP port, default from the config")
        p.add_argument("--timeout-sec", type=float)
        p.add_argument("--expect", action="append", default=[], help="text the reply must hold, repeatable")


def run_dir_for(cfg, stamp, verb):
    d = cfg["root"] / cfg["runs_dir"] / f"{stamp}-uekit-{verb}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def main(argv=None):
    sys.stdout.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="verb", required=True)
    i = sub.add_parser("info")
    i.add_argument("--project", help="a .uproject to use instead of the configured one")
    r = sub.add_parser("run")
    r.add_argument("script")
    r.add_argument("--project", help="a .uproject to use instead of the configured one")
    r.add_argument("--form", choices=["commandlet", "editor"], default="commandlet")
    r.add_argument("--timeout-sec", type=int)
    r.add_argument("--ue-arg", action="append", default=[], help="engine switch, repeatable")
    r.add_argument("--env", action="append", default=[], help="KEY=VALUE for the script, repeatable")
    # a cold shader cache can block one engine call for minutes with no log line
    r.add_argument("--no-progress-sec", type=int, help="watchdog limit for this run, default from the config")
    e = sub.add_parser("editor")
    e.add_argument("--stop", action="store_true")
    e.add_argument("--ue-arg", action="append", default=[], help="engine switch, repeatable")
    add_mcp_parser(sub)
    s = sub.add_parser("smoke")
    s.add_argument("scenario")
    s.add_argument("--level", help="level to load instead of the scenario's")
    s.add_argument("--no-open", action="store_true", help="fail rather than open an editor")
    # argparse reads "--ue-arg -Switch" as two options, so glue the value on first
    glued, it = [], iter(sys.argv[1:] if argv is None else argv)
    for a in it:
        glued.append(f"{a}={next(it, '')}" if a == "--ue-arg" else a)
    args = ap.parse_args(glued)

    t0 = time.monotonic()
    started = datetime.now(UTC)
    stamp = started.strftime("%Y%m%dT%H%M%SZ")
    rec = {"runId": f"{stamp}-uekit-{args.verb}", "steps": [], "counts": {}, "failedTests": [],
           "notVerified": [], "engineVersion": None, "form": getattr(args, "form", None),
           "resultReason": None}
    cfg, run_dir = None, None
    try:
        cfg = load_config()
        use_project(cfg, getattr(args, "project", None))
        engine = find_engine(cfg["uproject_path"])
        rec["engineVersion"] = engine_version(engine)
        if args.verb == "info":
            running = running_unreal()
            state = f"unreal running pid {','.join(map(str, running))}" if running else "no unreal running"
            return finish("info", True, t0, started, rec, None, cfg["root"],
                          f"engine {rec['engineVersion']}, project {cfg['uproject_path'].name}, {state}")
        if args.verb == "mcp":
            # talks to a server that is already up, so it needs no unreal slot
            run_dir = run_dir_for(cfg, stamp, "mcp")
            note = kitmcp.do_mcp(args, cfg, engine, run_dir, rec, time.monotonic)
        elif args.verb == "smoke":
            run_dir = run_dir_for(cfg, stamp, "smoke")
            held = []

            def open_editor():
                held.append(take_mutex())  # the slot is taken only when this smoke starts unreal
                do_editor(argparse.Namespace(stop=False), cfg, engine)

            note = kitsmoke.do_smoke(args, cfg, engine, run_dir, rec, time.monotonic, open_editor,
                                     lambda: do_editor(argparse.Namespace(stop=True), cfg, engine))
        else:
            _mutex = take_mutex()  # noqa: F841 - held until this process exits
            if args.verb == "run":
                refuse_if_unreal_running(cfg, engine)
                run_dir = run_dir_for(cfg, stamp, "run")
                note = do_run(args, cfg, engine, run_dir, rec)
            else:
                note = do_editor(args, cfg, engine)
        return finish(args.verb, True, t0, started, rec, run_dir, cfg["root"],
                      f"{note} (engine {rec['engineVersion']})")
    except (Refuse, kitmcp.McpFail) as ex:
        root = cfg["root"] if cfg else HERE.parents[1]
        return finish(args.verb, False, t0, started, rec, run_dir, root, str(ex))
    except (OSError, ValueError, KeyError) as ex:
        root = cfg["root"] if cfg else HERE.parents[1]
        return finish(args.verb, False, t0, started, rec, run_dir, root, f"kit setup error: {ex}")


if __name__ == "__main__":
    sys.exit(main())
