"""Immutable all-task parity and development campaigns, with all source cohorts."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import repro.code_as_action
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest
from repro.scheduled.suite import implementation as scheduled_identity
from repro.cohort.suite import implementation as cohort_identity
from repro.paired.suite import TASKS, suite_lock
from repro.paired.process_watchdog import run_process
from repro.stress.scenarios import CONDITIONS, specification
from .program import POLICIES, configuration, verify_source

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {0:"results/offline-source-20261107/fixed-cells-seed0.json",
           **{s:f"results/efficiency-recovery-20261112/sources/native-seed{s}.json" for s in (1,2)}}


def implementation():
    return {"scheduled":scheduled_identity(), "cohort":cohort_identity(),
            "parameter_transform_sha256":hashlib.sha256((ROOT / "scripts/efficiency_parameters.py").read_bytes()).hexdigest(),
            "deployment_sources":{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in sorted(Path(__file__).parent.glob("*.py"))}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--stage", choices=("parity", "development"), required=True)
    p.add_argument("--tasks", nargs="+", choices=TASKS, default=list(TASKS))
    p.add_argument("--sources", nargs="+", type=int, choices=(0,1,2), default=[0,1,2])
    p.add_argument("--seeds", nargs="+", type=int, default=[3])
    p.add_argument("--conditions", nargs="+", choices=CONDITIONS, default=["clean"])
    p.add_argument("--policies", nargs="+", choices=POLICIES, default=["p0", "speed", "recover", "fusion", "simple"])
    p.add_argument("--gate", type=Path)
    p.add_argument("--run", action="store_true")
    args = p.parse_args()
    for values in (args.tasks, args.sources, args.seeds, args.conditions, args.policies):
        if not values or len(set(values)) != len(values):
            p.error("duplicate or empty selection")
    if any(not 0 <= s < 40 for s in args.seeds):
        p.error("development seeds 0-39 only")
    if args.stage == "parity":
        args.tasks, args.sources, args.conditions, args.policies = list(TASKS), [0,1,2], ["clean"], ["p0"]
    gate_hash = None
    if args.stage == "development":
        if args.gate is None:
            p.error("complete all-task parity audit required")
        gate = read(args.gate)
        if not gate["complete_valid"] or gate["valid"] != 30 or gate["stage"] != "parity":
            raise ValueError("all thirty native parity cases required")
        if gate["implementation"] != implementation():
            raise ValueError("deployment changed after native parity")
        for row in gate["episodes"]:
            if hashlib.sha256((ROOT / row["result_path"]).read_bytes()).hexdigest() != row["result_sha256"]:
                raise ValueError("parity gate evidence changed")
        gate_hash = hashlib.sha256(args.gate.read_bytes()).hexdigest()
    cases = []
    for source in args.sources:
        bundle = read(ROOT / SOURCES[source])
        verify_source(bundle)
        for seed in ([source] if args.stage == "parity" else args.seeds):
            for task in args.tasks:
                for condition in args.conditions:
                    if condition != "clean" and task not in ("NeedlePick", "PegTransfer", "BiPegTransfer"):
                        raise ValueError("physical perturbations remain limited to reviewed tasks")
                    for policy in args.policies:
                        cases.append({"id":f"{task}_r{source}_s{seed}_{condition}_{policy}", "task":task,
                                      "source":source, "seed":seed, "condition":condition, "policy":policy,
                                      "bundle_path":SOURCES[source], "bundle_sha256":bundle["bundle_sha256"],
                                      "configuration":configuration(task,policy)})
    manifest = {"schema":"deployment-suite-v1", "stage":args.stage, "cases":cases,
                "implementation":implementation(), "parity_gate_sha256":gate_hash,
                "scenarios":{c:specification(c) for c in args.conditions},
                "selection":"All declared sources/tasks/scenes and methods, regardless of outcomes."}
    manifest["sha256"] = digest(manifest)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with suite_lock(out):
        if (out / "manifest.json").exists():
            if read(out / "manifest.json") != manifest:
                raise ValueError("deployment manifest drift")
        else:
            write_new(out / "manifest.json", manifest)
        if not args.run:
            print(json.dumps({"planned":len(cases), "sha256":manifest["sha256"]}))
            return
        for case in cases:
            folder = out / case["id"]
            if (folder / "process.json").exists():
                process = read(folder / "process.json")
                if process["exit_code"] != 0 or process["timed_out"] or not (folder / "result.json").exists():
                    raise RuntimeError("terminal incomplete attempt requires inspection")
                continue
            if folder.exists():
                raise RuntimeError("unclassified attempt; inspect live process")
            calls = case["configuration"]["model_call_cap"]
            budget = 900 if calls else 120
            prefix = [sys.executable,str(ROOT / "scripts/run_with_local_proxy.py"),"repro.deployment.episode"] if calls else [sys.executable,"-m","repro.deployment.episode"]
            command = prefix + ["--bundle",str(ROOT / case["bundle_path"]), "--out",str(folder), "--stage",args.stage]
            for key in ("task", "seed", "condition", "policy"):
                command += ["--"+key,str(case[key])]
            process = run_process(command, ROOT, folder / "process.log", budget+30)
            write_new(folder / "process.json", process)
            result = read(folder / "result.json") if (folder / "result.json").exists() else {}
            print(json.dumps({"id":case["id"], "success":result.get("success"), "steps":result.get("env_steps"),
                              "error":result.get("error"), "process":process}),flush=True)
            if process["exit_code"] != 0 or process["timed_out"] or result.get("error"):
                raise RuntimeError("deployment execution error retained; inspect before continuation")


if __name__ == "__main__":
    main()
