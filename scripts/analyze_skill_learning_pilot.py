"""Audited skill transfer coverage and actual, non-identity version execution."""
import argparse
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,write_new,sha
from scripts.run_skill_structure_preflight import entries


def analyze(root,audit_path):
    audit=read(audit_path);result=read(root/'results.json');plan=read(root/'evaluation-plan.json')
    assert audit['audit_valid'] and audit['complete_valid'] and audit['results_sha256']==sha(root/'results.json')
    assert audit['auditor_sha256']==sha(ROOT/'scripts/report_skill_learning_pilot.py')
    assert audit['native_auditor_sha256']==sha(ROOT/'scripts/report_diagnosis_operator_factorial.py')
    matrices={arm:read(root/'matrices/evaluation'/f'{arm}.json') for arm in ('original','fixed','routed')}
    coverage=[];summaries={};pairs=[]
    for arm,rows in matrices.items():
        changed=0;logged=0;apps={}
        for path in sorted((root/'applications/evaluation'/arm).glob('*.json')):
            app=read(path);apps[app['program']['task']]=app
            pol=plan[arm]['policy'];versions=app.get('version_applications',{})
            selected_version=pol['version'] if pol and pol['kind']=='fixed' else None
            modified_keys={key for key,items in versions.items() if selected_version is not None and items[selected_version]['edits']}
            coverage.append({'arm':arm,'task':app['program']['task'],'source':app['program']['source'],
                'static_calls':app.get('graph',{}).get('static_calls',0),'modified_skills':len(modified_keys),
                'modified_static_calls':sum(site['key'] in modified_keys for site in app.get('graph',{}).get('sites',[])),
                'policy_kind':pol['kind'] if pol else 'original'})
        for row in rows.values():
            app=apps[row['result']['task']]
            if 'version_applications' not in app:continue
            ev=entries((root/row['result_path']).parent);logged+=len(ev)
            changed+=sum(bool(app['version_applications'][e['skill']][e['version']]['edits']) for e in ev)
        summaries[arm]={'episodes':len(rows),'successes':sum(r['valid'] and r['result']['success'] for r in rows.values()),
            'steps':sum(r['result']['env_steps'] for r in rows.values()),'queries':sum(r['result']['public_state_queries'] for r in rows.values()),
            'logged_skill_invocations':logged,'nonidentity_version_invocations':changed,'selected':result['selections'].get(arm,{}).get('selected','original')}
        if arm!='original':
            repairs=regressions=identical=0
            for cid,row in rows.items():
                original=matrices['original'][cid];a=original['valid'] and original['result']['success'];b=row['valid'] and row['result']['success']
                repairs+=int(b and not a);regressions+=int(a and not b)
                before=(root/original['result_path']).parent;after=(root/row['result_path']).parent
                identical+=int(all(sha(before/name)==sha(after/name) for name in ('actions.json','final_state.json')))
            pairs.append({'arm':arm,'repairs':repairs,'regressions':regressions,'identical_physical_trajectories':identical,
                'query_difference':summaries[arm]['queries']-summaries['original']['queries']})
    return {'schema':'skill-learning-pilot-analysis-v1','audit_sha256':sha(audit_path),'results_sha256':sha(root/'results.json'),'analysis_sha256':sha(__file__),
        'totals':{k:audit[k] for k in ('physical_attempts','invalid_executions','model_attempts','known_tokens','simulation_steps','state_queries')},
        'deployment':summaries,'coverage':coverage,'paired':pairs,'structure_profiles':audit['learning_records'],
        'selection':result['selections'],
        'notes':['Logged version numbers are not evidence of modified behavior: only invocations whose compiled version has nonempty edits count as nonidentity interventions.',
            'Exact canonical template hashes can fail to match semantically related code. Unmatched deployment must not be described as successful skill transfer.',
            'The routed selection may choose original code. Its deployment score then measures fallback, not the competence model.',
            'This is a shared-data component pilot. Independent A/B/stack/joint fitting, task orders, old-task retention and broader abstractions remain required.']}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--audit',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    result=analyze(a.root.resolve(),a.audit.resolve());write_new(a.out,result);print({'totals':result['totals'],'deployment':result['deployment'],'paired':result['paired']})


if __name__=='__main__':main()
