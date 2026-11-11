"""Compare long/short/adaptive blocks on exactly the same development scenes."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def compare(sources):
    groups=defaultdict(list)
    scene_identity={}
    identities=set()
    for audit_path,root in sources:
        audit,root=read(audit_path),Path(root)
        if not audit["complete_valid"]:
            raise ValueError("complete audit required")
        if read(root / "manifest.json")["sha256"] != audit["manifest_sha256"]:
            raise ValueError("audit identifies another manifest")
        for row in audit["episodes"]:
            folder=root / row["id"]
            raw=(folder / "result.json").read_bytes()
            if hashlib.sha256(raw).hexdigest()!=row["result_sha256"]:
                raise ValueError("audited episode changed")
            result=json.loads(raw)
            key=(row["task"],row["seed"],row["condition"])
            fingerprint=tuple(result[k] for k in ("initial_scene_sha256","initial_observation_sha256","scenario_sha256","source_bundle_sha256"))
            if key in scene_identity and scene_identity[key]!=fingerprint:
                raise ValueError("scene mismatch")
            scene_identity[key]=fingerprint
            identities.add(result["implementation_sha256"])
            if row["max_model_calls"]!=0 or row["model_calls"]!=0:
                raise ValueError("offline block comparison only")
            trace_path=folder / "public_trace.json"
            if hashlib.sha256(trace_path.read_bytes()).hexdigest()!=result["evidence_sha256"]["public_trace.json"]:
                raise ValueError("public trace changed")
            decisions_path=folder / "arbitration/decisions.jsonl"
            if hashlib.sha256(decisions_path.read_bytes()).hexdigest()!=result["evidence_sha256"]["arbitration/decisions.jsonl"]:
                raise ValueError("decision trace changed")
            decisions=[json.loads(line) for line in decisions_path.read_text().splitlines()]
            groups[(row["method"],row["blocks"])].append({**row,"scene":key,
                "public_state_queries":sum(e["name"]=="view_env_state" for e in read(trace_path)),
                "dispatches":len(decisions)})
    expected={(m,b) for m in ("fixed","retry_flags","retry_progress") for b in ("long","short","adaptive")}
    if len(identities)!=1 or set(groups)!=expected:
        raise ValueError("different executors or missing block/method groups")
    for group in groups.values():
        if len(group)!=len(scene_identity) or {r["scene"] for r in group}!=set(scene_identity):
            raise ValueError("unpaired or duplicate scene")
    common={key for key in scene_identity if all(next(r for r in group if r["scene"]==key)["success"] for group in groups.values())}
    summary=[]
    for (method,blocks),group in sorted(groups.items()):
        summary.append({"method":method,"blocks":blocks,"n":len(group),"successes":sum(r["success"] for r in group),
            "local_retries":sum(r["local_retries"] for r in group),"public_state_queries":sum(r["public_state_queries"] for r in group),
            "dispatches":sum(r["dispatches"] for r in group),"common_success_steps":sum(r["env_steps"] for r in group if r["scene"] in common),
            "all_case_steps":sum(r["env_steps"] for r in group)})
    return {"schema":"block-length-comparison-v1","paired_scenes":len(scene_identity),"common_successes_all_groups":len(common),
            "summary":summary,"audit_inputs":[{"path":str(a),"sha256":hashlib.sha256(Path(a).read_bytes()).hexdigest()} for a,r in sources],
            "notes":["All cases are exposed development data.","All-case steps include failures and are not a speedup metric.",
                     "Public state queries include both original program and monitor queries.","Short and adaptive split only top-level statements; compound Python stays atomic."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",nargs=2,action="append",required=True,metavar=("AUDIT","ROOT"))
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    result=compare(args.source)
    with args.out.open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(result,handle,indent=2)
    print(json.dumps(result["summary"]))


if __name__=="__main__":
    main()
