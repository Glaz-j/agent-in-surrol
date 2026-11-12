"""Separate interface matching, changed physics and actual task transfer."""
import argparse
from collections import defaultdict
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,write_new,sha


def analyze(root,audit_path):
    audit=read(audit_path)
    assert audit['audit_valid'] and audit['complete_valid'] and audit['results_sha256']==sha(root/'results.json')
    assert audit['auditor_sha256']==sha(ROOT/'scripts/report_skill_roles_transfer.py')
    assert audit['evidence_auditor_sha256']==sha(ROOT/'scripts/report_skill_roles_preflight.py')
    train={read(root/'parents'/f'{i}.json')['task'] for i in range(3)}
    groups=defaultdict(lambda:{'episodes':0,'successes':0,'invalid':0,'steps':0,'queries':0})
    totals={};coverage={}
    for arm in ('original','selected'):
        episodes=[e for e in audit['episode_rows'] if e['path'].startswith('evaluation/'+arm+'/')]
        totals[arm]={'episodes':len(episodes),'successes':sum(e['success'] for e in episodes),'steps':sum(e['steps'] or 0 for e in episodes),'queries':sum(e['queries'] or 0 for e in episodes)}
        rows=[r for r in audit['coverage'] if r['arm']==arm]
        coverage[arm]={'logged_invocations':sum(r['logged_invocations'] for r in rows),'modified_body_invocations':sum(r['nonidentity_version_invocations'] for r in rows),
            'cases_with_modified_bodies':sum(r['nonidentity_version_invocations']>0 for r in rows),'tasks_with_modified_bodies':sorted({r['task'] for r in rows if r['nonidentity_version_invocations']>0})}
        for e in episodes:
            family='trained_task_new_program' if e['task'] in train else 'learner_new_task'
            for stratum in (e['task'],family,'all_tasks'):
                d=groups[(arm,stratum,e['condition'])];d['episodes']+=1;d['successes']+=int(e['success']);d['invalid']+=int(not e['valid']);d['steps']+=e['steps'] or 0;d['queries']+=e['queries'] or 0
    return {'schema':'skill-roles-transfer-analysis-v1','audit_sha256':sha(audit_path),'results_sha256':sha(root/'results.json'),'analysis_sha256':sha(__file__),
        'totals':{k:audit[k] for k in ('physical_attempts','invalid_executions','model_attempts','known_tokens','unknown_token_attempts','simulation_steps','state_queries')},
        'selected':audit['selection']['selected'],'selection_scores':audit['selection']['scores'],'evaluation':totals,'coverage':coverage,'paired':audit['paired'],
        'strata':[{'arm':a,'stratum':s,'condition':c,**d} for (a,s,c),d in sorted(groups.items())],
        'notes':['Modified-body invocations establish actual execution of a replacement, not that its conditional repair branch changed actions.',
            'Paired physical trajectories and completion changes are reported separately from matching and code coverage.',
            'Two evaluation scenes per task/condition are a development pilot, not the complete ten-scenes-per-task benchmark.',
            'One proposal supplies two alternatives; only six separate cases select a version. All unsuccessful trials and observations count toward cost.',
            'Atomic public-API abstraction is fixed in this pilot. Learned structure, independently fitted A/B/stack/joint, competence routing and task orders remain required.']}


def markdown(r):
    t=r['totals'];lines=['# Conditional skill transfer through API-role interfaces','',f"Audited {t['physical_attempts']} executions and {t['model_attempts']} Astra request(s), {t['known_tokens']:,} tokens. Selected: `{r['selected']}`.",'',
        '| Arm | Completed | All steps | Queries | Modified-body invocations | Cases with modified bodies |','|---|---:|---:|---:|---:|---:|']
    for arm,e in r['evaluation'].items():
        c=r['coverage'][arm];lines.append(f"| {arm} | {e['successes']}/{e['episodes']} | {e['steps']} | {e['queries']} | {c['modified_body_invocations']} | {c['cases_with_modified_bodies']} |")
    p=r['paired'];lines+=['',f"Paired against original: {p['repairs']} repairs, {p['regressions']} regressions; {p['identical_physical_trajectories']} identical action/final-state trajectories.",'',*['- '+n for n in r['notes']]]
    return '\n'.join(lines)+'\n'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--audit',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    result=analyze(args.root.resolve(),args.audit.resolve());write_new(args.out,result)
    with args.out.with_suffix('.md').open('x',encoding='utf-8',newline='\n') as f:f.write(markdown(result))
    print({k:result[k] for k in ('totals','selected','evaluation','coverage','paired')})


if __name__=='__main__':main()
