"""Add a generous native online reference to the low-call-budget curves."""
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest
from repro.scheduled.suite import implementation
from repro.paired.suite import suite_lock
from repro.paired.process_watchdog import run_process


def main():
    source=read(ROOT / "runs/scheduled-budget4-v1-20261112/manifest.json")
    if source["implementation"] != implementation():
        raise ValueError("scheduled runtime drift")
    cases=[]
    for original in source["cases"]:
        if original["method"] == "online":
            case=copy.deepcopy(original)
            case.update(max_model_calls=40,id=original["id"].removesuffix("_b4")+"_b40")
            cases.append(case)
    if len(cases)!=6:
        raise ValueError("all six declared strong-attenuation scenes required")
    manifest={k:copy.deepcopy(v) for k,v in source.items() if k not in ("sha256","cases")}
    manifest.update(cases=cases,source_manifest_sha256=source["sha256"],
                    selection="All native online scenes, 40-call cap; same 900-second wall budget and native physical horizon. No outcome selection.",
                    runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    manifest["sha256"]=digest(manifest)
    out=ROOT / "runs/scheduled-full-online-v1-20261112"
    out.mkdir(parents=True,exist_ok=True)
    bundle=ROOT / "results/offline-source-20261107/fixed-cells-seed0.json"
    with suite_lock(out):
        if (out / "manifest.json").exists():
            if read(out / "manifest.json")!=manifest:
                raise ValueError("native reference manifest changed")
        else:
            write_new(out / "manifest.json",manifest)
        for case in cases:
            folder=out / case["id"]
            if (folder / "process.json").exists():
                process=read(folder / "process.json")
                if process["exit_code"]!=0 or process["timed_out"] or not (folder / "result.json").exists():
                    raise RuntimeError("terminal native reference needs inspection")
                continue
            if folder.exists():
                raise RuntimeError("unclassified attempt; inspect live process")
            command=[sys.executable,str(ROOT / "scripts/run_with_local_proxy.py"),"repro.scheduled.episode",
                     "--task",case["task"],"--seed",str(case["seed"]),"--condition",case["condition"],
                     "--method","online","--blocks","guarded","--max-model-calls","40","--budget-s","900",
                     "--bundle",str(bundle),"--out",str(folder)]
            process=run_process(command,ROOT,folder / "process.log",930)
            write_new(folder / "process.json",process)
            result=read(folder / "result.json") if (folder / "result.json").exists() else {}
            print(json.dumps({"id":case["id"],"success":result.get("success"),"steps":result.get("env_steps"),
                              "calls":result.get("accounting",{}).get("model_calls"),"process":process}),flush=True)
            if process["exit_code"]!=0 or process["timed_out"] or result.get("error"):
                raise RuntimeError("native reference error retained; inspect")


if __name__=="__main__":
    main()
