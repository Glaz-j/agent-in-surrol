"""Evaluate frozen generated/parameter candidates on the common development bank.

Generation failures retain their slots and costs in the generation manifest.
They produce no executable candidate and must not be counted as successful runs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import repro.code_as_action
from repro.efficiency.scenarios import CONDITIONS, specification
from repro.efficiency.suite import implementation
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest
from repro.paired.process_watchdog import run_process
from repro.paired.suite import suite_lock
from repro.repair.candidate import validate_candidate


def load_candidates(generated, parameters):
    candidates, rejected = [], []
    for directory, kind in ((generated, "generated"), (parameters, "parameters")):
        if directory is None:
            continue
        manifest = read(directory / "manifest.json")
        if manifest["sha256"] != digest({k: v for k, v in manifest.items() if k != "sha256"}):
            raise ValueError("candidate-source manifest hash")
        for slot in manifest["slots"]:
            if kind == "generated":
                folder = directory / "attempts" / slot["id"]
                if not (folder / "process.json").exists():
                    raise ValueError("generation is not terminal: " + slot["id"])
                process = read(folder / "process.json")
                result_path = folder / "generation/result.json"
                result = read(result_path) if result_path.exists() else {}
                if result.get("status") != "valid_candidate" or process["exit_code"] != 0 or process["timed_out"]:
                    rejected.append({**slot, "status": result.get("status", "incomplete"), "source_manifest": manifest["sha256"]})
                    continue
                path = folder / "generation/candidate.json"
                if result["request_sha256"] != slot["request_sha256"]:
                    raise ValueError("generation request mismatch")
                expected = result["candidate_sha256"]
            else:
                path = directory / f"{slot['id']}.json"
                expected = slot["candidate_sha256"]
            candidate = validate_candidate(read(path))
            if candidate["candidate_sha256"] != expected or candidate["task"] != slot["task"]:
                raise ValueError("candidate content changed")
            candidates.append({**slot, "candidate_path": str(path.resolve()),
                               "candidate_sha256": expected, "source_manifest": manifest["sha256"]})
    return candidates, rejected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generated", type=Path)
    parser.add_argument("--parameters", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3])
    parser.add_argument("--conditions", nargs="+", choices=CONDITIONS, default=list(CONDITIONS))
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    if len(set(args.seeds)) != len(args.seeds) or any(seed < 0 for seed in args.seeds):
        parser.error("unique nonnegative seeds required")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with suite_lock(out):
        candidates, rejected = load_candidates(args.generated, args.parameters)
        if not candidates:
            raise ValueError("no candidates")
        bundle_path = ROOT / "results/offline-source-20261107/fixed-cells-seed0.json"
        cases = [{"id": f"{slot['id']}_s{seed}_{condition}", "task": slot["task"], "seed": seed,
                  "condition": condition, "policy": "candidate", "method": slot["method"],
                  "replicate": slot["replicate"], "slot": slot["id"],
                  "candidate_sha256": slot["candidate_sha256"], "candidate_path": slot["candidate_path"]}
                 for seed in args.seeds for condition in args.conditions for slot in candidates]
        manifest = {"schema": "efficiency-candidate-screen-v1", "split": "development", "cases": cases,
                    "candidates": candidates, "rejected_generation_slots": rejected,
                    "bundle_sha256": read(bundle_path)["bundle_sha256"], "implementation": implementation(),
                    "scenarios": [specification(c) for c in args.conditions], "watchdog_s": 150,
                    "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
        manifest["sha256"] = digest(manifest)
        if (out / "manifest.json").exists():
            if read(out / "manifest.json") != manifest:
                raise ValueError("frozen screening manifest changed")
        else:
            write_new(out / "manifest.json", manifest)
        if not args.run:
            print(json.dumps({"candidates": len(candidates), "episodes": len(cases), "generation_rejections": len(rejected)}))
            return
        for case in cases:
            folder = out / case["id"]
            if (folder / "process.json").exists():
                process = read(folder / "process.json")
                if process["timed_out"] or process["exit_code"] != 0:
                    raise RuntimeError("incomplete terminal episode needs inspection: " + case["id"])
                continue
            if folder.exists():
                raise RuntimeError("prior attempt needs live-process classification: " + case["id"])
            command = [sys.executable, "-m", "repro.efficiency.episode", "--task", case["task"],
                       "--seed", str(case["seed"]), "--condition", case["condition"], "--policy", "candidate",
                       "--candidate", case["candidate_path"], "--bundle", str(bundle_path), "--out", str(folder)]
            process = run_process(command, ROOT, folder / "process.log", 150)
            write_new(folder / "process.json", process)
            result = read(folder / "result.json") if (folder / "result.json").exists() else {}
            print(json.dumps({"id": case["id"], "success": result.get("success"), "steps": result.get("env_steps"),
                              "process": process}), flush=True)
            if process["timed_out"] or process["exit_code"] != 0 or result.get("error"):
                raise RuntimeError("retained incomplete episode needs inspection")


if __name__ == "__main__":
    main()
