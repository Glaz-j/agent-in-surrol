"""Aggregate complete audited model-call curves without resampling the pilot."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/efficiency-recovery-20261112"
INPUTS = (
    ("scheduled-pilot-final-audit.json","scheduled-online-pilot-v1-20261112"),
    ("scheduled-budget1-audit.json","scheduled-budget1-v1-20261112"),
    ("scheduled-budget2-rest-audit.json","scheduled-budget2-rest-v1-20261112"),
    ("scheduled-budget4-audit.json","scheduled-budget4-v1-20261112"),
    ("scheduled-zero-fixed-audit.json","scheduled-zero-fixed-v1-20261112"),
    ("scheduled-zero-local-rest-audit.json","scheduled-zero-local-rest-v1-20261112"),
    ("scheduled-local-parity-audit.json","scheduled-local-parity-v1-20261112"),
)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def need(condition,message):
    if not condition:
        raise ValueError(message)


def compare():
    groups, scenes, inputs = defaultdict(list), {}, []
    identity = None
    seen = set()
    for report_name, root_name in INPUTS:
        audit_path, root = BASE / report_name, ROOT / "runs" / root_name
        report, manifest = read(audit_path), read(root / "manifest.json")
        need(report["complete_valid"] and report["manifest_sha256"] == manifest["sha256"], "complete audited matrix required: "+root_name)
        if identity is None:
            identity = manifest["implementation"]
        need(identity == manifest["implementation"], "budget curve implementation changed")
        for row in report["episodes"]:
            case_key = (row["task"],row["seed"],row["method"],row["max_model_calls"])
            need(case_key not in seen,"duplicate episode in budget curve")
            seen.add(case_key)
            result_path = root / row["id"] / "result.json"
            need(sha(result_path) == row["result_sha256"], "audited result changed")
            result = read(result_path)
            need(row["condition"] == "attenuation_strong" and row["blocks"] == "guarded", "budget curve physical setup differs")
            scene_key = (row["task"],row["seed"])
            fingerprint = {k:result[k] for k in ("initial_scene_sha256","initial_observation_sha256","scenario_sha256","source_bundle_sha256")}
            need(scenes.setdefault(scene_key,fingerprint) == fingerprint,"budget arms have different initial conditions")
            groups[(row["method"],row["max_model_calls"])].append((row,result))
        inputs.append({"audit":str(audit_path.relative_to(ROOT)), "audit_sha256":sha(audit_path), "root":str(root.relative_to(ROOT))})
    expected = {(t,s) for t in ("NeedlePick","PegTransfer","BiPegTransfer") for s in (1,2)}
    expected_groups = {(m,b) for m in ("periodic","trigger_flags","hybrid_contract","online") for b in (1,2,4)} | {("fixed",0),("local_contract",0)}
    need(set(groups)==expected_groups and set(scenes)==expected,"complete declared budget grid required")
    summary = []
    for (method,budget), rows in sorted(groups.items()):
        need(len(rows)==6 and {(r["task"],r["seed"]) for r,v in rows}==expected,"incomplete paired scene coverage")
        costs = {}
        for field in ("input_tokens","output_tokens","total_tokens","cached_input_tokens","reasoning_output_tokens"):
            values = [r["accounting"][field] for _,r in rows]
            costs[field] = sum(values) if all(v is not None for v in values) else None
        summary.append({"method":method,"call_cap":budget,"n":6,"successes":sum(r["valid_success"] for r,v in rows),
                        "invalid_proposals":sum(bool(r["protocol_error"]) for r,v in rows),
                        "model_calls":sum(r["model_calls"] for r,v in rows),"local_retries":sum(r["local_retries"] for r,v in rows),
                        "env_steps_all_attempts":sum(r["env_steps"] for r,v in rows),
                        "model_wait_s":sum(r["model_wait_s"] for r,v in rows),
                        "process_wall_s":sum(r["process_wall_s"] for r,v in rows),**costs})
    return {"schema":"scheduled-budget-comparison-v1","unique_episodes":len(seen),"summary":summary,"inputs":inputs,
            "notes":["All scenes are development-exposed. Source construction costs are separate and reused once.",
                     "Cap-two pilot episodes are reused, not resampled. Zero-call BiPeg local references reuse the existing parity runs.",
                     "Each cap uses a separate model sample; success need not be monotonic with budget.",
                     "Cached modes retain their last program when call budgets end; native online has no cached fallback.",
                     "Program proposals use a conservative static checker in addition to the native sandbox; rejected attempts and their costs are included.",
                     "All-attempt steps and elapsed time are not speed rankings: early failures can be cheaper than completed tasks."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=compare()
    with args.out.open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(report,handle,indent=2)
    print(json.dumps(report["summary"]))


if __name__ == "__main__":
    main()
