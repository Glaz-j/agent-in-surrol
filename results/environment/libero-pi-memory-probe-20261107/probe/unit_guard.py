"""Owned-unit child guard. No robot code changes; fail closed on heartbeat loss."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import time


def write(path, value):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temp, path)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--spec", type=Path, required=True)
    args = p.parse_args()
    spec = json.loads(args.spec.read_text())
    out = Path(spec["out"])
    started = time.monotonic()
    seen = {}
    reason = None
    received_signal = None

    def stop_signal(number, frame):
        nonlocal received_signal
        received_signal = number

    signal.signal(signal.SIGTERM, stop_signal)
    signal.signal(signal.SIGINT, stop_signal)
    with (out / "child.log").open("xb") as log:
        child = subprocess.Popen(spec["command"], stdout=log, stderr=subprocess.STDOUT,
                                 start_new_session=True)
        write(out / "guard-start.json", {"pid": os.getpid(), "child_pid": child.pid,
            "command": spec["command"], "time_unix": time.time()})
        try:
            while child.poll() is None:
                now = time.monotonic()
                if received_signal is not None:
                    reason = "guard_signal_" + str(received_signal)
                if (out / "stop-request.json").exists():
                    reason = "supervisor_stop_requested"
                for name in ("host", "monitor"):
                    try:
                        heartbeat = json.loads(Path(spec[name + "_file"]).read_text())
                        seq = heartbeat["seq"]
                        if name not in seen or seen[name][0] != seq:
                            seen[name] = (seq, now)
                        if now - seen[name][1] > 5 or time.time() - heartbeat["time_unix"] > 5:
                            reason = name + "_heartbeat_stale"
                        if name == "host":
                            if heartbeat["avail_phys_bytes"] < 1.5 * 2**30:
                                reason = "windows_physical_low"
                            if heartbeat["avail_pagefile_bytes"] < 4 * 2**30:
                                reason = "windows_commit_low"
                    except (OSError, ValueError, KeyError, TypeError):
                        if now - seen.get(name, (None, started))[1] > 5:
                            reason = name + "_heartbeat_missing"
                if now - started >= spec["timeout_s"]:
                    reason = "guard_deadline"
                if reason:
                    break
                time.sleep(0.2)
        finally:
            if child.poll() is None:
                try:
                    os.killpg(child.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                try:
                    child.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(child.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    child.wait(timeout=5)
            events = {}
            try:
                cg = Path("/proc/self/cgroup").read_text().strip().split(":", 2)[2]
                events = dict(line.split() for line in (Path("/sys/fs/cgroup") / cg.lstrip("/") / "memory.events").read_text().splitlines())
            except OSError:
                pass
            write(out / "guard-result.json", {"reason": reason, "child_exit_code": child.returncode, "cgroup_memory_events": events,
                "wall_s": time.monotonic() - started, "child_reaped": True, "time_unix": time.time()})
    return 1 if reason else (0 if child.returncode == 0 else 2)


if __name__ == "__main__":
    raise SystemExit(main())
