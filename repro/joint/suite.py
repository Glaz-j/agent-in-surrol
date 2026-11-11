"""Freeze joint candidates without outcome selection and run a bounded matrix."""
import argparse
import ast
import copy
import hashlib
import json
from pathlib import Path
import sys

import repro.code_as_action
from repro.efficiency import ROOT
from repro.efficiency.scenarios import CONDITIONS, specification
from repro.efficiency.suite import implementation as base_identity
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest
from repro.paired.process_watchdog import run_process
from repro.paired.suite import suite_lock
from repro.repair.candidate import validate_candidate, verify_source_parent
from scripts.efficiency_parameters import SpeedMultiplier


def implementation():
    return {"base": base_identity(), "joint_sources": {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(Path(__file__).parent.glob("*.py"))},
        "parameter_transform_sha256": hashlib.sha256((ROOT / "scripts/efficiency_parameters.py").read_bytes()).hexdigest()}


def transform(parent, factor):
    """Preserve the generated direct parent; do not relabel it as original P0."""
    parent = validate_candidate(parent)
    if factor not in (1.15, 1.30):
        raise ValueError("undeclared speed factor")
    candidate = copy.deepcopy(parent)
    candidate.pop("candidate_sha256")
    candidate["parent_policy_sha256"] = parent["candidate_sha256"]
    changes = 0
    for cell in candidate["cells"]:
        modifier = SpeedMultiplier(factor)
        tree = modifier.visit(ast.parse(cell["code"]))
        cell["code"] = ast.unparse(ast.fix_missing_locations(tree))
        changes += modifier.changed_calls
    return validate_candidate(candidate), changes


def prepare(generated, generation_audit, out):
    audit, manifest = read(generation_audit), read(generated / "manifest.json")
    if not audit["complete_valid"] or audit["manifest_sha256"] != manifest["sha256"]:
        raise ValueError("completed matching generation audit required")
    if manifest["sha256"] != digest({k:v for k,v in manifest.items() if k != "sha256"}):
        raise ValueError("generation manifest changed")
    bundle = read(ROOT / "results/offline-source-20261107/fixed-cells-seed0.json")
    audited = {r["id"]:r for r in audit["attempts"]}
    parents, children = [], []
    (out / "parents").mkdir(exist_ok=True)
    (out / "candidates").mkdir(exist_ok=True)
    # All six trace-profile parents are selected by arm/replicate, never outcome.
    for slot in manifest["slots"]:
        if slot["method"] != "profile":
            continue
        directory = generated / "attempts" / slot["id"] / "generation"
        result = read(directory / "result.json")
        if hashlib.sha256((directory / "result.json").read_bytes()).hexdigest() != audited[slot["id"]]["evidence_sha256"]["result"]:
            raise ValueError("audited generation result changed")
        parent = validate_candidate(read(directory / "candidate.json"))
        if result["status"] != "valid_candidate" or result["candidate_sha256"] != parent["candidate_sha256"]:
            raise ValueError("parent generation changed")
        verify_source_parent(parent,bundle,ancestors=[])
        parent_path = out / "parents" / (slot["id"] + ".json")
        if parent_path.exists():
            if read(parent_path) != parent:
                raise ValueError("archived parent changed")
        else:
            write_new(parent_path,parent)
        record = {"id":slot["id"],"task":slot["task"],"replicate":slot["replicate"],
                  "candidate_sha256":parent["candidate_sha256"],"candidate_path":str(parent_path.resolve()),
                  "generation_slot":slot["id"],"source_manifest":manifest["sha256"]}
        parents.append(record)
        for factor in (1.15,1.30):
            candidate, changes = transform(parent,factor)
            verify_source_parent(candidate,bundle,ancestors=[parent])
            name = slot["id"] + "_f" + str(factor).replace(".","p")
            path = out / "candidates" / (name + ".json")
            if path.exists():
                if read(path) != candidate:
                    raise ValueError("joint candidate changed")
            else:
                write_new(path,candidate)
            children.append({"id":name,"task":slot["task"],"replicate":slot["replicate"],
                             "factor":factor,"changed_calls":changes,"parent_id":slot["id"],
                             "parent_path":str(parent_path.resolve()),"parent_sha256":parent["candidate_sha256"],
                             "candidate_path":str(path.resolve()),"candidate_sha256":candidate["candidate_sha256"]})
    if len(parents) != 6 or len(children) != 12:
        raise ValueError("expected six unselected profile parents and twelve joint children")
    return parents, children


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--generated",type=Path,required=True)
    p.add_argument("--generation-audit",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--parity",action="store_true")
    p.add_argument("--run",action="store_true")
    args=p.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    bundle=ROOT / "results/offline-source-20261107/fixed-cells-seed0.json"
    with suite_lock(out):
        parents,children=prepare(args.generated,args.generation_audit,out)
        slots=parents if args.parity else children
        cases=[{"id":f"{s['id']}_s{seed}_{condition}","task":s["task"],"seed":seed,
                "condition":condition,"policy":"candidate","replicate":s["replicate"],
                "method":"profile_parity" if args.parity else "joint_f"+str(s["factor"]),
                "candidate_sha256":s["candidate_sha256"],"candidate_path":s["candidate_path"],
                "parent_path":None if args.parity else s["parent_path"],
                "parent_id":s["id"] if args.parity else s["parent_id"]}
               for seed in ([0] if args.parity else [0,1,2,3])
               for condition in (["clean"] if args.parity else CONDITIONS) for s in slots]
        manifest={"schema":"joint-screen-v1","split":"development","cases":cases,
                  "parents":parents,"children":children,"bundle_sha256":read(bundle)["bundle_sha256"],
                  "implementation":implementation(),"scenarios":[specification(c) for c in CONDITIONS],
                  "watchdog_s":150,"generation_audit_sha256":hashlib.sha256(args.generation_audit.read_bytes()).hexdigest(),
                  "selection":"All profile parents; both predeclared multipliers; no outcome selection.",
                  "extra_model_calls":0}
        manifest["sha256"]=digest(manifest)
        if (out / "manifest.json").exists():
            if read(out / "manifest.json") != manifest:
                raise ValueError("frozen joint manifest changed")
        else:
            write_new(out / "manifest.json",manifest)
        if not args.run:
            print(json.dumps({"prepared":len(cases),"manifest_sha256":manifest["sha256"]}))
            return
        for case in cases:
            folder=out / case["id"]
            if (folder / "process.json").exists():
                process=read(folder / "process.json")
                if process["exit_code"] != 0 or process["timed_out"] or not (folder / "result.json").exists():
                    raise RuntimeError("terminal incomplete attempt: "+case["id"])
                continue
            if folder.exists():
                raise RuntimeError("unclassified attempt: "+case["id"])
            command=[sys.executable,"-m","repro.joint.episode","--task",case["task"],"--seed",str(case["seed"]),
                     "--condition",case["condition"],"--policy","candidate","--candidate",case["candidate_path"],
                     "--bundle",str(bundle),"--out",str(folder)]
            if case["parent_path"]:
                command += ["--ancestor",case["parent_path"]]
            process=run_process(command,ROOT,folder / "process.log",150)
            write_new(folder / "process.json",process)
            result=read(folder / "result.json") if (folder / "result.json").exists() else {}
            print(json.dumps({"id":case["id"],"success":result.get("success"),"steps":result.get("env_steps"),
                              "process":process}),flush=True)
            if process["exit_code"] != 0 or process["timed_out"] or result.get("error"):
                raise RuntimeError("joint execution failed; retained evidence")


if __name__=="__main__":
    main()
