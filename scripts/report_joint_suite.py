"""Audit joint lineage and optionally check copied-executor action parity."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from scripts.report_efficiency_suite import audit as base_audit, read, digest, need
from repro.repair.candidate import validate_candidate, verify_source_parent
from repro.joint.suite import transform


def audit(root, reference=None):
    root=Path(root)
    report=base_audit(root)
    manifest=read(root / "manifest.json")
    bundle=read(ROOT / "results/offline-source-20261107/fixed-cells-seed0.json")
    cases={c["id"]:c for c in manifest["cases"]}
    children={c["candidate_sha256"]:c for c in manifest["children"]}
    verified=[]
    for row in report["episodes"]:
        try:
            case=cases[row["id"]]
            folder=root / row["id"]
            result=read(folder / "result.json")
            candidate=validate_candidate(read(folder / "candidate.json"))
            ancestors=read(folder / "ancestors.json")
            verify_source_parent(candidate,bundle,ancestors=ancestors)
            if case["parent_path"]:
                need(len(ancestors)==1,"exactly one generated parent required")
                child=children[candidate["candidate_sha256"]]
                expected,changes=transform(ancestors[0],child["factor"])
                need(expected==candidate and changes==child["changed_calls"],"parameter-only derivation")
                need(ancestors[0]["candidate_sha256"]==child["parent_sha256"],"manifest parent")
            else:
                need(not ancestors,"parity parent must be direct P0 child")
            if reference:
                need(not case["parent_path"],"parity compares unchanged parents only")
                old=Path(reference) / f"{case['parent_id']}_s{case['seed']}_{case['condition']}"
                prior=read(old / "result.json")
                for key in ("initial_scene_sha256","initial_observation_sha256","scenario_sha256",
                            "response_sequence_sha256","success","env_steps"):
                    need(result[key]==prior[key],"executor parity: "+key)
                for name in ("actions.json","final_state.json"):
                    need(read(folder / name)==read(old / name),"exact executor replay: "+name)
                def primitive_events(path):
                    return [{k:v for k,v in event.items() if k!="wall_s"} for event in read(path)]
                need(primitive_events(folder / "public_trace.json")==primitive_events(old / "public_trace.json"),
                     "primitive commands, outcomes and states differ")
                need(read(folder / "implementation.json")["base"]==read(old / "implementation.json"),"frozen base evaluator")
                verified.append(row["id"])
        except Exception as exc:
            report["errors"].append({"id":row["id"],"error":str(exc)})
    report["schema"]="joint-audit-v1"
    report["complete_valid"]=report["complete_valid"] and not report["errors"]
    report["exact_parent_replays"]=verified
    report["notes"].append("Generated program is the direct parent; joint descendants preserve and verify that ancestry.")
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
    print(json.dumps({k:report[k] for k in ("complete_valid","planned","valid","errors","exact_parent_replays")}))
    return 0 if report["complete_valid"] else 2


if __name__=="__main__":
    raise SystemExit(main())
