"""Pair P0, parameter-only, code-only and joint descendants on identical scenes."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def checked_source(audit_path,root):
    audit=read(audit_path)
    manifest=read(root / "manifest.json")
    if not audit["complete_valid"] or audit["manifest_sha256"]!=manifest["sha256"]:
        raise ValueError("matching complete audit required")
    records={}
    for row in audit["episodes"]:
        raw=(root / row["id"] / "result.json").read_bytes()
        if hashlib.sha256(raw).hexdigest()!=row["result_sha256"]:
            raise ValueError("audited result changed")
        records[row["id"]]=(row,json.loads(raw))
    return audit,manifest,records


def compare(args):
    inputs={name:checked_source(getattr(args,name+"_audit"),getattr(args,name+"_root"))
            for name in ("baseline","parameters","parents","joint","parity")}
    if len(inputs["parity"][0]["exact_parent_replays"])!=6:
        raise ValueError("six exact parent replays required")
    if inputs["parity"][1]["implementation"]!=inputs["joint"][1]["implementation"]:
        raise ValueError("joint executor changed since parity gate")
    if inputs["joint"][1]["implementation"]["base"]!=inputs["parents"][1]["implementation"]:
        raise ValueError("parent executor dependency drift")
    for name in ("baseline","parameters"):
        if inputs[name][1]["implementation"]!=inputs["parents"][1]["implementation"]:
            raise ValueError("baseline executor drift")
    indexes={}
    for name in ("baseline","parameters","parents"):
        indexes[name]={(r["task"],r["seed"],r["condition"],r["method"],r.get("replicate")):(r,v)
                       for r,v in inputs[name][2].values()}
    groups=defaultdict(list)
    for case in inputs["joint"][1]["cases"]:
        child,child_result=inputs["joint"][2][case["id"]]
        factor=float(case["method"].split("_f")[1])
        scene=(case["task"],case["seed"],case["condition"])
        arms={"p0":indexes["baseline"][(*scene,"p0",None)],
              "parameters":indexes["parameters"][(*scene,"parameters",0 if factor==1.15 else 1)],
              "code":indexes["parents"][(*scene,"profile",case["replicate"])],
              "joint":(child,child_result)}
        if arms["code"][0]["id"]!=f"{case['parent_id']}_s{case['seed']}_{case['condition']}":
            raise ValueError("wrong generated direct parent")
        for field in ("initial_scene_sha256","initial_observation_sha256","scenario_sha256","source_bundle_sha256"):
            if len({v[field] for r,v in arms.values()})!=1:
                raise ValueError("unpaired scenario: "+field)
        groups[(factor,case["replicate"])].append(arms)
    summary=[]
    for (factor,replicate),cases in sorted(groups.items()):
        common=[c for c in cases if all(r["success"] for r,v in c.values())]
        pairwise=[]
        for control in ("p0","parameters","code"):
            shared=[c for c in cases if c[control][0]["success"] and c["joint"][0]["success"]]
            original=sum(c[control][0]["env_steps"] for c in shared)
            new=sum(c["joint"][0]["env_steps"] for c in shared)
            pairwise.append({"control":control,"common_successes":len(shared),"control_steps":original,"joint_steps":new,
                "step_reduction_fraction":1-new/original if original else None,
                "fixed":[c["joint"][0]["id"] for c in cases if not c[control][0]["success"] and c["joint"][0]["success"]],
                "regressed":[c["joint"][0]["id"] for c in cases if c[control][0]["success"] and not c["joint"][0]["success"]]})
        summary.append({"factor":factor,"generation_replicate":replicate,"n":len(cases),"common_successes_all_four":len(common),
            "arms":{name:{"successes":sum(c[name][0]["success"] for c in cases),
                          "common_success_steps":sum(c[name][0]["env_steps"] for c in common),
                          "common_success_path_m":sum(c[name][0]["path_m_total"] for c in common)}
                    for name in ("p0","parameters","code","joint")},"pairwise":pairwise})
    return {"schema":"joint-factorial-comparison-v1","summary":summary,
            "audits":{name:{"manifest_sha256":value[0]["manifest_sha256"],
                           "audit_sha256":hashlib.sha256(getattr(args,name+"_audit").read_bytes()).hexdigest()}
                      for name,value in inputs.items()},
            "notes":["Known development cases, not independent confirmation.",
                     "Both fixed grid values and both generation replicates are reported without per-scene selection.",
                     "Parent generation cost is incurred once; joint children add 144 simulator evaluations and zero model calls.",
                     "Shared-success motion denominators are explicit; failed early termination is not an efficiency gain."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("baseline","parameters","parents","joint","parity"):
        p.add_argument("--"+name+"-audit",type=Path,required=True)
        p.add_argument("--"+name+"-root",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    result=compare(args)
    with args.out.open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(result,handle,indent=2)
    print(json.dumps(result["summary"]))


if __name__=="__main__":
    main()
