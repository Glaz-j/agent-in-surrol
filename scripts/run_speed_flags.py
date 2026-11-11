"""Complete the necessary speed-plus-simple-flags control without changing live executors."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.offline.bundle import read,write_new
from repro.offline.identity import digest
from repro.guarded.suite import implementation
from repro.paired.suite import suite_lock
from repro.paired.process_watchdog import run_process


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--blocks",choices=("short","guarded"),required=True)
    p.add_argument("--run",action="store_true")
    args=p.parse_args()
    source=read(ROOT / "runs/guarded-factorial-v1-20261112/manifest.json")
    if source["implementation"]!=implementation():
        raise ValueError("guarded evaluator changed")
    cases=[]
    for original in source["cases"]:
        if original["policy"]!="speed_contract":
            continue
        case=copy.deepcopy(original)
        case.update(policy="speed_flags",method="retry_flags",blocks=args.blocks,
                    id=f"{case['task']}_s{case['seed']}_{case['condition']}_speed_flags_{args.blocks}")
        cases.append(case)
    if len(cases)!=24:
        raise ValueError("complete 24-scene control required")
    manifest={k:copy.deepcopy(v) for k,v in source.items() if k not in ("sha256","cases","selection")}
    manifest.update(cases=cases,selection="Simple flag recovery plus the same 1.30 speed program; all 24 declared stress scenes.",
                    source_manifest_sha256=source["sha256"],runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    manifest["sha256"]=digest(manifest)
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    bundle=ROOT / "results/offline-source-20261107/fixed-cells-seed0.json"
    with suite_lock(out):
        if (out / "manifest.json").exists():
            if read(out / "manifest.json")!=manifest:
                raise ValueError("frozen control changed")
        else:
            write_new(out / "manifest.json",manifest)
        if not args.run:
            print(json.dumps({"prepared":len(cases),"sha256":manifest["sha256"]}))
            return
        for case in cases:
            folder=out / case["id"]
            if (folder / "process.json").exists():
                process=read(folder / "process.json")
                if process["exit_code"]!=0 or process["timed_out"] or not (folder / "result.json").exists():
                    raise RuntimeError("terminal incomplete control")
                continue
            if folder.exists():
                raise RuntimeError("unclassified attempt; inspect live process")
            command=[sys.executable,"-m","repro.guarded.episode","--bundle",str(bundle),"--out",str(folder),
                     "--candidate",case["candidate_path"]]
            for key in ("task","seed","condition","policy","method","blocks"):
                command += ["--"+key,str(case[key])]
            process=run_process(command,ROOT,folder / "process.log",150)
            write_new(folder / "process.json",process)
            result=read(folder / "result.json") if (folder / "result.json").exists() else {}
            print(json.dumps({"id":case["id"],"success":result.get("success"),"steps":result.get("env_steps"),"process":process}),flush=True)
            if process["exit_code"]!=0 or process["timed_out"] or result.get("error"):
                raise RuntimeError("control error retained; inspect")


if __name__=="__main__":
    main()
