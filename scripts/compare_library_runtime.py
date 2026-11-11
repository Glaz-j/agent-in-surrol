"""Pair both generated banks, handwritten recovery and both fresh-prompt arms."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT / "results/efficiency-recovery-20261112"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def need(value,message):
    if not value:
        raise ValueError(message)


def compare():
    inputs=[]
    groups=defaultdict(dict)
    expected={(s,t,3,c) for s in (1,2) for t in ("NeedlePick","PegTransfer","BiPegTransfer")
              for c in ("position6","attenuation_long","attenuation_strong")}
    fingerprints={}
    for name,corrected in (("library-runtime-development-final-audit.json",False),
                           ("library-runtime-contract-development-final-audit.json",True)):
        path=BASE / name
        report=read(path)
        need(report["complete_valid"] and report["valid"]==(18 if corrected else 72),"complete helper matrix required")
        inputs.append({"path":path.relative_to(ROOT).as_posix(),"sha256":sha(path)})
        for row in report["episodes"]:
            key=(row["source"],row["task"],row["seed"],row["condition"])
            arm="fresh_explicit_contract" if corrected else row["policy"]
            need(arm not in groups[key],"duplicate helper case")
            result_path=ROOT / row["result_path"]
            need(sha(result_path)==row["result_sha256"],"audited result changed")
            r=read(result_path)
            fingerprint={k:r[k] for k in ("initial_scene_sha256","initial_observation_sha256","scenario_sha256","source_bundle_sha256")}
            need(fingerprints.setdefault(key,fingerprint)==fingerprint,"helper arms use different scenes/source")
            if arm=="handwritten":
                ref=ROOT / f'runs/deployment-stress-r{row["source"]}-v1-20261112' / row["id"].replace("_handwritten","_recover")
                need(read(ref / "actions.json")==read(result_path.parent / "actions.json"),"handwritten actions differ from screened recovery")
            groups[key][arm]=row
    arms=("handwritten","library_r0","library_r1","fresh","fresh_explicit_contract")
    need(set(groups)==expected and all(set(g)==set(arms) for g in groups.values()),"complete paired helper comparison")
    summary=[]
    for source in (1,2):
        for arm in arms:
            rows=[g[arm] for k,g in groups.items() if k[0]==source]
            summary.append({"source":source,"arm":arm,"n":len(rows),"successes":sum(r["valid_success"] for r in rows),
                "invalid_helpers":sum(bool(r["protocol_error"]) for r in rows),
                **{f:sum(r[f] for r in rows) for f in ("env_steps","model_calls","total_tokens","local_retries","helper_steps")}})
    banks=read(BASE / "recovery-generation-final-audit.json")
    construction=[]
    for replicate in (0,1):
        rows=[r for r in banks["attempts"] if r["method"]=="library" and r["replicate"]==replicate]
        need(len(rows)==3 and all(r["tokens"] is not None for r in rows),"complete bank construction cost")
        construction.append({"bank":f"library_r{replicate}","model_calls":sum(r["http_attempts"] for r in rows),
                             "total_tokens":sum(r["tokens"]["total_tokens"] for r in rows)})
    pairs=[]
    for arm in arms[1:]:
        common=[g for g in groups.values() if g["handwritten"]["valid_success"] and g[arm]["valid_success"]]
        pairs.append({"reference":"handwritten","arm":arm,"n":18,"common_success_n":len(common),
            "gains":[list(k) for k,g in groups.items() if not g["handwritten"]["valid_success"] and g[arm]["valid_success"]],
            "regressions":[list(k) for k,g in groups.items() if g["handwritten"]["valid_success"] and not g[arm]["valid_success"]],
            "common_steps":{a:sum(g[a]["env_steps"] for g in common) for a in ("handwritten",arm)}})
    return {"schema":"autonomous-library-comparison-v1","complete":True,"physical_episodes":90,
        "paired_scenes":18,"inputs":inputs,"summary":summary,"bank_construction_once":construction,"pairs":pairs,
        "notes":["All scenes are development-exposed; both banks and both fresh-prompt versions remain reported.",
                 "The original fresh prompt omitted explicit checker limitations and is not an equal-information comparison to bank generation.",
                 "The corrected fresh arm covers all eighteen scenes, not only failed attempts.",
                 "Handwritten recovery actions match the earlier screened recovery on all eighteen cases.",
                 "Library construction costs are charged once; fresh generation costs belong to actual triggering episodes.",
                 "The transferred NeedlePick bank is specialized to an open-jaw grasp approach; it declines the closed-jaw unfinished motion that triggers source-one failures."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    r=compare()
    with args.out.open("x",encoding="utf-8",newline="\n") as h:
        json.dump(r,h,indent=2)
    print(json.dumps({k:r[k] for k in ("summary","bank_construction_once","pairs")}))


if __name__ == "__main__":
    main()
