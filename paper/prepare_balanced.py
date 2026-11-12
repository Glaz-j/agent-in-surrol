"""Generate the balanced 100-scene presentation from the complete audited union."""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from scripts.compare_normal_extension import compare
from scripts.compare_confirmation import ARMS, TASKS
from paper.prepare_campaign import equivalent
from repro.normal_extension.protocol import sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('comparison',type=Path)
    args=p.parse_args()
    report=json.loads(args.comparison.read_text(encoding='utf-8'))
    inputs=report['inputs']
    rebuilt=compare(ROOT/inputs[0]['path'],(ROOT/inputs[1]['path']).parent)
    if not equivalent(report,rebuilt):
        raise ValueError('balanced comparison failed reconstruction')
    out=HERE/'balanced';out.mkdir(exist_ok=True)
    rows=[];tasks=[];contrasts=[];motion=[]
    labels={'p0':'Original','speed':'Speed','recover':'Recovery','simple':'Flags'}
    for source,g in report['groups'].items():
        counts=[f"{g['arms'][a]['successes']}/100" for a in ARMS]
        native=report['native_reference_shared_views'][source]['arms']['online']['successes']
        rows.append(' & '.join([source,*counts,f'{native}/100'])+r' \\')
        for task in sorted(TASKS):
            tasks.append(' & '.join([source,task,*[f"{g['arms'][a]['per_task'][task]['successes']}/10" for a in ARMS]])+r' \\')
        for c in g['predeclared_four_contrasts']:
            b=c['success_task_macro_paired_bootstrap'];lo,hi=b['ci95']
            contrasts.append(f"{source} & {labels[c['reference']]} & {len(c['candidate_gains'])}/{len(c['candidate_regressions'])} & {100*b['estimate']:+.1f} & [{100*lo:+.1f}, {100*hi:+.1f}] & {c['holm_four_contrasts_p']:.3g}"+r' \\')
        for c in report['psm_shared_success_comparisons'][source]['predeclared_four_contrasts']:
            ref=c['reference'];cost=c['common_success_costs'];b=c['shared_success_steps_task_macro_paired_bootstrap'];lo,hi=b['ci95']
            motion.append(f"{source} & {labels[ref]} & {c['common_success_n']} & {cost[ref]['env_steps']['reported_sum']}/{cost['fusion']['env_steps']['reported_sum']} & {100*c['common_success_task_macro_relative_step_reduction']:.2f} & {b['estimate']:+.2f} [{lo:+.2f}, {hi:+.2f}]"+r' \\')
    for name,lines in [('success_rows',rows),('task_rows',tasks),('contrast_rows',contrasts),('motion_rows',motion)]:
        (out/(name+'.tex')).write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
    c=report['new_attempt_costs']
    text=(f"The 700 additional attempts use {c['env_steps']['reported_sum']:,} physical steps and "
          f"{c['public_state_queries']['reported_sum']:,} public-state queries, with "
          f"{c['local_retries']['reported_sum']:,} local continuations. "
          "They issue no model requests and consume no additional model tokens. "
          "The campaign therefore contains 4,043 physical attempts after this extension, "
          "with thirty earlier source-construction episodes still charged separately. "
          "Its known token total remains 13,110,464, with three earlier requests of unknown usage.\n")
    (out/'cost_notes.tex').write_text(text,encoding='utf-8',newline='\n')
    evidence={'schema':'balanced-normal-paper-evidence-v1','comparison_path':args.comparison.resolve().relative_to(ROOT).as_posix(),
              'comparison_sha256':sha(args.comparison),'generator_sha256':sha(Path(__file__)),
              'unique_normal_episodes':1600,'added_episodes':700,
              'artifacts':{p.name:sha(p) for p in sorted(out.glob('*.tex'))},'new_model_calls':0,'new_simulator_runs':0}
    (out/'evidence.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'normal_episodes':1600,'added_episodes':700,'task_rows':len(tasks),'contrasts':len(contrasts)}))


if __name__=='__main__': main()
