"""Predeclare autonomous recovery deployment and retain every attempted case."""
import argparse
import hashlib
from pathlib import Path
import json
import sys

import repro.code_as_action
from repro.deployment.suite import implementation as deployment_identity, SOURCES
from repro.library_runtime.suite import implementation as library_identity
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest
from repro.paired.suite import suite_lock
from repro.paired.process_watchdog import run_process
from repro.stress.scenarios import specification
from repro.library_runtime.program import TASKS, configuration, bank_entry

ROOT = Path(__file__).resolve().parents[2]


def implementation():
    return {"library_runtime_v1": library_identity(), "deployment": deployment_identity(), "library_sources": {
        p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(Path(__file__).parent.glob("*.py"))},
        "helper_contract_sha256": hashlib.sha256((ROOT / "repro/recovery/contract.py").read_bytes()).hexdigest()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--stage", choices=("parity", "development"), required=True)
    p.add_argument("--gate", type=Path)
    p.add_argument("--run", action="store_true")
    args = p.parse_args()
    gate_hash = None
    if args.stage == "development":
        if args.gate is None:
            p.error("complete autonomous-runtime parity gate required")
        gate = read(args.gate)
        if not gate["complete_valid"] or gate["valid"] != 6 or gate["stage"] != "parity" or gate["implementation"] != implementation():
            raise ValueError("unchanged six-case native/handwritten gate required")
        for row in gate["episodes"]:
            if hashlib.sha256((ROOT / row["result_path"]).read_bytes()).hexdigest() != row["result_sha256"]:
                raise ValueError("parity evidence changed")
        gate_hash = hashlib.sha256(args.gate.read_bytes()).hexdigest()
    sources = (1,) if args.stage == "parity" else (1, 2)
    policies = ("p0", "handwritten") if args.stage == "parity" else ("fresh",)
    conditions = ("clean",) if args.stage == "parity" else ("position6", "attenuation_long", "attenuation_strong")
    banks = {f"{t}/{a}": bank_entry(t, a) for t in TASKS for a in ("library_r0", "library_r1")}
    cases = []
    for source in sources:
        bundle = read(ROOT / SOURCES[source])
        for task in TASKS:
            for condition in conditions:
                for policy in policies:
                    cases.append({"id": f"{task}_r{source}_s3_{condition}_{policy}", "task": task,
                        "source": source, "seed": 3, "condition": condition, "policy": policy,
                        "bundle_path": SOURCES[source], "bundle_sha256": bundle["bundle_sha256"],
                        "configuration": configuration(task, policy)})
    manifest = {"schema": "autonomous-library-contract-suite-v1", "stage": args.stage, "cases": cases,
        "implementation": implementation(), "banks": banks, "parity_gate_sha256": gate_hash,
        "scenarios": {c: specification(c) for c in conditions},
        "selection": "All three reviewed tasks, both transferred source cohorts, all conditions and helper arms; no outcome selection."}
    manifest["sha256"] = digest(manifest)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with suite_lock(out):
        if (out / "manifest.json").exists():
            if read(out / "manifest.json") != manifest:
                raise ValueError("library manifest drift")
        else:
            write_new(out / "manifest.json", manifest)
        if not args.run:
            print(json.dumps({"planned": len(cases), "sha256": manifest["sha256"]}))
            return
        for case in cases:
            folder = out / case["id"]
            if (folder / "process.json").exists():
                process = read(folder / "process.json")
                if process["exit_code"] != 0 or process["timed_out"] or not (folder / "result.json").exists():
                    raise RuntimeError("terminal incomplete attempt needs inspection")
                continue
            if folder.exists():
                raise RuntimeError("unclassified attempt; inspect live process")
            online = case["policy"] == "fresh"
            prefix = [sys.executable, str(ROOT / "scripts/run_with_local_proxy.py"), "repro.library_contract_runtime.episode"] if online else [sys.executable, "-m", "repro.library_contract_runtime.episode"]
            command = prefix + ["--bundle", str(ROOT / case["bundle_path"]), "--out", str(folder), "--stage", args.stage]
            for key in ("task", "seed", "condition", "policy"):
                command += ["--" + key, str(case[key])]
            process = run_process(command, ROOT, folder / "process.log", 930 if online else 150)
            write_new(folder / "process.json", process)
            result = read(folder / "result.json") if (folder / "result.json").exists() else {}
            print(json.dumps({"id": case["id"], "success": result.get("success"), "steps": result.get("env_steps"),
                              "protocol_error": result.get("protocol_error"), "error": result.get("error"), "process": process}), flush=True)
            if process["exit_code"] != 0 or process["timed_out"] or result.get("error"):
                raise RuntimeError("execution error retained; inspect before continuation")


if __name__ == "__main__":
    main()
