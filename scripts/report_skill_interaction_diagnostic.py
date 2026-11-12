"""Reconstruct full factorial skill assignments and paired interaction effects."""
import argparse
import itertools
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.report_skill_roles_preflight import NativeEvidence,need
from scripts.run_skill_interaction_diagnostic import implementation,planned_entry_reached
from scripts.run_skill_structure_preflight import entries
from repro.skill_learning.compiler import compile_skills
from repro.skill_learning.learning import select_invocations
from repro.skill_continual.interactions import compile_schedule,interaction_value
from repro.program_learning.artifacts import read,write_new,sha


def audit(out):
    a=NativeEvidence(out,implementation());m=a.m;report=read(out/'results.json');candidates=read(out/'candidates.json')
    need(sha(ROOT/m['prior_audit']['path'])==m['prior_audit']['sha256'],'prior audit drift')
    prior=read(ROOT/m['prior_audit']['path']);need(prior['complete_valid'],'prior audit incomplete')
    need(sha(ROOT/'runs/skill-learning-pilot-v1-20261112/results.json')==prior['results_sha256'],'prior result drift')
    comparisons=[];apps=set();plans=set();files=set()
    for cid,spec in candidates.items():
        need(sha(ROOT/spec['prior_record']['path'])==spec['prior_record']['sha256'],'generated skill record drift')
        source=read(ROOT/spec['prior_record']['path'])
        need(all(spec[k]==source[k] for k in ('structure','versions','ref')),'candidate is not generated antecedent')
        for c in m['cases']:
            parent=read(out/'parents'/f'{c["program"]}.json');label=cid+'/'+c['id']
            ref={'kind':'skill_interaction_diagnostic','candidate':cid,'prior_record':spec['prior_record'],'manifest_sha256':m['sha256']}
            app=compile_skills(parent,spec['structure'],spec['versions'],ref,{'kind':'fixed','version':0})
            path=out/'applications'/label/'baseline.json';apps.add(path);need(read(path)==app,'baseline compilation mismatch')
            base=a.episode(c,label+'/baseline',app['program'])
            events=entries((out/base['result_path']).parent) if base['valid'] else []
            events=[e for e in events if any(v['edits'] for v in app['version_applications'][e['skill']][1:])]
            points=select_invocations(events,2)
            options=[[v['version'] for v in app['version_applications'][p['skill']][1:] if v['edits']] for p in points]
            schedules={}
            for i,versions in enumerate(options):
                for v in versions:schedules[f'site{i}-v{v}']=[{'index':points[i]['index'],'skill':points[i]['skill'],'version':v}]
            if len(points)==2:
                for left,right in itertools.product(*options):schedules[f'joint-v{left}-v{right}']=[{'index':points[i]['index'],'skill':points[i]['skill'],'version':v} for i,v in enumerate((left,right))]
            path=out/'plans'/label/'plan.json';plans.add(path)
            need(read(path)=={'points':points,'options':options,'schedules':schedules},'intervention plan differs')
            rows={};reached={}
            for name,schedule in schedules.items():
                app=compile_schedule(parent,spec['structure'],spec['versions'],ref,schedule)
                path=out/'applications'/label/(name+'.json');apps.add(path);need(read(path)==app,'intervention compilation mismatch')
                row=a.episode(c,label+'/'+name,app['program']);rows[name]=row;reached[name]=planned_entry_reached(out,row,schedule)
                ev=entries((out/row['result_path']).parent) if row['valid'] else []
                need([e['index'] for e in ev]==list(range(len(ev))),'invocation indices differ')
                intended={s['index']:s for s in schedule}
                for event in ev:
                    target=intended.get(event['index']);expected=target['version'] if target and target['skill']==event['skill'] else 0
                    need(event['version']==expected,'runtime assignment differs')
            interactions=[]
            if len(points)==2:
                for left,right in itertools.product(*options):
                    l=f'site0-v{left}';r=f'site1-v{right}';j=f'joint-v{left}-v{right}';attained=all(reached[k] for k in (l,r,j))
                    effect=interaction_value(base,rows[l],rows[r],rows[j]) if attained else None
                    interactions.append({'left':l,'right':r,'joint':j,'assignments_reached':attained,'effect':effect})
            record={'candidate':cid,'case':c,'baseline':base,'rows':rows,'reached':reached,'interactions':interactions}
            path=out/'comparisons'/cid/(c['id']+'.json');files.add(path)
            need(read(path)==record and sha(path)==report['comparison_sha256'][label],'comparison reconstruction differs')
            comparisons.append({'candidate':cid,'case':c,'baseline_success':bool(base['valid'] and base['result']['success']),
                'outcomes':{k:bool(r['valid'] and r['result']['success']) for k,r in rows.items()},'reached':reached,'interactions':interactions})
    need(set((out/'applications').rglob('*.json'))==apps,'application coverage differs')
    need(set((out/'plans').rglob('*.json'))==plans,'plan coverage differs')
    need(set((out/'comparisons').rglob('*.json'))==files,'comparison coverage differs')
    need(set(report['comparison_sha256'])=={p.relative_to(out/'comparisons').with_suffix('').as_posix() for p in files},'terminal comparison coverage differs')
    need(report['status']=='finished','not terminal')
    return {'schema':'skill-interaction-diagnostic-audit-v1','audit_valid':True,'complete_valid':True,'manifest_sha256':m['sha256'],
        'results_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
        'evidence_auditor_sha256':sha(ROOT/'scripts/report_skill_roles_preflight.py'),
        'native_auditor_sha256':sha(ROOT/'scripts/report_diagnosis_operator_factorial.py'),**a.finish_native(report),
        'comparisons':comparisons,'episode_rows':a.episodes,'scope':'conditional paired interaction diagnostic; exposed selection and fresh scenes must be reported separately'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    try:result=audit(args.root.resolve())
    except Exception as exc:result={'audit_valid':False,'error_type':type(exc).__name__,'message':str(exc),'auditor_sha256':sha(__file__)}
    write_new(args.out,result);print(json.dumps({k:v for k,v in result.items() if k not in ('comparisons','episode_rows')}))
    return 0 if result['audit_valid'] else 2


if __name__=='__main__':raise SystemExit(main())
