"""Prepare complete development-screen tables and figures without new experiments.

This script deliberately does not read the in-progress confirmation directory.
Its outputs are a manuscript component, not independent confirmation results.
"""
import argparse
from collections import defaultdict
import hashlib
import json
import math
import platform
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
BASE=ROOT/"results/efficiency-recovery-20261112"
OUT=HERE/"campaign"
ARMS=("p0","speed","recover","fusion","simple")
LABELS={"p0":"Original","speed":"Speed","recover":"Recovery","fusion":"Speed + recovery","simple":"Speed + flags"}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def need(value,message):
    if not value:
        raise ValueError(message)


def equivalent(left,right,key=""):
    """Exact identities/counts; tolerate last-bit floating sums across Python versions."""
    if type(left) is not type(right):
        return False
    if isinstance(left,dict):
        return left.keys()==right.keys() and all(equivalent(v,right[k],k) for k,v in left.items())
    if isinstance(left,list):
        return len(left)==len(right) and all(equivalent(a,b,key) for a,b in zip(left,right))
    if isinstance(left,float):
        return math.isclose(left,right,rel_tol=1e-12,abs_tol=1e-12)
    if isinstance(left,str) and key in ("audit","root"):
        return left.replace("\\","/")==right.replace("\\","/")
    return left==right


def collect():
    names=("parameters-paired","generated-paired","feedback-paired","block-length-comparison",
           "guarded-paired-final","joint-factorial-paired","allocation-replay","counterfactual-stress-audit",
           "library-runtime-paired-final","scheduled-budget-curves","deployment-development-paired-final",
           "generation-final-audit","feedback-generation-checkpoint02","cost-inventory-preconfirmation-final")
    reports={n:read(BASE/(n+".json")) for n in names}
    # Reconstruct the three principal comparisons from their audited result files,
    # including fingerprints and exact expected scene coverage. This touches no
    # simulator or provider and cannot use independent outcomes to select a model.
    from scripts.compare_deployment_development import compare as deployment
    from scripts.compare_library_runtime import compare as library
    from scripts.compare_scheduled_budgets import compare as budget
    for name,func in (("deployment-development-paired-final",deployment),
                      ("library-runtime-paired-final",library),("scheduled-budget-curves",budget)):
        need(equivalent(reports[name],func()),"published comparison no longer reproduces: "+name)
    for name in ("counterfactual-stress-audit","generation-final-audit","feedback-generation-checkpoint02"):
        r=reports[name]
        need(r["complete_valid"] and not r["errors"] and not r["pending"],"incomplete audited source: "+name)
    need(reports["cost-inventory-preconfirmation-final"]["inventory_valid"],"invalid construction ledger")
    need(len(reports["parameters-paired"]["groups"])==2,"two parameter candidates required")
    need(len(reports["generated-paired"]["groups"])==8,"all eight synthesis groups required")
    need(len(reports["feedback-paired"]["groups"])==7,"seven retained valid feedback candidates required")
    need(len(reports["block-length-comparison"]["summary"])==9,"full 3x3 block screen required")
    need(len(reports["guarded-paired-final"]["summary"])==12,"all twelve guarded configurations required")
    need(len(reports["joint-factorial-paired"]["summary"])==4,"all code/parameter combinations required")
    need(len(reports["allocation-replay"]["results"])==219,"full allocation replay required")
    return reports,{str((BASE/(n+".json")).relative_to(ROOT)).replace("\\","/"):sha(BASE/(n+".json")) for n in names}


def supplementary_rows(reports):
    """Keep every screened configuration; allocation repeats are not new scenes."""
    tables={}
    def emit(name,rows):
        tables[name]="\n".join(" & ".join(str(v).replace("_",r"\_") for v in row)+r" \\" for row in rows)+"\n"
    emit("block_rows.tex",[(r["method"],r["blocks"],f"{r['successes']}/{r['n']}",
        r["local_retries"],r["public_state_queries"],r["dispatches"],r["all_case_steps"])
        for r in reports["block-length-comparison"]["summary"]])
    emit("guarded_rows.tex",[(r["policy"],r["blocks"],f"{r['successes']}/{r['n']}",
        f"{len(r['fixed'])}/{len(r['regressed'])}",r["local_retries"],r["public_state_queries"],
        f"{r['baseline_steps_paired']}/{r['candidate_steps_paired']}")
        for r in reports["guarded-paired-final"]["summary"]])
    emit("joint_rows.tex",[(r["factor"],r["generation_replicate"],arm,
        f"{r['arms'][arm]['successes']}/{r['n']}",r["common_successes_all_four"],
        r["arms"][arm]["common_success_steps"],f"{r['arms'][arm]['common_success_path_m']:.3f}")
        for r in reports["joint-factorial-paired"]["summary"] for arm in ("p0","parameters","code","joint")])
    allocation=defaultdict(list)
    for r in reports["allocation-replay"]["results"]:
        allocation[(r["method"],r.get("budget_cap"))].append(r)
    def interval(values):
        lo,hi=min(values),max(values)
        return str(lo) if lo==hi else f"{lo}--{hi}"
    emit("allocation_rows.tex",[(method,cap if cap is not None else "--",len(rows),
        interval([r["queries"] for r in rows]),interval([r["probe_successes"] for r in rows]),
        interval([r["probe_n"] for r in rows]))
        for (method,cap),rows in sorted(allocation.items())])
    counter=reports["counterfactual-stress-audit"]
    rows=[]
    for summary in counter["summary"]:
        runs=[r for r in counter["episodes"] if r["variant"]==summary["variant"]]
        need(len(runs)==summary["n"] and sum(r["success"] for r in runs)==summary["successes"],
             "counterfactual summary differs from retained episodes")
        rows.append((summary["variant"],f"{summary['successes']}/{summary['n']}",
                     sum(r["prefix_steps"] for r in runs),sum(r["intervention_steps"] for r in runs),
                     sum(r["env_steps"] for r in runs)))
    need(sum(r["env_steps"] for r in counter["episodes"])==counter["total_environment_steps"],"counterfactual total")
    need(sum(r["prefix_steps"] for r in counter["episodes"])==counter["total_replayed_prefix_steps"],"counterfactual prefix total")
    emit("counterfactual_rows.tex",rows)
    return tables


def tex_rows(reports):
    dep=reports["deployment-development-paired-final"]
    normal=[dep["groups"][f"source{s}/normal_psm"] for s in (0,1,2)]
    shared_n=sum(g["all_arms_common_success_n"] for g in normal)
    normal_before=sum(g["all_arms_common_success_costs"]["p0"]["env_steps"] for g in normal)
    normal_after=sum(g["all_arms_common_success_costs"]["fusion"]["env_steps"] for g in normal)
    stress=[next(p for p in dep["groups"][f"source{s}/stress"]["pairs"] if p["left"]=="recover" and p["right"]=="fusion") for s in (1,2)]
    stress_n=sum(p["common_success_n"] for p in stress)
    stress_before=sum(p["common_success_costs"]["recover"]["env_steps"] for p in stress)
    stress_after=sum(p["common_success_costs"]["fusion"]["env_steps"] for p in stress)
    values={"DevNormalCommon":shared_n,"DevNormalOriginalSteps":normal_before,"DevNormalFusionSteps":normal_after,
            "DevNormalReduction":f"{100*(1-normal_after/normal_before):.2f}","DevStressCommon":stress_n,
            "DevStressRecoverySteps":stress_before,"DevStressFusionSteps":stress_after,
            "DevStressReduction":f"{100*(1-stress_after/stress_before):.2f}"}
    (OUT/"numbers.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k,v in values.items()),encoding="utf-8")
    lines=[]
    for source,setting in ((0,"normal_all"),(1,"normal_all"),(2,"normal_all"),(1,"stress"),(2,"stress")):
        group=dep["groups"][f"source{source}/{setting}"]
        arms={r["policy"]:r for r in group["arms"]}
        lines.append(f"{source} & {'Normal' if setting=='normal_all' else 'Stress'} & "+
                     " & ".join(f"{arms[a]['successes']}/{arms[a]['n']}" for a in ARMS)+r" \\")
    (OUT/"deployment_rows.tex").write_text("\n".join(lines)+"\n",encoding="utf-8")
    synthesis=[]
    for key in ("parameters-paired","generated-paired","feedback-paired"):
        for r in reports[key]["groups"]:
            method=r["method"].replace("_",r"\_")
            synthesis.append(f"{method} & {r['replicate']} & {r['candidate_successes']}/{r['n']} & "
                f"{len(r['fixed_failures'])}/{len(r['regressions'])} & {r['common_success_pairs']} & "
                f"{r['baseline_steps_paired']}/{r['candidate_steps_paired']}"+r" \\")
    (OUT/"synthesis_rows.tex").write_text("\n".join(synthesis)+"\n",encoding="utf-8")
    banks={r["bank"]:r for r in reports["library-runtime-paired-final"]["bank_construction_once"]}
    helper=[]
    for arm,label in (("handwritten","Handwritten"),("library_r0","Library 0"),("library_r1","Library 1"),
                      ("fresh","Fresh, initial interface"),("fresh_explicit_contract","Fresh, explicit interface")):
        rows=[r for r in reports["library-runtime-paired-final"]["summary"] if r["arm"]==arm]
        vals={f:sum(r[f] for r in rows) for f in ("successes","n","model_calls","total_tokens","invalid_helpers")}
        helper.append(f"{label} & {vals['successes']}/{vals['n']} & {vals['invalid_helpers']} & "
                      f"{vals['model_calls']} & {vals['total_tokens']:,} & {banks.get(arm,{}).get('total_tokens',0):,}"+r" \\")
    (OUT/"helper_rows.tex").write_text("\n".join(helper)+"\n",encoding="utf-8")
    budget=[]
    for r in reports["scheduled-budget-curves"]["summary"]:
        method=r["method"].replace("_",r"\_")
        budget.append(f"{method} & {r['call_cap']} & {r['successes']}/{r['n']} & "
                      f"{r['model_calls']} & {r['invalid_proposals']} & {r['total_tokens']:,}"+r" \\")
    (OUT/"budget_rows.tex").write_text("\n".join(budget)+"\n",encoding="utf-8")
    for name,content in supplementary_rows(reports).items():
        (OUT/name).write_text(content,encoding="utf-8")


def figures(reports):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,"axes.spines.top":False,"axes.spines.right":False,
                         "svg.fonttype":"none","svg.hashsalt":"pyrua-surrol-development-v1"})
    blue,orange,green,purple,gray="#156B8A","#D78324","#387953","#7357A6","#7D8790"
    columns=((0,"normal_all"),(1,"normal_all"),(2,"normal_all"),(1,"stress"),(2,"stress"))
    groups=reports["deployment-development-paired-final"]["groups"]
    matrix=np.zeros((5,5)); labels={}
    for col,(source,setting) in enumerate(columns):
        for row,arm in enumerate(ARMS):
            r=next(r for r in groups[f"source{source}/{setting}"]["arms"] if r["policy"]==arm)
            matrix[row,col]=r["successes"]/r["n"]
            labels[row,col]=f"{r['successes']}/{r['n']}"
    fig,ax=plt.subplots(figsize=(7.1,3.2),layout="constrained")
    im=ax.imshow(matrix,vmin=0,vmax=1,cmap="Blues",aspect="auto")
    for (row,col),label in labels.items():
        ax.text(col,row,label,ha="center",va="center",color="white" if matrix[row,col]>.65 else "black")
    ax.set_xticks(range(5),["Source 0\nNormal","Source 1\nNormal","Source 2\nNormal","Source 1\nStress","Source 2\nStress"])
    ax.set_yticks(range(5),[LABELS[a] for a in ARMS]); ax.tick_params(length=0)
    ax.axvline(2.5,color="white",lw=2)
    ax.set_title("Development screen: 240 paired executions",fontsize=11)
    fig.colorbar(im,ax=ax,label="Success fraction",shrink=.85)
    for ext in ("png","svg"):
        fig.savefig(OUT/f"deployment.{ext}",dpi=220,metadata={"Date":None} if ext=="svg" else None)
    plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(7.1,3.4),layout="constrained")
    for method,label,color,marker in (("periodic","Periodic",blue,"o"),("trigger_flags","Flag-triggered",orange,"s"),
                                      ("hybrid_contract","Local-first",green,"^"),("online","Online (development)",purple,"D")):
        rows=sorted((r for r in reports["scheduled-budget-curves"]["summary"] if r["method"]==method),key=lambda r:r["call_cap"])
        for ax,field in zip(axes,("successes","model_calls")):
            ax.plot([r["call_cap"] for r in rows],[r[field] for r in rows],marker=marker,color=color,label=label)
            ax.set_xticks([1,2,4]); ax.set_xlabel("Per-episode model-call cap")
    axes[0].axhline(6,ls="--",color=gray,lw=1,label="Local-only: 6/6, zero calls")
    axes[0].set_ylim(-.3,6.8); axes[0].set_yticks(range(7)); axes[0].set_ylabel("Successes / 6")
    axes[1].set_ylim(-1,25); axes[1].set_ylabel("Actual calls across six episodes")
    axes[0].legend(frameon=False,fontsize=6.5,loc="lower right")
    fig.suptitle("Development scheduling: realized calls differ from budget caps",fontsize=10)
    for ext in ("png","svg"):
        fig.savefig(OUT/f"scheduling.{ext}",dpi=220,metadata={"Date":None} if ext=="svg" else None)
    plt.close(fig)
    arms=("handwritten","library_r0","library_r1","fresh","fresh_explicit_contract")
    names=("Handwritten","Library 0","Library 1","Fresh: initial interface","Fresh: explicit interface")
    summaries=reports["library-runtime-paired-final"]["summary"]
    scores=[sum(r["successes"] for r in summaries if r["arm"]==a) for a in arms]
    tokens=[sum(r["total_tokens"] for r in summaries if r["arm"]==a)/1000 for a in arms]
    bank={r["bank"]:r["total_tokens"]/1000 for r in reports["library-runtime-paired-final"]["bank_construction_once"]}
    construction=[bank.get(a,0) for a in arms]
    fig,axes=plt.subplots(1,2,figsize=(7.1,3.2),layout="constrained",sharey=True)
    y=np.arange(5)
    axes[0].barh(y,scores,color=[green,blue,blue,gray,orange],height=.6)
    for i,n in enumerate(scores):
        axes[0].text(n+.3,i,f"{n}/18",va="center",fontsize=8)
    axes[0].set_xlim(0,22); axes[0].set_yticks(y,names); axes[0].invert_yaxis(); axes[0].set_xlabel("Successful deployments")
    axes[1].barh(y,tokens,color=orange,height=.6,label="Online generation")
    axes[1].barh(y,construction,left=tokens,color=blue,height=.6,label="Bank construction (once)")
    axes[1].set_xlabel("Reported tokens (thousands)"); axes[1].set_xlim(0,200)
    for i,(a,b) in enumerate(zip(tokens,construction)):
        axes[1].text(a+b+2,i,f"{a+b:.1f}",va="center",fontsize=8)
    axes[1].legend(frameon=False,fontsize=7,loc="upper right")
    fig.suptitle("Recovery deployment: interface specification matters",fontsize=10)
    for ext in ("png","svg"):
        fig.savefig(OUT/f"helpers.{ext}",dpi=220,metadata={"Date":None} if ext=="svg" else None)
    plt.close(fig)
    for path in OUT.glob("*.svg"):
        path.write_text("\n".join(line.rstrip() for line in path.read_text(encoding="utf-8").splitlines())+"\n",encoding="utf-8")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tables-only",action="store_true")
    args=p.parse_args()
    reports,sources=collect()
    OUT.mkdir(exist_ok=True)
    tex_rows(reports)
    if not args.tables_only:
        figures(reports)
    evidence={"schema":"campaign-paper-development-evidence-v1","split":"development only",
              "generator_sha256":sha(Path(__file__)),"sources":sources,
              "derived_tables":{p.name:sha(p) for p in sorted(OUT.glob("*_rows.tex"))},"number_macros_sha256":sha(OUT/"numbers.tex"),
              "figure_files":{p.name:sha(p) for p in sorted(OUT.iterdir()) if p.suffix in (".png",".svg")} if not args.tables_only else {},
              "python_version":platform.python_version(),
              "new_simulator_runs":0,"new_model_calls":0,
              "notes":["All source cohorts and generation replicates are retained; no best-per-test-scene selection.",
                       "Reconstruction requires exact counts and hashes; floating aggregates tolerate 1e-12 cross-version rounding and audit/root paths normalize OS separators.",
                       "Initial fresh-helper prompt omits checker detail; explicit-interface control is separately retained.",
                       "Development online has extra public observations and is distinct from the frozen native confirmation reference.",
                       "Allocation results replay existing outcomes rather than introduce new physical experiments."]}
    (OUT/"evidence.json").write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"sources":len(sources),"table_files":len(evidence["derived_tables"]),"figures":0 if args.tables_only else 3}))


if __name__=="__main__":
    main()
