"""Apply the frozen analysis to a complete, independently audited matrix.

This is a reporting tool, not an adaptive selection or experiment dispatcher.
No partial confirmation scores are accepted as a final comparison.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
from itertools import combinations
import json
import numpy as np
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.confirmation_statistics import exact_discordance, holm, paired_bootstrap
from scripts.compare_deployment_development import ARMS, ECM, TASKS, read, sha, need
from scripts.confirmation_infrastructure import registry, validate_fault, usage_parts

TOKEN_FIELDS = ("input_tokens", "output_tokens", "total_tokens", "cached_input_tokens", "reasoning_output_tokens")
COST_FIELDS = ("env_steps", "path_m_total", "public_state_queries", "local_retries", "model_calls",
               "model_wait_s", "process_wall_s", "startup_s", "execution_s") + TOKEN_FIELDS
PAIR_COSTS = ("env_steps", "path_m_total", "public_state_queries", "local_retries")
TIME_FIELDS = ("startup_s", "execution_s", "model_wait_s", "process_wall_s")


def scene(row):
    return row["task"], row["seed"], row["condition"]


def totals(rows, fields=COST_FIELDS):
    # Cache/reasoning counts are subsets, not additions to total_tokens.
    return {f: {"reported_sum": sum(r.get("request_usage",{}).get(f,{}).get("reported_sum", r[f] if r[f] is not None else 0) for r in rows),
                "unknown_episodes": sum(r[f] is None for r in rows)} for f in fields}


def time_distributions(rows):
    """All-attempt descriptive occupancy; failures and service faults stay included."""
    result={}
    for field in TIME_FIELDS:
        values=[r[field] for r in rows if r[field] is not None]
        need(all(np.isfinite(v) and v>=0 for v in values), "invalid observed duration")
        result[field]={"known_episodes":len(values),"unknown_episodes":len(rows)-len(values),
                       "median":float(np.median(values)) if values else None,
                       "p90":float(np.quantile(values,.90)) if values else None,
                       "min":min(values) if values else None,"max":max(values) if values else None}
    return result


def arm_summary(rows):
    tasks = defaultdict(list)
    for r in rows:
        tasks[r["task"]].append(r)
    successes = sum(r["valid_success"] for r in rows)
    faults = [r for r in rows if r.get("infrastructure_fault")]
    unknown = sum(r["infrastructure_fault"]["unknown_policy_endpoint"] for r in faults)
    return {"n": len(rows), "successes": successes,
            "infrastructure_faults":len(faults), "unknown_policy_endpoints":unknown,
            "completion_sensitivity_count_bounds":[successes,successes+unknown],
            "outcome_scope":"observed service-inclusive completion; unknown-endpoint bounds are not confidence intervals",
            "backend_successes": sum(r["success"] for r in rows),
            "task_macro_success": sum(sum(r["valid_success"] for r in g)/len(g) for g in tasks.values())/len(tasks),
            "per_task": {t: {"n":len(g), "successes":sum(r["valid_success"] for r in g)} for t,g in sorted(tasks.items())},
            "runtime_statuses": dict(Counter(r["runtime_status"] for r in rows)),
            "invalid_proposals":sum(bool(r["protocol_error"]) for r in rows),
            "all_attempt_costs":totals(rows),
            "all_attempt_time_distributions":time_distributions(rows),
            "tracking_quality": [{"id":r["id"], "quality":r["tracking_quality"]} for r in rows if r["task"] == "ActiveTrack"]}


def pair_effect(scenes, left, right, *, statistics=True):
    gains = [list(k) for k,v in scenes.items() if not v[left]["valid_success"] and v[right]["valid_success"]]
    regressions = [list(k) for k,v in scenes.items() if v[left]["valid_success"] and not v[right]["valid_success"]]
    shared = {k:v for k,v in scenes.items() if v[left]["valid_success"] and v[right]["valid_success"]}
    success_groups, step_groups = defaultdict(list), defaultdict(list)
    per_task = {}
    for k,v in scenes.items():
        success_groups[k[0]].append((int(v[left]["valid_success"]),int(v[right]["valid_success"])))
    for k,v in shared.items():
        step_groups[k[0]].append((v[left]["env_steps"],v[right]["env_steps"]))
    for task, pairs in sorted(step_groups.items()):
        ref, cand = (sum(p[i] for p in pairs) for i in (0,1))
        per_task[task] = {"n":len(pairs),"reference_steps":ref,"candidate_steps":cand,
                          "relative_step_reduction":1-cand/ref if ref else None}
    ratios = [v["relative_step_reduction"] for v in per_task.values() if v["relative_step_reduction"] is not None]
    out = {"reference":left,"candidate":right,"n":len(scenes),"candidate_gains":gains,"candidate_regressions":regressions,
           "paired_success_delta":(len(gains)-len(regressions))/len(scenes),
           "common_success_n":len(shared),"common_success_per_task_steps":per_task,
           "common_success_task_macro_relative_step_reduction":sum(ratios)/len(ratios) if ratios else None,
           "common_success_excluded_tasks":sorted(set(success_groups)-set(step_groups)),
           "common_success_costs":{a:totals([v[a] for v in shared.values()],PAIR_COSTS) for a in (left,right)}}
    if statistics:
        out.update({"exact_discordance_p":exact_discordance(len(gains),len(regressions)),
                    "success_task_macro_paired_bootstrap":paired_bootstrap(success_groups),
                    "shared_success_steps_task_macro_paired_bootstrap":paired_bootstrap(step_groups)})
    return out


def summarize(rows, arms=ARMS, *, statistics=True, primary_family=False):
    need(bool(rows), "empty comparison")
    need(len({r["source"] for r in rows}) == 1, "source cohorts must remain separate")
    scenes = defaultdict(dict)
    for r in rows:
        need(r["policy"] in arms and r["policy"] not in scenes[scene(r)], "unexpected/duplicate scene arm")
        scenes[scene(r)][r["policy"]] = r
    need(all(set(v)==set(arms) for v in scenes.values()), "incomplete paired scene")
    pairs = [pair_effect(scenes,l,r,statistics=statistics) for l,r in combinations(arms,2)]
    contrasts = []
    if primary_family:
        need(statistics and tuple(arms)==ARMS,"primary Holm family requires the five frozen arms")
        contrasts = [pair_effect(scenes,a,"fusion") for a in ("p0","speed","recover","simple")]
        for contrast,p in zip(contrasts,holm([c["exact_discordance_p"] for c in contrasts])):
            contrast["holm_four_contrasts_p"] = p
    common = [v for v in scenes.values() if all(v[a]["valid_success"] for a in arms)]
    return {"n_scenes":len(scenes),"arms":{a:arm_summary([v[a] for v in scenes.values()]) for a in arms},
            "pairs":pairs,"predeclared_four_contrasts":contrasts,
            "all_arms_common_success_n":len(common),
            "all_arms_common_success_costs":{a:totals([v[a] for v in common],PAIR_COSTS) for a in arms},
            "all_arms_common_success_scenes":[list(k) for k,v in scenes.items() if all(v[a]["valid_success"] for a in arms)]}


def load_verified(audit_path, root):
    report, manifest = read(audit_path), read(root / "manifest.json")
    need(report["schema"] in ("confirmation-audit-v1","confirmation-audit-v2") and report["stage"]=="confirmation", "confirmation audit required")
    disposition = report.get("disposition")
    entries, evidence = registry(ROOT/disposition["path"] if disposition else None, root, manifest)
    need(evidence == disposition, "disposition evidence differs")
    if entries:
        need(report["schema"]=="confirmation-audit-v2" and report["complete_artifacts"] and not report["complete_valid"],
             "classified infrastructure requires explicit non-clean artifact audit")
        need(report["audited"]==report["planned"]==1584 and report["valid"]+len(entries)==1584, "complete classified matrix required")
        need({r["id"] for r in report["infrastructure_faults"]}==set(entries), "disposition fault coverage")
    else:
        need(report["complete_valid"] and report["valid"]==report["planned"]==1584, "complete audited 1584-case matrix required")
    need(not report["errors"] and not report["missing"], "unresolved audit errors or missing attempts")
    need(report["manifest_sha256"]==manifest["sha256"], "manifest differs from audit")
    from repro.offline.identity import digest
    need(manifest["sha256"]==digest({k:v for k,v in manifest.items() if k!="sha256"}),"manifest identity")
    freeze_path=ROOT / manifest["freeze_path"]
    freeze=read(freeze_path)
    need(freeze["sha256"]==manifest["freeze_sha256"]==digest({k:v for k,v in freeze.items() if k!="sha256"}),"freeze identity")
    need(freeze["cases"]==manifest["cases"] and freeze["implementation"]==report["implementation"]==manifest["implementation"],"frozen matrix/runtime differs")
    for evidence in freeze["evidence"]:
        need(sha(ROOT / evidence["path"])==evidence["sha256"],"frozen analysis evidence changed")
    expected={c["id"]:c for c in freeze["cases"]}
    need(len(expected)==1584,"duplicate declared cases")
    seen, fingerprints, sources, rows = set(), {}, {}, []
    for original in report["episodes"]:
        row=dict(original)
        need(row["id"] in expected and row["id"] not in seen,"unexpected/duplicate audited row")
        seen.add(row["id"])
        need(all(row[k]==v for k,v in expected[row["id"]].items()),"audited case metadata differs")
        path=ROOT / row["result_path"]
        need(path.resolve()==(root / row["id"] / "result.json").resolve(),"result path differs")
        need(sha(path)==row["result_sha256"],"audited result changed")
        result=read(path)
        fault = validate_fault(entries[row["id"]],result,read(path.parent/"process.json")) if row["id"] in entries else None
        need(row.get("infrastructure_fault") == fault, "infrastructure classification differs")
        need(not result["accounting"]["provider_failed"] or fault is not None, "unclassified provider failure")
        for field in ("success","env_steps","path_m_total","protocol_error"):
            need(row[field]==result[field],"audited metric differs")
        need(row["valid_success"]==(result["success"] and not result["protocol_error"]),"valid success differs")
        fp={k:result[k] for k in ("initial_scene_sha256","initial_observation_sha256","initial_images","trajectory_sha256","scenario_sha256")}
        need(fingerprints.setdefault(scene(row),fp)==fp,"unpaired scene across policies/sources")
        key=(row["source"],row["task"])
        source={k:result[k] for k in ("source_bundle_sha256","source_policy_sha256")}
        need(sources.setdefault(key,source)==source,"source program drift")
        row.update({f:result["accounting"][f] for f in TOKEN_FIELDS})
        parts=usage_parts(result["accounting"]["model_records"])
        if "request_usage" in row:
            need(row["request_usage"]==parts,"audited request usage differs")
        row["request_usage"]=parts
        row.update({f:result[f] for f in ("startup_s","execution_s")})
        rows.append(row)
    need(seen==set(expected),"missing declared case")
    return rows,manifest,freeze_path


def compare(audit_path, root):
    rows,manifest,freeze_path=load_verified(audit_path,root)
    need(not any(r.get("infrastructure_fault") for r in rows if r["policy"] in ARMS), "primary factorial cannot contain infrastructure-censored rows")
    groups, details, native = {}, {}, {}
    for source in (0,1,2):
        factorial=[r for r in rows if r["source"]==source and r["policy"] in ARMS]
        for setting in ("normal","stress"):
            selected=[r for r in factorial if r["analysis_group"]==setting]
            key=f"source{source}/{setting}"
            groups[key]=summarize(selected,primary_family=True)
            for task in sorted({r["task"] for r in selected}):
                details[f"{key}/task/{task}"]=summarize([r for r in selected if r["task"]==task],statistics=False)
            for condition in sorted({r["condition"] for r in selected}):
                details[f"{key}/condition/{condition}"]=summarize([r for r in selected if r["condition"]==condition],statistics=False)
            for category in ("psm","ecm"):
                subset=[r for r in selected if (r["task"] in ECM)==(category=="ecm")]
                if subset:
                    details[f"{key}/{category}"]=summarize(subset,statistics=True)
            fused=[r for r in selected if r["policy"]=="fusion"]
            target={scene(r) for r in fused}
            # Native reference is one observed episode per scene, reused only in
            # comparison views. The unique all-attempt ledger below charges once.
            online=[{**r,"source":source} for r in rows if r["policy"]=="online" and scene(r) in target]
            native[key]=summarize(online+fused,arms=("online","fusion"))
    scheduled=[r for r in rows if r["source"]==0 and r["condition"]!="clean" and r["policy"] in ("fusion","hybrid","periodic","trigger","online")]
    ledger=ROOT / "results/efficiency-recovery-20261112/cost-inventory-preconfirmation-final.json"
    pre=read(ledger)
    need(pre["inventory_valid"] and pre["all_declared_cases_terminal"],"complete construction/screening ledger required")
    normal=native["source0/normal"]["arms"]
    saved=(normal["online"]["all_attempt_costs"]["total_tokens"]["reported_sum"]-normal["fusion"]["all_attempt_costs"]["total_tokens"]["reported_sum"])/normal["online"]["n"]
    known=pre["known_total_tokens_including_source_construction"]
    unknown=sum(v["tokens"]["total_tokens"]["unknown_records"] for v in pre["provider_summary"].values())
    deployment_unknown=normal["online"]["all_attempt_costs"]["total_tokens"]["unknown_episodes"]+normal["fusion"]["all_attempt_costs"]["total_tokens"]["unknown_episodes"]
    faults=[{"id":r["id"],**r["infrastructure_fault"]} for r in rows if r.get("infrastructure_fault")]
    return {"schema":"independent-confirmation-comparison-v1","complete":True,"unique_episodes":len(rows),
            "complete_clean_matrix":not faults,"infrastructure_faults":faults,
            "analysis_source_sha256":sha(Path(__file__)),"manifest_sha256":manifest["sha256"],
            "inputs":[{"path":p.resolve().relative_to(ROOT).as_posix(),"sha256":sha(p)} for p in (audit_path,root/"manifest.json",freeze_path,ledger)],
            "groups":groups,"descriptive_details":details,"native_reference_comparisons_exploratory":native,
            "scheduling_comparison_exploratory":summarize(scheduled,arms=("fusion","hybrid","periodic","trigger","online")),
            "unique_all_attempt_costs":totals(rows),"unique_native_episodes":sum(r["policy"]=="online" for r in rows),
            "screening_cost_amortization":{"known_tokens":known,"unknown_usage_records":unknown,
                "mean_online_minus_fusion_tokens_primary_normal":saved,
                "known_usage_deployments_equivalent":known/saved if saved>0 else None,
                "deployment_unknown_usage_episodes":deployment_unknown,
                "break_even_identified":saved>0 and unknown==0 and deployment_unknown==0,
                "scope":"All preconfirmation campaign research, failed candidates, parity and source construction; includes discarded methods. Known-usage token ratio, not a bound when either side has unknown usage; not dollars or a deployment-only construction cost."},
            "episodes":rows,"notes":[
                "Four Holm-adjusted fusion contrasts within each source/normal-or-stress setting; other pairwise and subgroup results are exploratory.",
                "Paired bootstrap resamples scenes within tasks, with equal task weighting; source cohorts are not pooled.",
                "Shared-success step analysis is conditional and retains its denominator; all-attempt costs retain failures.",
                "Native reference is shared across source comparison views and counted once in unique costs.",
                "Native/scheduling endpoints are observed service-inclusive outcomes. Classified provider faults remain explicit; unknown-endpoint sensitivity bounds do not identify policy capability under uninterrupted service.",
                "Concurrent times do not establish controlled latency speedups; unchanged ECM controls are separate.",
                "Per-episode timing medians and p90 are supplemental descriptive summaries over all attempts, including failures and interruptions; no timing hypothesis test is added.",
                "Unknown token usage is not zero. Cached/reasoning token fields are subsets of input/output."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("--audit",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=compare(args.audit,args.root)
    with args.out.open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(report,handle,indent=2)
    print(json.dumps({"unique_episodes":report["unique_episodes"],"groups":{k:{a:(v["successes"],v["n"]) for a,v in g["arms"].items()} for k,g in report["groups"].items()}}))


if __name__=="__main__":
    main()
