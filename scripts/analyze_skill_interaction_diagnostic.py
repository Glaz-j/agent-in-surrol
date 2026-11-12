"""Separate exposed/fresh interaction evidence without treating it as a policy."""
import argparse
from collections import defaultdict
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,write_new,sha


def analyze(root,audit_path):
    audit=read(audit_path)
    assert audit['audit_valid'] and audit['complete_valid'] and audit['results_sha256']==sha(root/'results.json')
    assert audit['auditor_sha256']==sha(ROOT/'scripts/report_skill_interaction_diagnostic.py')
    assert audit['evidence_auditor_sha256']==sha(ROOT/'scripts/report_skill_roles_preflight.py')
    groups=defaultdict(lambda:{'cases':0,'baselines_successful':0,'interaction_cells':0,'reached_cells':0,'unreached_cells':0,
        'positive_utility_interactions':0,'negative_utility_interactions':0,'zero_utility_interactions':0,
        'joint_only_success_cells':0,'joint_failure_both_singles_success_cells':0,
        'joint_failure_any_single_success_cells':0,'redundant_single_success_cells':0})
    rows=[]
    for comparison in audit['comparisons']:
        c=comparison['case'];split='exposed_selection' if c['exposed_selection_seed'] else 'fresh'
        group=groups[(comparison['candidate'],split)];group['cases']+=1;group['baselines_successful']+=int(comparison['baseline_success'])
        for interaction in comparison['interactions']:
            effect=interaction['effect'];group['interaction_cells']+=1
            if effect is None:group['unreached_cells']+=1;continue
            group['reached_cells']+=1;delta=effect['interaction']
            group['positive_utility_interactions' if delta>1e-10 else 'negative_utility_interactions' if delta< -1e-10 else 'zero_utility_interactions']+=1
            outcomes=comparison['outcomes'];base=comparison['baseline_success'];left=outcomes[interaction['left']];right=outcomes[interaction['right']];joint=outcomes[interaction['joint']]
            only_joint=joint and not base and not left and not right
            adverse=not joint and left and right
            group['joint_only_success_cells']+=int(only_joint);group['joint_failure_both_singles_success_cells']+=int(adverse)
            group['joint_failure_any_single_success_cells']+=int(not joint and (left or right))
            group['redundant_single_success_cells']+=int(not base and left and right and joint)
            rows.append({'candidate':comparison['candidate'],'split':split,'case':c,'assignments':{k:interaction[k] for k in ('left','right','joint')},
                'outcomes':{'baseline':base,'left':left,'right':right,'joint':joint},'utility_effect':effect,
                'success_interaction':int(joint)-int(left)-int(right)+int(base),'joint_only_success':only_joint,'joint_failure_both_singles_success':adverse})
    return {'schema':'skill-interaction-analysis-v2','audit_sha256':sha(audit_path),'results_sha256':sha(root/'results.json'),'analysis_sha256':sha(__file__),
        'totals':{k:audit[k] for k in ('physical_attempts','invalid_executions','model_attempts','simulation_steps','state_queries')},
        'groups':[{'candidate':candidate,'split':split,**value} for (candidate,split),value in sorted(groups.items())],
        'interaction_rows':rows,'notes':['Interaction cells share scenes and controls; they are not independent trials for significance tests.',
            'A positive utility interaction can arise from cost/path changes without repairing a failure. Binary outcomes are reported separately.',
            'Negative interaction can reflect two individually sufficient repairs hitting the binary success ceiling, or genuine composition harm. Both categories are counted separately.',
            'A joint-only success means baseline and both single modifications fail while their combination succeeds, with both planned assignments reached.',
            'All assignments are diagnostic instruments selected from baseline traces, not a deployable learned choice policy.',
            'Seed 1215 was already exposed in selection; only 1220/1221 are fresh in this diagnostic. No aggregation hides that distinction.',
            'Results are conditional on three training programs and the fixed generated versions, not evidence of continual task transfer.']}


def markdown(r):
    t=r['totals'];lines=['# Conditional skill interaction diagnostic','',f"Audited {t['physical_attempts']} physical executions, {t['model_attempts']} new model calls, {t['simulation_steps']} steps and {t['state_queries']} queries.",'',
        '| Structure | Scene split | Cases | Reached interaction cells | Positive / zero / negative utility interaction | Joint-only success | Joint fails, any single succeeds | Redundant single successes |',
        '|---|---|---:|---:|---:|---:|---:|---:|']
    for g in r['groups']:lines.append(f"| {g['candidate']} | {g['split']} | {g['cases']} | {g['reached_cells']}/{g['interaction_cells']} | {g['positive_utility_interactions']} / {g['zero_utility_interactions']} / {g['negative_utility_interactions']} | {g['joint_only_success_cells']} | {g['joint_failure_any_single_success_cells']} | {g['redundant_single_success_cells']} |")
    lines+=['',*['- '+n for n in r['notes']]]
    return '\n'.join(lines)+'\n'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--audit',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    result=analyze(args.root.resolve(),args.audit.resolve());write_new(args.out,result)
    with args.out.with_suffix('.md').open('x',encoding='utf-8',newline='\n') as f:f.write(markdown(result))
    print({'totals':result['totals'],'groups':result['groups']})


if __name__=='__main__':main()
