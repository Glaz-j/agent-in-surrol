"""Audit generated local recovery without conflating a helper error with success."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from report_stress_suite import read,sha,digest,need,validate_actions
from repro.recovery.contract import helper_code


def audit(root):
    root=Path(root)
    manifest=read(root / "manifest.json")
    need(manifest["sha256"]==digest({k:v for k,v in manifest.items() if k!="sha256"}),"manifest identity")
    rows,errors,pending=[],[],[]
    for case in manifest["cases"]:
        folder=root / case["id"]
        if not (folder / "result.json").exists() or not (folder / "process.json").exists():
            pending.append(case["id"])
            continue
        try:
            result,process=read(folder / "result.json"),read(folder / "process.json")
            need(process["exit_code"]==0 and not process["timed_out"],"episode process")
            need(result["status"]=="completed" and result["error"] is None,"episode infrastructure")
            for key in ("task","method","replicate","candidate_sha256","source_result_sha256","checkpoint_sha256"):
                need(result[key]==case[key],"case identity: "+key)
            need(result["checkpoint_event"]==case["event"] and result["generation_cost_ref"]==case["generation_slot"],"case selection")
            need(result["implementation_sha256"]==digest(manifest["implementation"]),"implementation identity")
            required={"candidate.json","context.json","checkpoint.json","definition_output.json","public_trace.json","actions.json","final_state.json"}
            need(required<=result["evidence_sha256"].keys(),"required evidence missing")
            for name,expected in result["evidence_sha256"].items():
                path=(folder / name).resolve()
                need(path.is_relative_to(folder.resolve()) and sha(path.read_bytes())==expected,"artifact changed: "+name)
            source_folder=Path(case["source"])
            if not source_folder.exists() and case["source"].startswith("/mnt/e/"):
                source_folder=Path("E:/"+case["source"][7:])
            need(sha((source_folder / "result.json").read_bytes())==case["source_result_sha256"],"source changed")
            source=read(source_folder / "result.json")
            for key in ("initial_scene_sha256","initial_observation_sha256"):
                need(result[key]==source[key],"source initial state")
            candidate=read(folder / "candidate.json")
            need(candidate["candidate_sha256"]==case["candidate_sha256"]==digest({k:v for k,v in candidate.items() if k!="candidate_sha256"}),"candidate checksum")
            need(sha(helper_code(candidate).encode())==result["helper_code_sha256"],"helper structure/code")
            prefix=read(source_folder / "public_trace.json")
            actions,trace=read(folder / "actions.json"),read(folder / "public_trace.json")
            states,ctx=read(folder / "final_state.json"),read(folder / "context.json")
            event=prefix[case["event"]]
            step=event["after"][0]["step"]
            need(result["prefix_steps"]==step and actions[:step]==read(source_folder / "actions.json")[:step],"native prefix actions")
            need(result["checkpoint_sha256"]==digest(read(folder / "checkpoint.json")),"physical checkpoint")
            expected_ctx={"states":event["after"],"event":{"name":event["name"],"arguments":event["arguments"],
                          "outcome":event["returned"].get("log",{}).get("result",{})},
                          "max_extra_steps":max(0,min(6,event["after"][0]["steps_left"]-2))}
            need(ctx==expected_ctx and result["max_extra_steps"]==ctx["max_extra_steps"],"public helper context")
            start,stop=result["helper_trace_start"],result["helper_trace_stop"]
            commands=lambda events:[(e["name"],e["arguments"]) for e in events]
            need(commands(trace[:start])==commands(prefix[:case["event"]+1]),"prefix primitive sequence")
            need(commands(trace[stop:])==commands(prefix[case["event"]+1:]),"suffix changed outside helper")
            after=trace[stop-1]["after"][0]["step"] if stop>start else step
            need(0<=result["intervention_steps"]==after-step<=result["max_extra_steps"],"helper step budget")
            definition=read(folder / "definition_output.json")
            helper_error=definition.get("exception") or definition.get("error")
            if not helper_error:
                need((folder / "invocation.py").read_text(encoding="utf-8")=="recover("+repr(ctx)+")","helper invocation changed")
                output=read(folder / "helper_output.json")
                helper_error=output.get("exception") or output.get("error")
            need(helper_error==result["helper_error"],"helper error accounting")
            need(result["protocol_valid"]==(not helper_error and not result["step_limit_exceeded"]),"helper validity")
            spec=read(folder / "scenario.json")
            need(spec==read(source_folder / "scenario.json"),"scenario changed")
            path=validate_actions(actions,spec,len(states))/states[0]["world_scale"]
            need(abs(path-result["path_m_total"])<1e-12,"path metric")
            need(len(actions)==result["env_steps"]<=50 and result["success"]==states[0]["success"],"backend outcome")
            need(result["model_calls"]==result["input_tokens"]==result["output_tokens"]==0,"online accounting")
            rows.append({**case,"success":result["success"],"protocol_valid":result["protocol_valid"],
                         "valid_success":result["success"] and result["protocol_valid"],"env_steps":result["env_steps"],
                         "intervention_steps":result["intervention_steps"],"prefix_steps":step,
                         "helper_error":helper_error,"step_limit_exceeded":result["step_limit_exceeded"],
                         "process_wall_s":process["wall_s"],"result_sha256":sha((folder / "result.json").read_bytes())})
        except Exception as exc:
            errors.append({"id":case["id"],"error":str(exc)})
    groups=defaultdict(list)
    for row in rows:
        groups[(row["method"],row["replicate"] if row["method"]=="library" else None)].append(row)
    summary=[{"method":m,"library_replicate":r,"n":len(group),"backend_successes":sum(x["success"] for x in group),
              "valid_successes":sum(x["valid_success"] for x in group),"helper_errors":sum(not x["protocol_valid"] for x in group),
              "intervention_steps":sum(x["intervention_steps"] for x in group)} for (m,r),group in sorted(groups.items())]
    return {"schema":"recovery-suite-audit-v1","manifest_sha256":manifest["sha256"],"complete_valid":not errors and not pending,
            "planned":len(manifest["cases"]),"valid":len(rows),"errors":errors,"pending":pending,"summary":summary,"episodes":rows,
            "note":"All failures are retained. valid_success additionally requires the declared helper contract; generation costs remain in the source audit."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=audit(args.root)
    with args.out.open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(report,handle,indent=2)
    print(json.dumps({k:report[k] for k in ("complete_valid","planned","valid","errors","summary")}))
    return 0 if report["complete_valid"] else 2


if __name__=="__main__":
    main()
