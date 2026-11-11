"""Render post-hoc illustrative traces from hash-verified confirmation records.

This does not estimate aggregate effects or modify the frozen experiment.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.describe_confirmation_failures import observations

ARMS=("p0","speed","recover","fusion","simple")
LABELS=("Original","Speed","Recovery","Combined","Simple flags")
CASES=(("GauzeRetrieve","clean"),("PegTransfer","attenuation_long"),
       ("BiPegTransfer","attenuation_strong"))


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def need(value,message):
    if not value:
        raise ValueError(message)


def intervals(trace,total):
    cursor=0
    segments=[]
    for event in trace:
        start=event["before"][0]["step"]
        end=event["after"][0]["step"]
        need(start==cursor and start<=end<=total,"trace has a gap, overlap or invalid endpoint")
        if end>start:
            kind="motion" if event["name"] in ("move_to","move_to_both") else "gripper" if event["name"]=="set_gripper" else "other"
            segments.append({"primitive":event["name"],"kind":kind,"start":start,"end":end})
        cursor=end
    need(cursor==total,"trace does not cover all physical steps")
    return segments


def collect(audit_path):
    audit=read(audit_path)
    need(audit["schema"] in ("confirmation-audit-v1","confirmation-audit-v2") and
         audit["stage"]=="confirmation" and not audit["errors"],"error-free confirmation audit required")
    indexed={r["id"]:r for r in audit["episodes"]}
    need(len(indexed)==len(audit["episodes"]),"duplicate audited records")
    cases=[]
    for task,condition in CASES:
        arms=[]
        for arm in ARMS:
            identifier=f"{task}_r0_s1000_{condition}_{arm}"
            need(identifier in indexed,"missing paired case: "+identifier)
            row=indexed[identifier]
            result_path=ROOT/row["result_path"]
            need(sha(result_path)==row["result_sha256"],"result changed after audit")
            result=read(result_path)
            need((result["task"],result["seed"],result["source_seed"],result["condition"],result["policy"])==
                 (task,1000,0,condition,arm),"selected case identity differs")
            names=("public_trace.json","final_state.json","arbitration/decisions.jsonl","tool_turns.json")
            for name in names:
                need(sha(result_path.parent/name)==result["evidence_sha256"][name],"trace artifact changed: "+name)
            trace=read(result_path.parent/names[0])
            states=read(result_path.parent/names[1])
            decisions=[json.loads(line) for line in (result_path.parent/names[2]).read_text(encoding="utf-8").splitlines()]
            need(result["success"]==row["valid_success"] and result["env_steps"]==row["env_steps"],"audited endpoint differs")
            need(not row.get("infrastructure_fault"),"illustrative offline case has a service fault")
            arms.append({"id":identifier,"policy":arm,"result_path":row["result_path"],
                "result_sha256":row["result_sha256"],"evidence_sha256":{n:result["evidence_sha256"][n] for n in names},
                "initial_scene_sha256":result["initial_scene_sha256"],
                "initial_observation_sha256":result["initial_observation_sha256"],
                "intervals":intervals(trace,result["env_steps"]),
                "observations":observations(result,states,trace,decisions,read(result_path.parent/names[3]))})
        for key in ("initial_scene_sha256","initial_observation_sha256"):
            need(len({a[key] for a in arms})==1,"paired illustrative initial states differ")
        cases.append({"task":task,"condition":condition,"source":0,"seed":1000,"arms":arms})
    return {"schema":"confirmation-illustrative-traces-v1","selection":"post-hoc explanatory examples, not a representative sample or an aggregate comparison",
        "audit_path":audit_path.resolve().relative_to(ROOT).as_posix(),"audit_sha256":sha(audit_path),
        "audit_complete_matrix":audit.get("complete_artifacts",audit["complete_valid"]),
        "generator_sha256":sha(Path(__file__)),"cases":cases,
        "notes":["All five offline arms are retained for each selected scene; no model or simulator calls are made.",
                 "Widths are physical steps, not wall-clock latency. Markers indicate recorded decisions, not inferred causal mechanisms.",
                 "Task success is the backend outcome; reaching all motion targets or an ok tool status does not establish completion.",
                 "A missing local retry can reflect an inapplicable helper or a budget limit. The figure alone does not identify the cause.",
                 "Regenerate against the final audit before integrating with the completed confirmation manuscript."]}


def plot(report,out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8,"svg.fonttype":"none",
                         "svg.hashsalt":"confirmation-illustrative-traces-v1"})
    colors={"motion":"#156B8A","gripper":"#D78324","other":"#7D8790"}
    fig,axes=plt.subplots(3,1,figsize=(7.1,6.1),sharex=True)
    fig.subplots_adjust(left=.16,right=.79,top=.9,bottom=.14,hspace=.5)
    for ax,case in zip(axes,report["cases"]):
        for y,arm in enumerate(case["arms"]):
            for s in arm["intervals"]:
                ax.broken_barh([(s["start"],s["end"]-s["start"])],(y-.21,.42),
                              facecolors=colors[s["kind"]],edgecolors="white",linewidth=.35)
            obs=arm["observations"]
            for d in obs["interventions"]:
                if d["action"]=="local_retry":
                    ax.scatter(d["step"],y-.30,marker="D",s=16,color="#222222",zorder=4)
            for d in obs["alarms_without_retry_or_model"]:
                ax.scatter(d["step"],y+.30,marker="^",s=20,facecolors="none",edgecolors="#B34236",zorder=4)
            success=obs["backend_success"]
            ax.text(1.025,y,f"{'Success' if success else 'Failure'} / {obs['physical_steps']}",
                    transform=ax.get_yaxis_transform(),va="center",fontsize=8,
                    color="#387953" if success else "#B34236")
        ax.set_title(case["task"]+" - "+case["condition"].replace("_"," "),loc="left",fontsize=9,pad=7)
        ax.set_yticks(range(5),LABELS)
        ax.set_ylim(4.65,-.65);ax.set_xlim(0,50.5)
        ax.set_xticks(range(0,51,10));ax.grid(axis="x",alpha=.18);ax.set_axisbelow(True)
        ax.axvline(50,color="#888888",ls=":",lw=.8)
        for side in ("top","right","left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(axis="y",length=0)
    axes[-1].set_xlabel("Environment steps (50-step horizon)")
    axes[0].text(1.025,1.02,"Outcome / steps",transform=axes[0].transAxes,fontsize=8)
    fig.suptitle("Post-hoc execution traces: source 0, seed 1000",fontsize=11)
    handles=[Patch(color=colors["motion"],label="Motion"),Patch(color=colors["gripper"],label="Gripper"),
             Line2D([],[],marker="D",ls="",color="#222222",markersize=4,label="Local retry decision"),
             Line2D([],[],marker="^",ls="",color="#B34236",markerfacecolor="none",markersize=5,label="Alarm without intervention")]
    fig.legend(handles=handles,ncol=2,loc="lower center",frameon=False,fontsize=8)
    for ext in ("png","svg"):
        fig.savefig(out/f"execution_traces.{ext}",dpi=220,metadata={"Date":None} if ext=="svg" else None)
    plt.close(fig)
    svg=out/"execution_traces.svg"
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text(encoding="utf-8").splitlines())+"\n",encoding="utf-8")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit",type=Path)
    parser.add_argument("--out",type=Path,default=ROOT/"paper/confirmation/cases")
    args=parser.parse_args()
    report=collect(args.audit)
    args.out.mkdir(parents=True,exist_ok=True)
    plot(report,args.out)
    report["figures"]={p.name:sha(p) for p in (args.out/"execution_traces.png",args.out/"execution_traces.svg")}
    (args.out/"evidence.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"case_studies":len(report["cases"]),"paired_arms":sum(len(c["arms"]) for c in report["cases"]),
                      "complete_matrix":report["audit_complete_matrix"],"new_experiments":0}))


if __name__=="__main__":
    main()
