"""Freeze and execute bounded, resumable calibration/screening matrices."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import repro.code_as_action
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest, implementation_identity
from repro.paired.process_watchdog import run_process
from repro.paired.suite import suite_lock
from . import ROOT
from .scenarios import TASKS, CONDITIONS, specification


def implementation():
    files = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in sorted(Path(__file__).parent.glob("*.py"))}
    return {"efficiency_sources": files, "frozen_dependencies": implementation_identity()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--bundle", type=Path, default=ROOT / "results/offline-source-20261107/fixed-cells-seed0.json")
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3])
    p.add_argument("--tasks", nargs="+", choices=TASKS, default=list(TASKS))
    p.add_argument("--conditions", nargs="+", choices=CONDITIONS, default=list(CONDITIONS))
    p.add_argument("--policies", nargs="+", choices=("p0", "expert"), default=["p0", "expert"])
    p.add_argument("--run", action="store_true")
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(seed < 0 for seed in args.seeds) or len(set(args.seeds)) != len(args.seeds):
        p.error("unique nonnegative seeds required")
    cases = [{"task": task, "seed": seed, "condition": condition, "policy": policy,
              "id": f"{task}_s{seed}_{condition}_{policy}"}
             for task in args.tasks for seed in args.seeds for condition in args.conditions for policy in args.policies]
    manifest = {"schema": "efficiency-calibration-v1", "split": "development",
                "cases": cases, "bundle_sha256": read(args.bundle)["bundle_sha256"],
                "implementation": implementation(), "scenarios": [specification(c) for c in args.conditions],
                "watchdog_s": 150}
    manifest["sha256"] = digest(manifest)
    with suite_lock(out):
        path = out / "manifest.json"
        if path.exists():
            if read(path) != manifest:
                raise ValueError("existing manifest differs; use a new campaign")
        else:
            write_new(path, manifest)
        if not args.run:
            print(json.dumps({"prepared": True, "cases": len(cases), "sha256": manifest["sha256"]}))
            return
        for case in cases:
            folder = out / case["id"]
            if (folder / "process.json").exists():
                process = read(folder / "process.json")
                if process["exit_code"] != 0 or process["timed_out"] or not (folder / "result.json").exists():
                    raise RuntimeError("terminal incomplete attempt requires inspection: " + case["id"])
                continue
            if folder.exists():
                raise RuntimeError("unclassified prior attempt; inspect live PID/evidence: " + case["id"])
            command = [sys.executable, "-m", "repro.efficiency.episode", "--task", case["task"],
                       "--seed", str(case["seed"]), "--condition", case["condition"], "--policy", case["policy"],
                       "--bundle", str(args.bundle.resolve()), "--out", str(folder)]
            process = run_process(command, ROOT, folder / "process.log", 150)
            write_new(folder / "process.json", process)
            result = read(folder / "result.json") if (folder / "result.json").exists() else {}
            print(json.dumps({"id": case["id"], "success": result.get("success"),
                              "steps": result.get("env_steps"), "process": process}), flush=True)
            if process["exit_code"] != 0 or process["timed_out"] or result.get("error"):
                raise RuntimeError("episode failed; inspect retained evidence")


if __name__ == "__main__":
    main()
