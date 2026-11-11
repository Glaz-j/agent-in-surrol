"""Freeze calibration or P0/A/B/A+B matrices before exposing their outcomes."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import repro.code_as_action
from repro.efficiency import ROOT
from repro.efficiency.scenarios import TASKS
from repro.stress.suite import implementation as adaptive_identity
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest
from repro.paired.suite import suite_lock
from repro.paired.process_watchdog import run_process
from repro.repair.candidate import validate_candidate
from repro.stress.scenarios import CONDITIONS, specification

POLICIES = {"p0": "fixed", "expert": "expert", "speed": "fixed", "flags": "retry_flags",
            "retry": "retry_progress", "speed_retry": "retry_progress", "contract": "retry_contract", "speed_contract": "retry_contract"}


def implementation():
    return {"runtime": adaptive_identity(), "guarded_sources": {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(Path(__file__).parent.glob("*.py"))}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--tasks", nargs="+", choices=TASKS, default=list(TASKS))
    p.add_argument("--seeds", nargs="+", type=int, default=[1, 2])
    p.add_argument("--conditions", nargs="+", choices=CONDITIONS, default=list(CONDITIONS))
    p.add_argument("--policies", nargs="+", choices=tuple(POLICIES), default=["p0", "expert"])
    p.add_argument("--blocks", choices=("long", "short", "adaptive", "guarded"), default="adaptive")
    p.add_argument("--run", action="store_true")
    args = p.parse_args()
    if len(set(args.seeds)) != len(args.seeds) or any(s < 0 for s in args.seeds):
        p.error("unique nonnegative seeds required")
    cases = []
    for task in args.tasks:
        for seed in args.seeds:
            for condition in args.conditions:
                for policy in args.policies:
                    path = ROOT / f"runs/efficiency-parameters-v1-20261112/{task}_parameters_r1.json" if policy.startswith("speed") else None
                    candidate = validate_candidate(read(path)) if path else None
                    cases.append({"id": f"{task}_s{seed}_{condition}_{policy}_{args.blocks}", "task": task, "seed": seed,
                                  "condition": condition, "policy": policy, "method": POLICIES[policy], "blocks": args.blocks,
                                  "candidate_path": str(path) if path else None,
                                  "candidate_sha256": candidate["candidate_sha256"] if candidate else None})
    bundle = ROOT / "results/offline-source-20261107/fixed-cells-seed0.json"
    manifest = {"schema": "guarded-runtime-suite-v1", "split": "development", "cases": cases,
                "source_bundle_sha256": read(bundle)["bundle_sha256"], "implementation": implementation(),
                "scenarios": [specification(c) for c in args.conditions], "watchdog_s": 150,
                "selection": "Speed factor 1.30 selected on the earlier v1 development bank; this bank is also development."}
    manifest["sha256"] = digest(manifest)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with suite_lock(out):
        if (out / "manifest.json").exists():
            if read(out / "manifest.json") != manifest:
                raise ValueError("frozen manifest/source drift")
        else:
            write_new(out / "manifest.json", manifest)
        if not args.run:
            print(json.dumps({"prepared": len(cases), "sha256": manifest["sha256"]}))
            return
        for case in cases:
            folder = out / case["id"]
            if (folder / "process.json").exists():
                prior = read(folder / "process.json")
                if prior["exit_code"] != 0 or prior["timed_out"]:
                    raise RuntimeError("terminal infrastructure failure requires inspection")
                continue
            if folder.exists():
                raise RuntimeError("unclassified attempt; inspect live process")
            command = [sys.executable, "-m", "repro.guarded.episode", "--bundle", str(bundle), "--out", str(folder)]
            for key in ("task", "seed", "condition", "policy", "method", "blocks"):
                command += ["--"+key, str(case[key])]
            if case["candidate_path"]:
                command += ["--candidate", case["candidate_path"]]
            process = run_process(command, ROOT, folder / "process.log", 150)
            write_new(folder / "process.json", process)
            result = read(folder / "result.json") if (folder / "result.json").exists() else {}
            print(json.dumps({"id": case["id"], "success": result.get("success"), "steps": result.get("env_steps"),
                              "process": process}), flush=True)
            if process["exit_code"] != 0 or process["timed_out"]:
                raise RuntimeError("infrastructure failure retained; inspect before continuation")


if __name__ == "__main__":
    main()
