"""Freeze helper deployments against separately validated counterfactual states."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import repro.code_as_action
from repro.efficiency import ROOT
from repro.counterfactual.suite import implementation as prefix_identity
from repro.offline.bundle import read,write_new
from repro.offline.identity import digest
from repro.paired.suite import suite_lock
from repro.paired.process_watchdog import run_process
from repro.repair.candidate import validate_candidate
from .contract import helper_code


def implementation():
    return {"prefix":prefix_identity(),"recovery_sources":{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(__file__).parent.glob("*.py"))}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--generated",type=Path,required=True)
    p.add_argument("--generation-audit",type=Path,required=True)
    p.add_argument("--prefix-audit",type=Path,default=ROOT / "results/efficiency-recovery-20261112/counterfactual-stress-audit.json")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--tasks",nargs="+",default=["NeedlePick","PegTransfer","BiPegTransfer"])
    p.add_argument("--run",action="store_true")
    args=p.parse_args()
    generation,prefix=read(args.generation_audit),read(args.prefix_audit)
    if not generation["complete_valid"] or not prefix["complete_valid"]:
        raise ValueError("complete independent audits required")
    source_manifest=read(args.generated / "manifest.json")
    if source_manifest["sha256"]!=generation["manifest_sha256"]:
        raise ValueError("generation source differs")
    cases=[]
    for record in generation["attempts"]:
        if not record["usable_helper"] or record["task"] not in args.tasks:
            continue
        candidate_path=(args.generated / "attempts" / record["id"] / "generation/candidate.json").resolve()
        candidate=validate_candidate(read(candidate_path))
        if candidate["candidate_sha256"]!=record["candidate_sha256"] or hashlib.sha256(helper_code(candidate).encode()).hexdigest()!=record["helper_code_sha256"]:
            raise ValueError("audited helper changed")
        for base in prefix["episodes"]:
            if base["variant"]!="baseline":
                continue
            source=Path(base["source"])
            original=read(source / "result.json")
            if original["task"]!=record["task"] or record["target_case"] is not None and source.name!=record["target_case"]:
                continue
            cases.append({"id":record["id"]+"__"+source.name,"source":str(source),"event":base["event"],
                          "task":record["task"],"method":record["method"],"replicate":record["replicate"],
                          "candidate_path":str(candidate_path),"candidate_sha256":candidate["candidate_sha256"],
                          "source_result_sha256":base["source_result_sha256"],"checkpoint_sha256":base["checkpoint_sha256"],
                          "generation_slot":record["id"]})
    manifest={"schema":"local-recovery-suite-v1","cases":cases,"implementation":implementation(),
              "generation_audit_sha256":hashlib.sha256(args.generation_audit.read_bytes()).hexdigest(),
              "prefix_audit_sha256":hashlib.sha256(args.prefix_audit.read_bytes()).hexdigest(),
              "source_generation_manifest_sha256":source_manifest["sha256"],"watchdog_s":150,"split":"development"}
    manifest["sha256"]=digest(manifest)
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    bundle=ROOT / "results/offline-source-20261107/fixed-cells-seed0.json"
    with suite_lock(out):
        if (out / "manifest.json").exists():
            if read(out / "manifest.json")!=manifest:
                raise ValueError("frozen manifest/source drift")
        else:
            write_new(out / "manifest.json",manifest)
        if not args.run:
            print(json.dumps({"planned":len(cases)}))
            return
        for case in cases:
            folder=out / case["id"]
            if (folder / "process.json").exists():
                process=read(folder / "process.json")
                if process["exit_code"]!=0 or process["timed_out"]:
                    raise RuntimeError("terminal infrastructure error needs inspection")
                continue
            if folder.exists():
                raise RuntimeError("unclassified attempt; inspect live process")
            command=[sys.executable,"-m","repro.recovery.episode","--bundle",str(bundle),"--out",str(folder)]
            for key in ("source","event","method","replicate","generation_slot"):
                command += ["--"+key.replace("_","-"),str(case[key])]
            command += ["--candidate",case["candidate_path"]]
            process=run_process(command,ROOT,folder / "process.log",150)
            write_new(folder / "process.json",process)
            result=read(folder / "result.json") if (folder / "result.json").exists() else {}
            print(json.dumps({"id":case["id"],"success":result.get("success"),"steps":result.get("env_steps"),
                              "protocol_valid":result.get("protocol_valid"),"helper_error":result.get("helper_error"),"process":process}),flush=True)
            if process["exit_code"]!=0 or process["timed_out"]:
                raise RuntimeError("infrastructure/prefix failure retained; inspect")


if __name__=="__main__":
    main()
