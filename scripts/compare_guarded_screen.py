"""Compare audited checkpoint/monitor factors across versioned executors."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from compare_stress_factorial import load
from report_stress_suite import read,sha,need


def base(identity):
    while "efficiency_sources" not in identity:
        if "base" in identity:
            identity=identity["base"]
        elif "runtime" in identity:
            identity=identity["runtime"]
        else:
            raise ValueError("unknown executor ancestry")
    return identity


def compare(args):
    gate=read(args.parity_audit)
    need(gate["complete_valid"] and len(gate["p0_exact_replays"])==3,"guarded parity gate required")
    gate_manifest=read(args.parity_root / "manifest.json")
    need(gate_manifest["sha256"]==gate["manifest_sha256"],"parity manifest differs")
    original={}
    base_id=None
    for audit_path,root in args.baseline:
        identity=base(read(Path(root) / "manifest.json")["implementation"])
        if base_id is None:
            base_id=identity
        need(identity==base_id,"baseline executor drift")
        for row,result in load(audit_path,root):
            if row["policy"]=="p0":
                key=(row["task"],row["seed"],row["condition"])
                need(key not in original,"duplicate baseline")
                original[key]=(row,result)
    groups=defaultdict(list)
    for audit_path,root in args.screen:
        identity=read(Path(root) / "manifest.json")["implementation"]
        need(base(identity)==base_id,"physical executor changed")
        if "guarded_sources" in identity:
            need(identity==gate_manifest["implementation"],"guarded executor changed after parity gate")
        for row,result in load(audit_path,root):
            key=(row["task"],row["seed"],row["condition"])
            need(key in original,"missing P0 scene")
            prior_row,prior=original[key]
            for field in ("initial_scene_sha256","initial_observation_sha256","scenario_sha256","source_bundle_sha256"):
                need(result[field]==prior[field],"paired scene differs: "+field)
            trace_path=Path(root) / row["id"] / "public_trace.json"
            need(sha(trace_path.read_bytes())==result["evidence_sha256"]["public_trace.json"],"query trace changed")
            queries=sum(e["name"]=="view_env_state" for e in read(trace_path))
            groups[(row["policy"],row["blocks"])].append((prior_row,{**row,"public_state_queries":queries}))
    summaries=[]
    for (policy,blocks),pairs in sorted(groups.items()):
        need(len(pairs)==len(original) and {(r["task"],r["seed"],r["condition"]) for a,r in pairs}==set(original),"unequal or duplicate scenes")
        common=[(a,b) for a,b in pairs if a["success"] and b["success"]]
        old_steps=sum(a["env_steps"] for a,b in common)
        new_steps=sum(b["env_steps"] for a,b in common)
        summaries.append({"policy":policy,"blocks":blocks,"n":len(pairs),"baseline_successes":sum(a["success"] for a,b in pairs),
            "successes":sum(b["success"] for a,b in pairs),"common_successes":len(common),"baseline_steps_paired":old_steps,
            "candidate_steps_paired":new_steps,"step_reduction_fraction":1-new_steps/old_steps if old_steps else None,
            "local_retries":sum(b["local_retries"] for a,b in pairs),"public_state_queries":sum(b["public_state_queries"] for a,b in pairs),
            "fixed":[b["id"] for a,b in pairs if b["success"] and not a["success"]],
            "regressed":[b["id"] for a,b in pairs if a["success"] and not b["success"]]})
    return {"schema":"guarded-factorial-comparison-v1","baseline_scenes":len(original),"summary":summaries,
            "inputs":[{"audit":str(a),"root":str(r),"audit_sha256":sha(Path(a).read_bytes())} for a,r in args.baseline+args.screen],
            "parity_audit_sha256":sha(args.parity_audit.read_bytes()),
            "notes":["Development comparison; original P0 references are reused and charged once.",
                     "All executors share the identical frozen physics/instrumentation base; guarded splitting passed exact native parity.",
                     "Report success separately from common-success motion. Extra queries are measured, not assumed to be expensive.",
                     "A combination improving over either component does not by itself prove a positive additive interaction or independent generalization."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",nargs=2,action="append",required=True)
    p.add_argument("--screen",nargs=2,action="append",required=True)
    p.add_argument("--parity-audit",type=Path,required=True)
    p.add_argument("--parity-root",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    result=compare(args)
    with args.out.open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(result,handle,indent=2)
    print(json.dumps(result["summary"]))


if __name__=="__main__":
    main()
