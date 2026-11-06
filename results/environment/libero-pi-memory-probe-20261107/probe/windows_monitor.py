"""Windows memory heartbeat and owner of the one WSL probe supervisor."""
from __future__ import annotations
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parent
LINUX_ROOT = "/mnt/e/so101/project_trials/pyrua-surrol/_internal/setup/libero-paper-20261107/pi-memory-probe-02"


class MemoryStatus(ctypes.Structure):
    _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong),
        ("total_phys", ctypes.c_ulonglong), ("avail_phys", ctypes.c_ulonglong),
        ("total_pagefile", ctypes.c_ulonglong), ("avail_pagefile", ctypes.c_ulonglong),
        ("total_virtual", ctypes.c_ulonglong), ("avail_virtual", ctypes.c_ulonglong),
        ("avail_extended_virtual", ctypes.c_ulonglong)]


def sample(seq):
    value = MemoryStatus()
    value.length = ctypes.sizeof(value)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value)):
        raise OSError("GlobalMemoryStatusEx failed")
    return {"seq": seq, "time_unix": time.time(), "avail_phys_bytes": value.avail_phys,
        "total_phys_bytes": value.total_phys, "avail_pagefile_bytes": value.avail_pagefile,
        "total_pagefile_bytes": value.total_pagefile, "memory_load_percent": value.load}


def main():
    claim = ROOT / "windows-owner.json"
    with claim.open("x", encoding="utf-8") as f:
        json.dump({"pid": os.getpid(), "time_unix": time.time(),
            "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}, f)
    command = ["wsl", "-d", "Ubuntu-22.04", "--", "python3", "-B", LINUX_ROOT + "/supervisor.py"]
    started = time.monotonic()
    seq = 0
    child = None
    with (ROOT / "windows-samples.jsonl").open("x", encoding="utf-8") as samples, \
         (ROOT / "supervisor-console.log").open("xb") as log:
        try:
            while child is None or child.poll() is None:
                row = sample(seq)
                temporary = ROOT / "host-heartbeat.tmp"
                temporary.write_text(json.dumps(row) + "\n", encoding="utf-8")
                os.replace(temporary, ROOT / "host-heartbeat.json")
                samples.write(json.dumps(row) + "\n")
                samples.flush()
                if child is None:
                    child = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                        creationflags=subprocess.CREATE_NO_WINDOW)
                if time.monotonic() - started > 900:
                    raise TimeoutError("Windows owner deadline")
                seq += 1
                time.sleep(0.5)
        finally:
            # If this owner fails, stopping heartbeat also triggers unit_guard
            # in <=5s. This best-effort stop is additional, not the sole guard.
            if child is not None and child.poll() is None:
                subprocess.run(["wsl", "-d", "Ubuntu-22.04", "--", "systemctl", "--user", "stop",
                    "pyrua-pi-memory-probe-20261107.service"], capture_output=True, timeout=20,
                    creationflags=subprocess.CREATE_NO_WINDOW)
                try:
                    child.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    child.terminate()
                    child.wait(timeout=5)
    result = {"supervisor_exit_code": child.returncode, "wall_s": time.monotonic() - started,
        "windows_samples": seq + 1, "time_unix": time.time()}
    (ROOT / "windows-owner-result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))
    return 0 if child.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
