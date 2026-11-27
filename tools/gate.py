#!/usr/bin/env python3
"""One gate for the Python side of a repo. Standard library only.

Everything project-specific lives in gate.json. Output is one PASS/FAIL line
(plus up to 15 log lines from the first failing step). Full logs and a run
record go under the runs directory. Exit code 0 only on PASS.
"""
import argparse
import json
import os
import shlex
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path

TAIL_LINES = 15
MAX_FAILED = 8


def git(args, cwd):
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=30)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def kill_tree(proc):
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        import signal
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass
    try:
        proc.kill()
    except OSError:
        pass
    proc.wait()


def run_step(argv, cwd, log_path, timeout):
    """Run one command, log stdout+stderr. Returns (exit_code, timed_out, seconds)."""
    start = time.monotonic()
    kwargs = {}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    with open(log_path, "wb") as log:
        try:
            proc = subprocess.Popen(argv, cwd=cwd, stdout=log, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL, **kwargs)
        except OSError as e:
            log.write(f"could not start {argv[0]}: {e}\n".encode())
            return 127, False, time.monotonic() - start
        timed_out = False
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            kill_tree(proc)
            code = -1
            log.write(f"\n[gate] timed out after {timeout}s, process tree killed\n".encode())
    return code, timed_out, time.monotonic() - start


def read_junit(path):
    """Returns (counts dict, failed list) or None when the report is unreadable."""
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return None
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    total = fails = skipped = 0
    failed = []
    for s in suites:
        total += int(s.get("tests", 0))
        fails += int(s.get("failures", 0)) + int(s.get("errors", 0))
        skipped += int(s.get("skipped", 0))
    for case in root.iter("testcase"):
        bad = case.find("failure")
        if bad is None:
            bad = case.find("error")
        if bad is not None:
            tid = f"{case.get('classname', '')}::{case.get('name', '')}"
            msg = (bad.get("message") or bad.text or "").strip().splitlines()
            failed.append({"id": tid, "message": msg[0][:200] if msg else ""})
    counts = {"run": total - skipped, "passed": total - skipped - fails,
              "failed": fails, "skipped": skipped}
    return counts, failed


def tail(path, n):
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    return lines[-n:]


def run_steps(cfg, args, project, run_dir, state):
    if not project.is_dir():
        state["reason"] = f"project dir missing: {project}"
        return
    crash = cfg.get("crash_strings", [])
    for name in cfg["verbs"][args.verb]:
        step = cfg["steps"][name]
        log_path = run_dir / f"{name}.log"
        report = run_dir / f"{name}.junit.xml"
        argv = [a.replace("{report}", report.as_posix()) for a in shlex.split(step["command"])]
        if args.flt and step.get("filter_arg"):
            argv += [step["filter_arg"], args.flt]
        timeout = args.timeout_sec or step.get("timeout_sec", 600)
        code, timed_out, secs = run_step(argv, project, log_path, timeout)
        state["steps"].append({
            "name": name, "command": " ".join(argv), "exitCode": code,
            "timedOut": timed_out, "durationSec": round(secs, 2),
            "logPath": str(log_path), "is_test": bool(step.get("junit"))})

        reason = None
        if timed_out:
            reason = f"{name} timed out after {timeout}s"
        elif code != 0:
            reason = f"{name} failed (exit {code})"
        if step.get("junit"):
            parsed = read_junit(report) if report.exists() else None
            if parsed is None:
                reason = reason or f"no junit report for {name}"
            else:
                counts, failed = parsed
                for k in counts:
                    state["counts"][k] += counts[k]
                state["failed_tests"] += failed
                minimum = step.get("min_tests", 1)
                if counts["failed"]:
                    names = ", ".join(f["id"] for f in failed[:3])
                    reason = f"{counts['failed']} failed: {names}"
                elif counts["run"] < minimum and not timed_out:
                    reason = f"{counts['run']} tests ran (minimum {minimum}) in {name}"
        if reason is None:
            text = "\n".join(tail(log_path, 400))
            hit = next((s for s in crash if s in text), None)
            if hit:
                reason = f"crash string '{hit}' in {name} log"
        if reason:
            state["reason"] = reason
            state["tail"] = tail(log_path, TAIL_LINES)
            return


def main():
    sys.stdout.reconfigure(errors="replace")
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description="project gate")
    ap.add_argument("verb", nargs="?", default="all")
    ap.add_argument("--filter", dest="flt", help="test filter, passed as the step's filter_arg")
    ap.add_argument("--timeout-sec", type=int, help="override every step timeout")
    ap.add_argument("--config", default=str(here / "gate.json"))
    args = ap.parse_args()

    t0 = time.monotonic()
    started = datetime.now(UTC)
    root = Path(git(["rev-parse", "--show-toplevel"], here) or here.parent)
    stamp = started.strftime("%Y%m%dT%H%M%SZ")
    state = {"steps": [], "counts": {"run": 0, "passed": 0, "failed": 0, "skipped": 0},
             "failed_tests": [], "reason": None, "tail": []}

    cfg = None
    run_dir = None
    try:
        cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
        if args.verb not in cfg["verbs"]:
            raise ValueError(f"unknown verb '{args.verb}' (have: {', '.join(cfg['verbs'])})")
        project = root / cfg["project_dir"]
        run_dir = root / cfg["runs_dir"] / f"{stamp}-{args.verb}"
        run_dir.mkdir(parents=True, exist_ok=True)
        run_steps(cfg, args, project, run_dir, state)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        state["reason"] = f"gate config or setup error: {e}"

    ok = state["reason"] is None
    duration = time.monotonic() - t0
    c = state["counts"]
    if ok:
        parts = []
        if any(s["is_test"] for s in state["steps"]):
            parts.append(f"{c['run']} tests")
            if c["skipped"]:
                # a skip is a hole in the proof, so it shows in the verdict line
                parts.append(f"{c['skipped']} skipped")
        parts += [f"{s['name']} clean" for s in state["steps"] if not s["is_test"]]
        note = ", ".join(parts)
    else:
        note = state["reason"]

    record = {
        "schema": 1, "runId": f"{stamp}-{args.verb}", "verb": args.verb,
        "gitCommit": git(["rev-parse", "HEAD"], root),
        "gitDirty": bool(git(["status", "--porcelain"], root)),
        "startedUtc": started.isoformat(), "durationSec": round(duration, 2),
        "pass": ok, "exitCode": 0 if ok else 1, "reason": state["reason"],
        "steps": [{k: v for k, v in s.items() if k != "is_test"} for s in state["steps"]],
        "counts": c, "failedTests": state["failed_tests"][:MAX_FAILED],
        "notVerified": [f"{c['skipped']} tests skipped"] if c["skipped"] else [],
    }
    if run_dir is not None:
        try:
            (run_dir / "run.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
            with open(run_dir.parent / "history.jsonl", "a", encoding="utf-8") as h:
                h.write(json.dumps(record) + "\n")
        except OSError as e:
            ok = False
            note = f"could not write run record: {e}"

    for line in state["tail"][-TAIL_LINES:]:
        print(line)
    print(f"{'PASS' if ok else 'FAIL'} gate {args.verb} ({duration:.1f}s) - {note}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
