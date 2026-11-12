"""Reconstruct skill compilation, physical parity and observation cost."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.skill_learning.compiler import compile_skills
from repro.program_learning.artifacts import read,write_new,verify_seal,sha,digest
from repro.program_learning.budget import BudgetLedger
from repro.monitor_learning.learning import runtime_valid
from scripts.run_skill_structure_preflight import implementation,compare,ARMS,SPLIT,MERGED

def audit(out):
    m=verify_seal(read(out/'manifest.json'));report=read(out/'results.json')
    if m['implementation']!=implementation():raise ValueError('implementation drift')
    for p,h in m['inputs'].items():
        if sha(out/p)!=h:raise ValueError('input drift')
    ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner']).summary()
    if ledger!=report['budget'] or ledger['unsettled']:raise ValueError('unsettled or changed budget')
    entries_by_claim={r['claim']['sha256']:r for r in ledger['attempts']};seen=set();episodes=[];comparisons=[]
    for c in m['cases']:
        path=out/'comparisons'/(c['id']+'.json')
        if not path.exists():continue
        record=read(path)
        if sha(path)!=report['comparison_sha256'][c['id']] or record['case']!=c:raise ValueError('comparison changed')
        parent=read(out/'parents'/f'{c["program"]}.json');graphs={}
        for arm,row in record['rows'].items():
            if arm not in ARMS:raise ValueError('unexpected arm')
            ref={'kind':'skill_structure_parity','arm':arm,'manifest_sha256':m['sha256']}
            try:app={'program':parent} if arm=='original' else compile_skills(parent,SPLIT if arm=='split' else MERGED,[],ref,{'kind':'fixed','version':0} if arm=='observed' else None)
            except Exception as exc:app={'compilation_error':type(exc).__name__}
            if read(out/'applications'/arm/(c['id']+'.json'))!=app:raise ValueError('skill compilation differs')
            if 'graph' in app:graphs[arm]={k:app['graph'][k] for k in ('static_calls','unique_skills','reused_calls')}
            if row.get('compilation_error'):
                if app.get('compilation_error') is None or row['valid']:raise ValueError('invalid compilation disposition')
                continue
            dest=out/arm/c['id'];jp=dest.parent/(dest.name+'-job.json');job=read(jp)
            r=read(dest/'result.json') if (dest/'result.json').exists() else None;process=read(dest/'process.json')
            claim=verify_seal(job['claim']);entry=entries_by_claim[claim['sha256']]
            if claim['sha256'] in seen:raise ValueError('physical attempt reused')
            seen.add(claim['sha256'])
            if job['program']!=app['program'] or job['policy'] is not None or job['implementation']!=m['implementation']:raise ValueError('executed program differs')
            if job['manifest_sha256']!=m['sha256'] or job['out']!=dest.relative_to(ROOT).as_posix():raise ValueError('job provenance differs')
            if job['case']!={'id':f'{arm}/{c["id"]}','seed':c['seed'],'condition':c['condition']}:raise ValueError('executed case differs')
            if claim['proposal_sha256']!=digest({'program':job['program']['sha256'],'case':job['case'],'policy':None}):raise ValueError('physical claim differs')
            valid=runtime_valid(dest,r,process)
            receipt={'job_sha256':sha(jp),'process_sha256':sha(dest/'process.json'),'result_sha256':sha(dest/'result.json') if r else None,'valid':valid,'model_result_hashes':{}}
            if row!={'result':r,'valid':valid,'receipt':receipt,'model_wall_s':0. if r and r['model_calls']==0 else None,'result_path':f'{arm}/{c["id"]}/result.json'}:raise ValueError('comparison row differs')
            if read(dest/'receipt.json')!=receipt or entry['receipt']['evidence_sha256']!=sha(dest/'receipt.json'):raise ValueError('settlement differs')
            expected_status=('completed' if r['success'] else 'task_failure') if valid else 'runtime_error'
            if entry['receipt']['status']!=expected_status:raise ValueError('settlement status differs')
            expected_cost={'env_steps':r.get('env_steps') if r else None,'public_state_queries':r.get('public_state_queries') if r else None,'episode_wall_s_including_model_wait':r.get('total_wall_s') if r else None}
            if entry['receipt']['costs']!=expected_cost:raise ValueError('cost differs')
            if r is None:
                episodes.append({'case':c['id'],'arm':arm,'valid':False,'success':None,'steps':None,'queries':None});continue
            if r['model_calls'] or r['model_tokens'] or r['program_sha256']!=job['program']['sha256'] or r['implementation_sha256']!=digest(m['implementation']):raise ValueError('runtime identity differs')
            for p,h in r['evidence_sha256'].items():
                if sha(dest/p)!=h:raise ValueError('native evidence drift')
            if r['env_steps']!=len(read(dest/'actions.json')) or r['env_steps']>parent['max_episode_steps']:raise ValueError('native horizon differs')
            if r['public_state_queries']!=sum(e['name']=='view_env_state' for e in read(dest/'public_trace.json')):raise ValueError('public query count differs')
            episodes.append({'case':c['id'],'arm':arm,'valid':valid,'success':r['success'],'steps':r['env_steps'],'queries':r['public_state_queries']})
        if record['graphs']!=graphs:raise ValueError('skill graph summary differs')
        if set(record['rows'])!=set(ARMS) or record['parity']!=compare(out,record['rows']):raise ValueError('parity declaration differs')
        comparisons.append({'case':c['id'],'task':c['task'],'source':c['source'],'parity':record['parity'],'graphs':record['graphs']})
    if seen!=set(entries_by_claim):raise ValueError('unaccounted attempt')
    complete=len(comparisons)==30 and all(r['parity']['valid'] for r in comparisons)
    if report['manifest_sha256']!=m['sha256'] or report['completed_programs']!=len(comparisons) or report['valid_programs']!=sum(r['parity']['valid'] for r in comparisons):raise ValueError('report count or provenance differs')
    if set(report['comparison_sha256'])!={r['case'] for r in comparisons}:raise ValueError('comparison coverage differs')
    if report['status']!=('finished' if complete else 'parity_failure'):raise ValueError('final status differs')
    return {'schema':'skill-structure-preflight-audit-v1','audit_valid':True,'complete_parity':complete,
        'manifest_sha256':m['sha256'],'results_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
        'physical_attempts':len(episodes),'invalid_executions':sum(not e['valid'] for e in episodes),'model_attempts':0,
        'simulation_steps':sum(e['steps'] or 0 for e in episodes),'state_queries':sum(e['queries'] or 0 for e in episodes),
        'comparisons':comparisons,'episode_rows':episodes,'scope':'native skill extraction parity and paid-observation accounting only; no learned skill efficacy claim'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    try:result=audit(a.root.resolve())
    except Exception as exc:result={'audit_valid':False,'error_type':type(exc).__name__,'message':str(exc),'auditor_sha256':sha(__file__)}
    write_new(a.out,result);print(json.dumps({k:v for k,v in result.items() if k not in ('comparisons','episode_rows')}))
    return 0 if result['audit_valid'] else 2

if __name__=='__main__':raise SystemExit(main())
