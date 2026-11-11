"""Generate final manuscript assets only from the complete confirmation analysis."""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from scripts.render_confirmation_report import LABELS, read, sha, validate
from scripts.compare_confirmation import ARMS, COST_FIELDS, ECM, compare, pair_effect, scene
from paper.prepare_campaign import equivalent


def amortization_text(accounting):
    """Describe the existing analysis estimand without turning missing usage into a bound."""
    known=accounting['known_tokens']
    saved=accounting['mean_online_minus_fusion_tokens_primary_normal']
    unknown=accounting['unknown_usage_records']
    deployment_unknown=accounting['deployment_unknown_usage_episodes']
    ratio=accounting['known_usage_deployments_equivalent']
    text=(f"Construction and screening consume {known:,} known tokens, including "
          "discarded candidates, consistency gates, and source-program construction. "
          "On the source-zero normal scenes, the native-online minus combined "
          f"difference averages {saved:,.1f} known tokens per attempted episode. ")
    if ratio is None:
        text+="The observed token difference supplies no positive saving from which to calculate a deployment-equivalent ratio. "
    else:
        text+=(f"Dividing the known research cost by this difference gives {ratio:,.1f} "
               "attempted deployments under this scene mix. ")
    text+=(f"The construction/screening numerator has {unknown} request(s) with unknown usage; "
           f"the deployment comparison has {deployment_unknown} episode(s) with incomplete usage. ")
    if accounting['break_even_identified']:
        text+="With complete usage and a positive saving, this identifies a token-accounting break-even under the measured scene mix. "
    elif ratio is not None:
        text+="This known-usage ratio is illustrative: missing usage prevents identification of the actual break-even, and the ratio is neither a proven lower nor upper bound. "
    text+=("The numerator includes the whole research screen rather than only the selected controller's construction. "
           "This is token accounting over attempted deployments, not monetary cost or a count of successful deployments.\n")
    return text


def tables(report,out):
    rows=[]
    for source in (0,1,2):
        for setting in ("normal","stress"):
            key=f"source{source}/{setting}"
            g=report["groups"][key]
            native=report["native_reference_comparisons_exploratory"][key]["arms"]["online"]
            rows.append(f"{source} & {setting.title()} & "+" & ".join(f"{g['arms'][a]['successes']}/{g['arms'][a]['n']}" for a in ARMS)+
                        f" & {native['successes']}/{native['n']}"+r" \\")
    (out/"success_rows.tex").write_text("\n".join(rows)+"\n",encoding="utf-8")
    contrasts=[]
    for source in (0,1,2):
        for setting in ("normal","stress"):
            for c in report["groups"][f"source{source}/{setting}"]["predeclared_four_contrasts"]:
                boot=c["success_task_macro_paired_bootstrap"]
                contrasts.append(f"{source}/{setting} & {LABELS[c['reference']]} & "
                    f"{len(c['candidate_gains'])}/{len(c['candidate_regressions'])} & {boot['estimate']*100:+.1f} & "
                    f"[{boot['ci95'][0]*100:+.1f}, {boot['ci95'][1]*100:+.1f}] & {c['holm_four_contrasts_p']:.3g}"+r" \\")
    (out/"contrast_rows.tex").write_text("\n".join(contrasts)+"\n",encoding="utf-8")
    tasks=[]
    for key,g in report["descriptive_details"].items():
        if "/task/" in key:
            source,setting,_,task=key.split("/")
            tasks.append(f"{source[-1]}/{setting} & {task} & "+" & ".join(f"{g['arms'][a]['successes']}/{g['arms'][a]['n']}" for a in ARMS)+r" \\")
    (out/"task_rows.tex").write_text("\n".join(tasks)+"\n",encoding="utf-8")
    for source in (0,1,2):
        (out/f"task_rows_s{source}.tex").write_text("\n".join(r for r in tasks if r.startswith(f"{source}/"))+"\n",encoding="utf-8")
    motion=[]
    for source in (0,1,2):
        for setting in ("normal","stress"):
            scenes={}
            for r in report["episodes"]:
                if r["source"]==source and r["analysis_group"]==setting and r["task"] not in ECM and r["policy"] in ARMS:
                    scenes.setdefault(scene(r),{})[r["policy"]]=r
            for reference in ("p0","speed","recover","simple"):
                c=pair_effect(scenes,reference,"fusion")
                a=c["common_success_costs"][reference]["env_steps"]["reported_sum"]
                b=c["common_success_costs"]["fusion"]["env_steps"]["reported_sum"]
                reduction=c["common_success_task_macro_relative_step_reduction"]
                boot=c["shared_success_steps_task_macro_paired_bootstrap"]
                ci="--" if boot["estimate"] is None else f"{boot['estimate']:+.2f} [{boot['ci95'][0]:+.2f}, {boot['ci95'][1]:+.2f}]"
                ratio="--" if reduction is None else f"{100*reduction:.2f}"
                motion.append(f"{source}/{setting} & {LABELS[reference]} & {c['common_success_n']} & {a}/{b} & {ratio} & {ci}"+r" \\")
    (out/"motion_rows.tex").write_text("\n".join(motion)+"\n",encoding="utf-8")
    native=[]
    for key,g in report["native_reference_comparisons_exploratory"].items():
        a=g["arms"]["online"]
        lo,hi=a["completion_sensitivity_count_bounds"]
        tokens=a["all_attempt_costs"]["total_tokens"]
        marker=r"$^{\dagger}$" if tokens["unknown_episodes"] else ""
        native.append(f"{key.replace('source','')} & {a['successes']}/{a['n']} & {a['infrastructure_faults']}/{a['unknown_policy_endpoints']} & "
                      f"{lo}--{hi} & {a['all_attempt_costs']['model_calls']['reported_sum']} & {tokens['reported_sum']:,}{marker}"+r" \\")
    (out/"native_rows.tex").write_text("\n".join(native)+"\n",encoding="utf-8")
    scheduling=[]
    for arm,a in report["scheduling_comparison_exploratory"]["arms"].items():
        c=a["all_attempt_costs"]
        marker=r"$^{\dagger}$" if c["total_tokens"]["unknown_episodes"] else ""
        replacements=sum(r["plan_replacements"] for r in report["episodes"] if r["source"]==0 and r["condition"]!="clean" and r["policy"]==arm)
        scheduling.append(f"{LABELS[arm]} & {a['successes']}/{a['n']} & {c['model_calls']['reported_sum']} & {replacements} & "
                          f"{c['total_tokens']['reported_sum']:,}{marker} & {a['invalid_proposals']} & {a['infrastructure_faults']}"+r" \\")
    (out/"scheduling_rows.tex").write_text("\n".join(scheduling)+"\n",encoding="utf-8")
    costs=[]
    for field in COST_FIELDS:
        c=report["unique_all_attempt_costs"][field]
        label=field.replace('_',r'\_')
        value=f"{c['reported_sum']:,.3f}" if field.endswith('_s') or field=='path_m_total' else f"{c['reported_sum']:,}"
        costs.append(f"\\texttt{{{label}}} & {value} & {c['unknown_episodes']}"+r" \\")
    (out/"cost_rows.tex").write_text("\n".join(costs)+"\n",encoding="utf-8")
    timings=[]
    primary={**report["groups"]["source0/normal"]["arms"], "online":report["native_reference_comparisons_exploratory"]["source0/normal"]["arms"]["online"]}
    for setting,arms in (("Normal",primary),("Stress",report["scheduling_comparison_exploratory"]["arms"])):
        for arm,a in arms.items():
            t=a["all_attempt_time_distributions"]
            values=[t[f][stat] for f in ("process_wall_s","model_wait_s") for stat in ("median","p90")]
            timings.append(f"{setting} & {LABELS[arm]} & {a['n']} & "+" & ".join("--" if v is None else f"{v:.2f}" for v in values)+r" \\")
    (out/"timing_rows.tex").write_text("\n".join(timings)+"\n",encoding="utf-8")
    group=report["groups"]["source0/normal"]["arms"]
    online=report["native_reference_comparisons_exploratory"]["source0/normal"]["arms"]["online"]
    macros={"ConfirmOriginalSuccess":group["p0"]["successes"],"ConfirmFusionSuccess":group["fusion"]["successes"],
            "ConfirmRecoverySuccess":group["recover"]["successes"],"ConfirmSimpleSuccess":group["simple"]["successes"],
            "ConfirmNativeSuccess":online["successes"],"ConfirmNativeTokens":online["all_attempt_costs"]["total_tokens"]["reported_sum"],
            "ConfirmNativeCalls":online["all_attempt_costs"]["model_calls"]["reported_sum"]}
    (out/"numbers.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v:,}}}\n" for k,v in macros.items()),encoding="utf-8")
    faults=report.get("infrastructure_faults",[])
    notes=(f"The original matrix retains {len(faults)} classified provider faults. Native and scheduling scores are observed service-inclusive completion; "
           "physical success before a service fault is retained. Uncompleted interrupted attempts have unknown counterfactual policy endpoints. "
           "Reported tokens include known request usage within interrupted episodes and exclude unknown amounts; they are lower bounds. "
           "The five offline factorial arms and their predeclared contrasts are unaffected.\n") if faults else "No classified provider faults occur in this matrix.\n"
    (out/"infrastructure_notes.tex").write_text(notes,encoding="utf-8")
    (out/"amortization_notes.tex").write_text(amortization_text(report['screening_cost_amortization']),encoding="utf-8")


def figures(report,out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,"axes.spines.top":False,"axes.spines.right":False,
                         "svg.fonttype":"none","svg.hashsalt":"pyrua-surrol-confirmation-v1"})
    def save(fig,name):
        for ext in ("png","svg"):
            fig.savefig(out/f"{name}.{ext}",dpi=230,metadata={"Date":None} if ext=="svg" else None)
        plt.close(fig)
    fig,ax=plt.subplots(figsize=(7.1,3.3),layout="constrained")
    columns=[(s,c) for c in ("normal","stress") for s in (0,1,2)]
    values=np.zeros((5,6))
    for col,(source,condition) in enumerate(columns):
        for row,arm in enumerate(ARMS):
            r=report["groups"][f"source{source}/{condition}"]["arms"][arm]
            values[row,col]=r["successes"]/r["n"]
    im=ax.imshow(values,vmin=0,vmax=1,cmap="Blues",aspect="auto")
    for col,(source,condition) in enumerate(columns):
        for row,arm in enumerate(ARMS):
            r=report["groups"][f"source{source}/{condition}"]["arms"][arm]
            ax.text(col,row,f"{r['successes']}/{r['n']}",ha="center",va="center",color="white" if values[row,col]>.65 else "black",fontsize=8)
    ax.set_xticks(range(6),[f"Source {s}\n{c.title()}" for s,c in columns]); ax.set_yticks(range(5),[LABELS[a] for a in ARMS])
    ax.axvline(2.5,color="white",lw=2); ax.tick_params(length=0)
    ax.set_title("Independent confirmation: all declared factorial cases",fontsize=10)
    fig.colorbar(im,ax=ax,label="Success fraction",shrink=.85)
    save(fig,"success")
    colors=("#156B8A","#D78324","#7357A6")
    fig,axes=plt.subplots(1,2,figsize=(7.1,4.6),layout="constrained")
    for ax,setting in zip(axes,("normal","stress")):
        labels=[]
        for source in (0,1,2):
            for c in report["groups"][f"source{source}/{setting}"]["predeclared_four_contrasts"]:
                b=c["success_task_macro_paired_bootstrap"]
                y=len(labels); labels.append(f"S{source} / {LABELS[c['reference']]}")
                lo,hi=np.asarray(b["ci95"])*100
                ax.hlines(y,lo,hi,color=colors[source],lw=1.4)
                ax.plot(b["estimate"]*100,y,"o",ms=4,color=colors[source])
        ax.axvline(0,color="#999999",ls="--",lw=.8)
        ax.set_yticks(range(len(labels)),labels,fontsize=7); ax.invert_yaxis()
        ax.set_xlabel("Combined minus reference (pp)"); ax.set_title(setting.title(),fontsize=10)
        ax.grid(axis="x",alpha=.2)
    fig.suptitle("Paired task-macro success differences with 95% bootstrap intervals",fontsize=10)
    save(fig,"paired_effects")
    fig,axes=plt.subplots(1,2,figsize=(7.1,3.3),layout="constrained")
    schedules=report["scheduling_comparison_exploratory"]["arms"]
    methods=("fusion","hybrid","periodic","trigger","online")
    x=np.arange(len(methods))
    scores=[schedules[m]["successes"] for m in methods]
    tokens=[schedules[m]["all_attempt_costs"]["total_tokens"]["reported_sum"]/1000 for m in methods]
    axes[0].bar(x,scores,color=colors[0]); axes[0].set_ylim(0,40); axes[0].set_ylabel("Observed completions / 36")
    axes[1].bar(x,tokens,color=colors[1]); axes[1].set_ylabel("Reported online tokens (thousands)")
    for i,n in enumerate(scores):
        axes[0].text(i,n+.5,str(n),ha="center",fontsize=8)
    for i,n in enumerate(tokens):
        axes[1].annotate(f"{n:.1f}",(i,n),xytext=(0,3),textcoords="offset points",ha="center",fontsize=7)
    axes[1].margins(y=.15)
    for ax in axes:
        ax.set_xticks(x,["Combined","Local-first","Periodic","Triggered","Native"],rotation=30,ha="right",fontsize=7)
    fig.suptitle("Independent stress: service-inclusive outcomes and reported inference cost",fontsize=10)
    if report.get("infrastructure_faults"):
        for i,m in enumerate(methods):
            a=schedules[m]
            if a["unknown_policy_endpoints"]:
                axes[0].vlines(i,a["successes"],a["successes"]+a["unknown_policy_endpoints"],color="#A22828",lw=2)
        axes[0].set_title("Red extension: unknown endpoint bound",fontsize=8)
        axes[1].set_title("Incomplete usage shown as a lower bound",fontsize=8)
    save(fig,"scheduling")
    for path in out.glob("*.svg"):
        path.write_text("\n".join(line.rstrip() for line in path.read_text(encoding="utf-8").splitlines())+"\n",encoding="utf-8")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("comparison",type=Path)
    p.add_argument("--out",type=Path,default=HERE/"confirmation")
    args=p.parse_args()
    report=read(args.comparison)
    validate(report)
    inputs=report["inputs"]
    if not equivalent(report,compare(ROOT/inputs[0]["path"],(ROOT/inputs[1]["path"]).parent)):
        raise ValueError("final comparison failed reconstruction")
    args.out.mkdir(parents=True,exist_ok=True)
    tables(report,args.out)
    figures(report,args.out)
    evidence={"schema":"confirmation-paper-evidence-v1","comparison_path":args.comparison.resolve().relative_to(ROOT).as_posix(),
        "comparison_sha256":sha(args.comparison),"generator_sha256":sha(Path(__file__)),"unique_episodes":1584,
        "artifacts":{p.name:sha(p) for p in sorted(args.out.iterdir()) if p.suffix in (".tex",".png",".svg")},
        "new_model_calls":0,"new_simulator_runs":0}
    (args.out/"evidence.json").write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"unique_episodes":1584,"artifacts":len(evidence["artifacts"])}))


if __name__=="__main__":
    main()
