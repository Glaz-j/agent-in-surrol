"""Describe retained failure evidence without rerunning or adapting the experiment."""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def observations(result,states,events,decisions,tool_turns=None):
    motions=[]
    for index,event in enumerate(events):
        if event["name"] not in ("move_to","move_to_both"):
            continue
        outcome=event.get("returned",{}).get("log",{}).get("result",{})
        pieces=[outcome] if "reached" in outcome else [outcome.get("first",{}),outcome.get("second",{})]
        motions.append({"trace_index":index,"primitive":event["name"],
            "reached_flags":[p["reached"] for p in pieces if "reached" in p],
            "holding_after":[s.get("holding") for s in event.get("after",[])],
            "step_after":event.get("after",[{}])[0].get("step") if event.get("after") else None})
    alarms=[d for d in decisions if d.get("assessment",{}).get("alarm")]
    interventions=[{"decision_index":d.get("decision_index"),"step":d.get("step"),
                    "action":d["action"],"reason":d.get("assessment",{}).get("reason"),
                    "phase":d.get("assessment",{}).get("phase"),
                    "model_decision":d.get("model_decision"),
                    "plan_revision_before":d.get("plan_revision"),
                    "plan_revision_dispatched":d.get("dispatched_revision")}
                   for d in decisions if d.get("action") in ("local_retry","model")]
    turn_status=None if tool_turns is None else {
        "count":len(tool_turns),
        "reported_failed_turns":[{"index":t.get("index"),"tool":t.get("tool"),
                                  "env_steps":t.get("env_steps"),"sandbox_flags":t.get("sandbox_flags")}
                                 for t in tool_turns if t.get("ok") is False],
        "unknown_status_count":sum(t.get("ok") is not True and t.get("ok") is not False for t in tool_turns),
        "all_turns_reported_ok":bool(tool_turns) and all(t.get("ok") is True for t in tool_turns)}
    return {"backend_success":result["success"],"runtime_status":result["status"],
        "protocol_error":result["protocol_error"],"physical_steps":result["env_steps"],
        "remaining_physical_steps":[s["steps_left"] for s in states],
        "final_holding":[s.get("holding") for s in states],
        "final_goal_distance_m":[s["goal_dist"]/s["world_scale"] if s.get("goal_dist") is not None else None for s in states],
        "final_backend_truncated":any(s["truncated"] for s in states),
        "finish_message":result.get("finish"),"motion_results":motions,
        "interventions":interventions,"tool_execution":turn_status,
        "all_reported_motion_targets_reached":bool(motions) and all(m["reached_flags"] and all(m["reached_flags"]) for m in motions),
        "alarm_reasons":dict(Counter(d["assessment"]["reason"] for d in alarms)),
        "alarms_without_retry_or_model":[{"step":d["step"],"reason":d["assessment"]["reason"],"action":d["action"]}
                                         for d in alarms if d["action"] not in ("local_retry","model")],
        "local_retries":result["accounting"]["local_retries"],"model_calls":result["accounting"]["model_calls"]}


def describe(audit_path):
    audit=read(audit_path)
    if audit["schema"] not in ("confirmation-audit-v1","confirmation-audit-v2") or audit["stage"]!="confirmation" or audit["errors"]:
        raise ValueError("error-free confirmation checkpoint required")
    rows=audit["episodes"]
    if len({r["id"] for r in rows})!=len(rows):
        raise ValueError("duplicate audited rows")
    paired=defaultdict(list)
    for r in rows:
        paired[(r["source"],r["task"],r["seed"],r["condition"])].append({"policy":r["policy"],"success":r["valid_success"],"steps":r["env_steps"],"infrastructure_fault":r.get("infrastructure_fault")})
    failed=[]
    for row in rows:
        if row["valid_success"]:
            continue
        result_path=ROOT/row["result_path"]
        if sha(result_path)!=row["result_sha256"]:
            raise ValueError("result changed after audit")
        result=read(result_path)
        files=("final_state.json","public_trace.json","arbitration/decisions.jsonl","tool_turns.json")
        for name in files:
            if sha(result_path.parent/name)!=result["evidence_sha256"][name]:
                raise ValueError("failure evidence changed")
        states=read(result_path.parent/files[0])
        trace=read(result_path.parent/files[1])
        decisions=[json.loads(line) for line in (result_path.parent/files[2]).read_text(encoding="utf-8").splitlines()]
        tool_turns=read(result_path.parent/files[3])
        failed.append({"id":row["id"],"task":row["task"],"source":row["source"],"seed":row["seed"],"condition":row["condition"],
            "policy":row["policy"],"result_path":row["result_path"],"result_sha256":row["result_sha256"],
            "infrastructure_fault":row.get("infrastructure_fault"),
            "observations":observations(result,states,trace,decisions,tool_turns),
            "audited_same_source_comparators":paired[(row["source"],row["task"],row["seed"],row["condition"])]})
    return {"schema":"confirmation-failure-description-v2","complete_matrix":audit.get("complete_artifacts",audit["complete_valid"]),
        "complete_clean_matrix":audit["complete_valid"], "infrastructure_faults":audit.get("infrastructure_faults",[]),
        "audit_path":audit_path.resolve().relative_to(ROOT).as_posix(),"audit_sha256":sha(audit_path),
        "descriptor_sha256":sha(Path(__file__)),"audited_episodes":len(rows),"failed_episodes":len(failed),"failures":failed,
        "notes":["Read-only descriptions of already audited outcomes; no new simulator or model calls.",
                 "Monitor labels and motion flags are observations, not a causal diagnosis or a reason to change the frozen algorithm.",
                 "An alarm can lack intervention because the available helper is inapplicable or budgets are exhausted; no unique cause is inferred.",
                 "Intervention steps are null when the native passthrough trace does not record them; request order is retained without inventing timings.",
                 "Tool ok flags describe runtime execution, not task correctness. Accepted model replacements can still fail the backend outcome.",
                 "The paired comparator list includes only the same source and already audited episodes. Missing comparisons are not failures.",
                 "A partial checkpoint cannot support a final method ranking."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--audit",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=describe(args.audit)
    with args.out.open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(report,handle,indent=2)
    print(json.dumps({k:report[k] for k in ("complete_matrix","audited_episodes","failed_episodes")}))


if __name__=="__main__":
    main()
