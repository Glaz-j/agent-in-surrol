"""Outer process deadline for one isolated episode; does not edit episode results.

Production callers must use this boundary for both cells and direct tools.
The native planner's timer only cancels robot motion; it cannot interrupt pure
Python computation. A process/session boundary provides that hard limit.
"""
from __future__ import annotations

import contextlib
import math
import os
import signal
import subprocess
import time
from pathlib import Path


def _signal_tree(proc: subprocess.Popen, *, force: bool) -> None:
    with contextlib.suppress(ProcessLookupError):
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGKILL if force else signal.SIGTERM)
        elif force:
            proc.kill()
        else:
            proc.terminate()


def _terminate_and_reap(proc: subprocess.Popen, grace_s: float = .5) -> None:
    _signal_tree(proc, force=False)
    try:
        proc.wait(timeout=grace_s)
    except subprocess.TimeoutExpired:
        _signal_tree(proc, force=True)
        proc.wait(timeout=grace_s)
    finally:
        # The leader can exit after SIGTERM while a descendant ignores it.
        # A still-live group belongs to this episode's isolated session.
        if os.name == "posix":
            _signal_tree(proc, force=True)


def run_process(command: list[str], cwd: Path, log_path: Path, timeout_s: float,
                env: dict | None = None) -> dict:
    """Run one episode, then return exit_code/timed_out/pid/wall_s.

    On Linux/WSL the entire owned process group is terminated on timeout or
    caller interruption. The return follows reaping of the episode leader.
    Windows supports termination of the immediate child; production descendants
    are supported on Linux/WSL only. Credential values are never logged here.
    The log must be fresh so an earlier attempt is not silently overwritten.
    """
    if not command or not all(isinstance(part, str) for part in command):
        raise ValueError("command must be a nonempty list of strings")
    if not math.isfinite(timeout_s) or timeout_s <= 0:
        raise ValueError("timeout_s must be finite and positive")
    cwd, log_path = Path(cwd), Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    timed_out = False
    with log_path.open("x", encoding="utf-8") as log:
        proc = subprocess.Popen(command, cwd=cwd, env=env, stdout=log,
                                stderr=subprocess.STDOUT, start_new_session=(os.name == "posix"))
        try:
            proc.wait(timeout=max(.001, timeout_s - (time.monotonic() - started)))
        except subprocess.TimeoutExpired:
            timed_out = True
            _terminate_and_reap(proc)
        except BaseException:
            _terminate_and_reap(proc)
            raise
    return {"exit_code": proc.returncode, "timed_out": timed_out,
            "pid": proc.pid, "wall_s": round(time.monotonic() - started, 4)}
