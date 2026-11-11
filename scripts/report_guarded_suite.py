"""Audit guarded runtime, reconstruct blocks, and verify optional P0 parity."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from scripts.report_stress_suite import audit as base_audit, read, need
from repro.guarded.blocks import segment
from repro.repair.candidate import candidate_responses


def audit(root, reference=None):
    root=Path(root)
    report=base_audit(root)
    bundle=read(ROOT / "results/offline-source-20261107/fixed-cells-seed0.json")
    manifest=read(root / "manifest.json")
    verified=[]
    for case in manifest["cases"]:
        folder=root / case["id"]
        if not (folder / "result.json").exists():
            continue
        try:
            result=read(folder / "result.json")
            responses=candidate_responses(read(folder / "candidate.json")) if case["candidate_sha256"] else bundle["policies"][case["task"]]["responses"]
            blocks,mapping=segment(responses,case["blocks"])
            need(read(folder / "blocks.json")=={"responses":blocks,"mapping":mapping},"block reconstruction")
            if reference:
                need(case["policy"]=="p0","parity requires unmodified P0")
                old=Path(reference) / f"{case['task']}_s{case['seed']}_{case['condition']}_p0"
                prior=read(old / "result.json")
                for field in ("initial_scene_sha256","initial_observation_sha256","success","env_steps"):
                    need(result[field]==prior[field],"P0 parity: "+field)
                new_spec,old_spec=read(folder / "scenario.json"),read(old / "scenario.json")
                need(new_spec["condition"]==old_spec["condition"]=="clean","cross-version gate is clean only")
                need({k:v for k,v in new_spec.items() if k!="version"}=={k:v for k,v in old_spec.items() if k!="version"},
                     "physical scenario specification differs")
                for name in ("actions.json","final_state.json"):
                    need(read(folder / name)==read(old / name),"exact native action/state parity: "+name)
                # Guarded -> stress -> adaptive -> efficiency.
                base=read(folder / "implementation.json")["runtime"]["runtime"]["base"]
                need(base==read(old / "implementation.json"),"same frozen efficiency dependencies")
                verified.append(case["id"])
        except Exception as exc:
            report["errors"].append({"id":case["id"],"error":str(exc)})
    report["schema"]="guarded-runtime-audit-v1"
    report["complete_valid"]=report["complete_valid"] and not report["errors"]
    report["p0_exact_replays"]=verified
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("--reference",type=Path)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=audit(args.root,args.reference)
    with args.out.open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(report,handle,indent=2)
    print(json.dumps({k:report[k] for k in ("complete_valid","planned","valid","errors","p0_exact_replays","summary")}))
    return 0 if report["complete_valid"] else 2


if __name__=="__main__":
    raise SystemExit(main())
