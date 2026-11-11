"""Render a complete verified confirmation comparison, with no favorable-case filtering."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.compare_confirmation import ARMS, COST_FIELDS, ECM, compare, pair_effect, scene

LABELS={"p0":"Original","speed":"Speed","recover":"Recovery","fusion":"Speed + recovery",
        "simple":"Speed + flags","online":"Native online","hybrid":"Local-first","periodic":"Periodic","trigger":"Flag-triggered"}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(report):
    if report.get("schema")!="independent-confirmation-comparison-v1" or not report.get("complete"):
        raise ValueError("complete confirmation comparison required")
    if report["unique_episodes"]!=1584 or len(report["episodes"])!=1584 or len({r["id"] for r in report["episodes"]})!=1584:
        raise ValueError("full unique confirmation matrix required")
    if report["unique_native_episodes"]!=136 or sum(r["policy"]=="online" for r in report["episodes"])!=136:
        raise ValueError("native reference must be counted exactly once")
    if report["analysis_source_sha256"]!=sha(ROOT/"scripts/compare_confirmation.py"):
        raise ValueError("comparison implementation differs")
    for item in report["inputs"]:
        path=(ROOT/item["path"]).resolve()
        if not path.is_relative_to(ROOT.resolve()) or sha(path)!=item["sha256"]:
            raise ValueError("comparison evidence changed")
    for source in (0,1,2):
        for setting in ("normal","stress"):
            group=report["groups"][f"source{source}/{setting}"]
            n=(100 if source==0 else 30) if setting=="normal" else 36
            if group["n_scenes"]!=n or set(group["arms"])!=set(ARMS) or any(a["n"]!=n for a in group["arms"].values()):
                raise ValueError("incomplete source/setting group")


def value(n,digits=2):
    return "not available" if n is None else f"{n:,.{digits}f}"


def cost(item,digits=0):
    text=value(item["reported_sum"],digits)
    return text+(f" + unknown in {item['unknown_episodes']} episodes" if item["unknown_episodes"] else "")


def interval(item,scale=1):
    if item["estimate"] is None:
        return "not estimable"
    return f"{item['estimate']*scale:+.2f} [{item['ci95'][0]*scale:+.2f}, {item['ci95'][1]*scale:+.2f}]"


def markdown(report,comparison_path):
    lines=["# Independent confirmation: complete paired results","",
        "All 1,584 declared episodes are included. Source cohorts remain separate; the 136 native online episodes are counted once.","",
        f"Machine-readable comparison: [{comparison_path.name}]({comparison_path.name}).", "",
        f"Complete clean matrix: {report['complete_clean_matrix']}. Classified provider faults: {len(report['infrastructure_faults'])}. Artifact completeness does not imply uninterrupted service.", "",
        "## Completion and all-attempt resources","",
        "Physical steps include failures in this table and are not a speed ranking. Concurrent elapsed/process times are resource measurements, not controlled latency gains.","",
        "| Source / setting | Policy | Success | Steps | State queries | Local retries | Calls | Tokens | Model wait (s) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for key,g in report["groups"].items():
        for arm,a in g["arms"].items():
            c=a["all_attempt_costs"]
            fields=[cost(c[f],2 if f=="model_wait_s" else 0) for f in ("env_steps","public_state_queries","local_retries","model_calls","total_tokens","model_wait_s")]
            lines.append(f"| {key} | {LABELS[arm]} | {a['successes']}/{a['n']} | "+" | ".join(fields)+" |")
    lines += ["","## Predeclared paired success contrasts","",
        "Candidate is speed + recovery. Differences and confidence intervals use equal task weights and paired scene bootstrap; gains/losses use all paired scenes. The four tests in each source/setting family use Holm adjustment. No equivalence claim follows from a nonsignificant difference.","",
        "| Source / setting | Reference | N | Gains | Losses | Macro difference, pp [95% CI] | Exact p | Holm p |",
        "|---|---|---:|---:|---:|---|---:|---:|"]
    for key,g in report["groups"].items():
        for c in g["predeclared_four_contrasts"]:
            lines.append(f"| {key} | {LABELS[c['reference']]} | {c['n']} | {len(c['candidate_gains'])} | {len(c['candidate_regressions'])} | "
                f"{interval(c['success_task_macro_paired_bootstrap'],100)} | {c['exact_discordance_p']:.4g} | {c['holm_four_contrasts_p']:.4g} |")
    lines += ["","## Paired motion efficiency on common successes","",
        "Each row uses only scenes where both named policies succeed; the complete success denominator is reported above. PSM normal subsets exclude unchanged camera tasks. Positive relative reduction means fewer steps; candidate-minus-reference step differences are negative for fewer steps. Confidence intervals are conditional on the shared-success subset.","",
        "| Source / setting | Reference | Shared successes | Reference / candidate steps | Macro step reduction | Macro step difference [95% CI] |",
        "|---|---|---:|---:|---:|---|"]
    for source in (0,1,2):
        for setting in ("normal","stress"):
            key=f"source{source}/{setting}/psm"
            scenes={}
            for r in report["episodes"]:
                if r["source"]==source and r["analysis_group"]==setting and r["task"] not in ECM and r["policy"] in ARMS:
                    scenes.setdefault(scene(r),{})[r["policy"]]=r
            # Use the same paired estimator for all four references, including
            # simple flags, with fusion consistently on the candidate side.
            for reference in ("p0","speed","recover","simple"):
                c=pair_effect(scenes,reference,"fusion")
                costs=c["common_success_costs"]
                ratio=c["common_success_task_macro_relative_step_reduction"]
                lines.append(f"| {key} | {LABELS[c['reference']]} | {c['common_success_n']} | "
                    f"{cost(costs[c['reference']]['env_steps'])} / {cost(costs['fusion']['env_steps'])} | "
                    f"{value(ratio*100 if ratio is not None else None)}% | {interval(c['shared_success_steps_task_macro_paired_bootstrap'])} |")
    lines += ["","The full JSON also retains all five-arm common-success subsets, path lengths, per-task reductions and excluded tasks. PSM subset contrasts are descriptive; the predeclared success-test families are reported above.","",
        "## Native online reference and scheduling","",
        "Native comparisons and schedule comparisons are exploratory and service-inclusive. Physical completion achieved before a provider fault is retained; an interrupted attempt without completion has an unknown policy endpoint. Its completion sensitivity bounds are not confidence intervals. The online reference uses native prompts/tools without cached-program observations. Its repeated appearance below does not represent repeated executions.","",
        "| Source / setting | Native observed completion | Combined success | Native faults / unknown endpoints | Native completion count bounds | Native / combined calls | Native / combined tokens |",
        "|---|---:|---:|---:|---:|---:|---:|"]
    for key,g in report["native_reference_comparisons_exploratory"].items():
        a,b=(g["arms"][p] for p in ("online","fusion"))
        lines.append(f"| {key} | {a['successes']}/{a['n']} | {b['successes']}/{b['n']} | "
            f"{a['infrastructure_faults']} / {a['unknown_policy_endpoints']} | {a['completion_sensitivity_count_bounds']} / {a['n']} | "
            f"{cost(a['all_attempt_costs']['model_calls'])} / {cost(b['all_attempt_costs']['model_calls'])} | "
            f"{cost(a['all_attempt_costs']['total_tokens'])} / {cost(b['all_attempt_costs']['total_tokens'])} |")
    lines += ["","| Schedule, source 0 stress | Observed completion | Calls | Replacements | Tokens | Invalid proposals | Provider faults / unknown endpoints |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for arm,a in report["scheduling_comparison_exploratory"]["arms"].items():
        c=a["all_attempt_costs"]
        replacement=sum(r["plan_replacements"] for r in report["episodes"] if r["source"]==0 and r["condition"]!="clean" and r["policy"]==arm)
        lines.append(f"| {LABELS[arm]} | {a['successes']}/{a['n']} | {cost(c['model_calls'])} | {replacement} | {cost(c['total_tokens'])} | {a['invalid_proposals']} | {a['infrastructure_faults']} / {a['unknown_policy_endpoints']} |")
    if report["infrastructure_faults"]:
        lines += ["", "### Retained infrastructure outcomes", ""]
        for fault in report["infrastructure_faults"]:
            lines.append(f"- `{fault['id']}`: HTTP {fault['http_status']}; observed backend success {fault['observed_backend_success']}; unknown policy endpoint {fault['unknown_policy_endpoint']}.")
    lines += ["", "## Observed per-episode time distributions", "",
              "Supplemental descriptive summaries include every attempt, including early failures and provider interruptions. Process wall time includes simulator startup and teardown; model wait is part of execution time. Concurrent scheduling and availability confound method comparisons, so these values are not controlled speedup estimates. The JSON retains startup/execution distributions and unknown-duration counts as well.", "",
              "| Setting | Policy | N | Process wall median / p90 (s) | Model wait median / p90 (s) |",
              "|---|---|---:|---:|---:|"]
    primary={**report["groups"]["source0/normal"]["arms"], "online":report["native_reference_comparisons_exploratory"]["source0/normal"]["arms"]["online"]}
    for setting,arms in (("source0/normal",primary),("source0/stress schedules",report["scheduling_comparison_exploratory"]["arms"])):
        for arm,a in arms.items():
            t=a["all_attempt_time_distributions"]
            lines.append(f"| {setting} | {LABELS[arm]} | {a['n']} | "
                f"{value(t['process_wall_s']['median'])} / {value(t['process_wall_s']['p90'])} | "
                f"{value(t['model_wait_s']['median'])} / {value(t['model_wait_s']['p90'])} |")
    lines += ["","## Unique confirmation cost and research amortization","",
              "| Resource | All 1,584 attempts |","|---|---:|"]
    for f in COST_FIELDS:
        lines.append(f"| {f} | {cost(report['unique_all_attempt_costs'][f],3 if f.endswith('_s') or f=='path_m_total' else 0)} |")
    a=report["screening_cost_amortization"]
    lines += ["",f"Preconfirmation research consumed {a['known_tokens']:,} known tokens, with {a['unknown_usage_records']} request(s) of unknown usage. "
        f"The known-usage primary-normal online-minus-combined difference is {value(a['mean_online_minus_fusion_tokens_primary_normal'])} tokens per attempted episode, with {a['deployment_unknown_usage_episodes']} deployment episode(s) of incomplete usage. "
        f"The known-usage ratio corresponds to {value(a['known_usage_deployments_equivalent'])} such deployments when savings are positive. "
        f"Break-even identified from complete usage: {a['break_even_identified']}. With unknown usage in numerator or denominator, this ratio is neither a proven lower nor upper bound; it includes discarded research and is not a dollar calculation.","",
        "Cached input and reasoning output are subsets of input/output tokens and must not be added again. See the final campaign ledger for all screening, confirmation, source construction and failed attempts.","",
        "## Complete task and condition breakdown","",
        "| Source / setting / subgroup | Original | Speed | Recovery | Combined | Simple flags |",
        "|---|---:|---:|---:|---:|---:|"]
    for key,g in report["descriptive_details"].items():
        if "/task/" in key or "/condition/" in key:
            lines.append("| "+key+" | "+" | ".join(f"{g['arms'][a]['successes']}/{g['arms'][a]['n']}" for a in ARMS)+" |")
    lines += ["","## Provenance","",f"Comparison SHA-256: `{sha(comparison_path)}`.","",
              "The comparison binds the frozen manifest, complete audit, construction ledger and analysis source. Raw result hashes and initial-condition fingerprints are checked before final analysis. All scenes used during development remain outside the independent matrix.",""]
    return "\n".join(lines)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("comparison",type=Path)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=read(args.comparison)
    validate(report)
    # Rendering must not accept a manually edited favorable summary.
    from paper.prepare_campaign import equivalent
    inputs=report["inputs"]
    recomputed=compare(ROOT/inputs[0]["path"],(ROOT/inputs[1]["path"]).parent)
    if not equivalent(report,recomputed):
        raise ValueError("comparison does not reconstruct from complete audit")
    with args.out.open("x",encoding="utf-8",newline="\n") as handle:
        handle.write(markdown(report,args.comparison))
    print(json.dumps({"unique_episodes":report["unique_episodes"],"report":str(args.out)}))


if __name__=="__main__":
    main()
