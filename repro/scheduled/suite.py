"""Immutable runtime-ablation matrix, one process per episode."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import repro.code_as_action
from repro.efficiency import ROOT
from repro.efficiency.scenarios import TASKS
from repro.stress.scenarios import CONDITIONS, specification
from repro.guarded.suite import implementation as base_identity
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest
from repro.paired.suite import suite_lock
from repro.paired.process_watchdog import run_process
from .transport import METHODS


def implementation():
    return {"base": base_identity(), "scheduled_sources": {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(Path(__file__).parent.glob("*.py"))}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--tasks", nargs="+", choices=TASKS, default=list(TASKS))
    p.add_argument("--seeds", type=int, nargs="+", default=[0])
    p.add_argument("--conditions", nargs="+", choices=CONDITIONS, default=["clean"])
    p.add_argument("--methods", nargs="+", choices=METHODS, default=["fixed"])
    p.add_argument("--blocks", nargs="+", choices=("long", "short", "adaptive", "guarded"), default=["guarded"])
    p.add_argument("--max-model-calls", type=int, default=0)
    p.add_argument("--run", action="store_true")
    args = p.parse_args()
    if args.max_model_calls not in (0, 1, 2, 4) or any(s < 0 for s in args.seeds):
        p.error("invalid seed/model budget")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    bundle = ROOT / "results/offline-source-20261107/fixed-cells-seed0.json"
    budget = 900 if args.max_model_calls else 120
    cases = [{"id": f"{task}_s{seed}_{condition}_{method}_{blocks}_b{args.max_model_calls}",
              "task": task, "seed": seed, "condition": condition, "method": method, "blocks": blocks,
              "max_model_calls": args.max_model_calls}
             for seed in args.seeds for task in args.tasks for condition in args.conditions
             for blocks in args.blocks for method in args.methods]
    manifest = {"schema": "scheduled-runtime-suite-v1", "cases": cases, "split": "development",
                "source_bundle_sha256": read(bundle)["bundle_sha256"], "implementation": implementation(),
                "scenarios": [specification(c) for c in args.conditions], "episode_budget_s": budget,
                "watchdog_s": budget+30}
    manifest["sha256"] = digest(manifest)
    with suite_lock(out):
        if (out / "manifest.json").exists():
            if read(out / "manifest.json") != manifest:
                raise ValueError("manifest/source drift")
        else:
            write_new(out / "manifest.json", manifest)
        if not args.run:
            print(json.dumps({"prepared_cases": len(cases), "manifest_sha256": manifest["sha256"]}))
            return
        for case in cases:
            folder = out / case["id"]
            if (folder / "process.json").exists():
                process = read(folder / "process.json")
                if process["exit_code"] != 0 or process["timed_out"]:
                    raise RuntimeError("terminal incomplete episode requires inspection")
                continue
            if folder.exists():
                raise RuntimeError("unclassified attempt; inspect live process")
            prefix = [sys.executable, str(ROOT / "scripts/run_with_local_proxy.py"), "repro.scheduled.episode"] if args.max_model_calls else [sys.executable, "-m", "repro.scheduled.episode"]
            command = prefix + ["--task", case["task"], "--seed", str(case["seed"]), "--condition", case["condition"],
                "--method", case["method"], "--blocks", case["blocks"], "--max-model-calls", str(args.max_model_calls),
                "--budget-s", str(budget), "--bundle", str(bundle), "--out", str(folder)]
            process = run_process(command, ROOT, folder / "process.log", budget+30)
            write_new(folder / "process.json", process)
            result = read(folder / "result.json") if (folder / "result.json").exists() else {}
            print(json.dumps({"id": case["id"], "success": result.get("success"), "steps": result.get("env_steps"),
                              "accounting": result.get("accounting"), "process": process}), flush=True)
            if process["exit_code"] != 0 or process["timed_out"]:
                raise RuntimeError("episode error retained; inspect before continuation")


if __name__ == "__main__":
    main()
