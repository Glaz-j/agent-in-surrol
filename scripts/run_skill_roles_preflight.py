"""Native parity and interface coverage for public-API role abstraction."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.skill_roles.compiler import compile_roles,ADAPTERS
from repro.program_learning.artifacts import read,write_new,seal,verify_seal,sha,original_program
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import TASKS,suite_lock
from scripts.run_monitor_factorial import execute_one,pair_check
from scripts.run_skill_structure_preflight import entries,implementation as skill_implementation

ARMS=('original','roles','observed')


def implementation():
    files=[Path(__file__).resolve(),*sorted((ROOT/'repro/skill_roles').glob('*.py')),*[ROOT/path for path,_ in ADAPTERS.values()]]
    return {'base':skill_implementation(),'role_files':{p.relative_to(ROOT).as_posix():sha(p) for p in files}}


def prepare(out):
    out.mkdir(parents=True,exist_ok=False)
    first=[('NeedlePick',1),('BiPegTransfer',2),('ActiveTrack',0)]
    programs=first+[(t,s) for s in range(3) for t in TASKS if (t,s) not in first]
    cases=[];graphs={}
    for i,(task,source) in enumerate(programs):
        parent=original_program(source,task);write_new(out/'parents'/f'{i}.json',parent)
        case={'id':f'p{i}-s1240','program':i,'seed':1240,'condition':'clean','task':task,'source':source};cases.append(case)
        ref={'kind':'role_interface_preflight','parent_sha256':sha(out/'parents'/f'{i}.json')}
        for arm in ARMS:
            app={'program':parent} if arm=='original' else compile_roles(parent,[],ref,{'kind':'fixed','version':0} if arm=='observed' else None)
            write_new(out/'applications'/arm/(case['id']+'.json'),app)
            if arm=='roles':graphs[str(i)]={'task':task,'source':source,**{k:app['graph'][k] for k in ('static_calls','unique_skills','barriers')},'keys':sorted(app['graph']['templates'])}
    # Structural coverage is descriptive; it does not expose evaluation outcomes.
    write_new(out/'coverage.json',graphs)
    inputs={p.relative_to(out).as_posix():sha(p) for p in out.rglob('*.json')}
    m=seal({'schema':'skill-roles-preflight-v1','implementation':implementation(),'inputs':inputs,'cases':cases,'arms':list(ARMS),
        'limits':{'rollout':90,'model_call':0},'budget_owner':'skill_roles_preflight_v1','workers':2,'watchdog_s':150,'model_timeout_s':75,
        'notes':['Thirty original programs, ten tasks by three sources, one new scene each, three paired arms.',
            'Only atomic public-API argument-role abstraction is tested; learned split/merge structure and competence routing are not evaluated.',
            'All parameter expressions execute once in source order. Literal defaults come from the frozen native API signatures.',
            'Ignored and consumed API returns use the same one-output interface; callers retain their own use or discard of the returned value.',
            'Matching an API interface does not establish the applicability or benefit of a learned skill body.',
            'Actions, final states, success, horizon and initial state must match original; observed dispatch pays one query per logged invocation.',
            'Zero Astra requests, no repair search, and no success-rate improvement claim. Stop after the first three if any parity check fails.']})
    write_new(out/'manifest.json',m)
    print(json.dumps({'prepared':True,'sha256':m['sha256'],'programs':len(cases),'static_calls':sum(g['static_calls'] for g in graphs.values()),
                      'distinct_interfaces':len(set().union(*(set(g['keys']) for g in graphs.values())))}),flush=True)


def compare(out,rows):
    if not all(r['valid'] for r in rows.values()):return {'valid':False,'reason':'invalid_execution'}
    base=rows['original'];checks={};a=base['result'];basepath=(out/base['result_path']).parent
    for arm in ARMS[1:]:
        row=rows[arm];b=row['result'];pair_check(a,b);dest=(out/row['result_path']).parent
        events=entries(dest)
        checks[arm]={'physical_parity':a['success']==b['success'] and a['env_steps']==b['env_steps'] and all(read(basepath/f)==read(dest/f) for f in ('actions.json','final_state.json')),
            'queries_match':b['public_state_queries']==a['public_state_queries']+len(events),
            'dispatch_valid':not events if arm=='roles' else [e['index'] for e in events]==list(range(len(events))) and all(e['version']==0 and len(e['features'])==10 for e in events),
            'observed_invocations':len(events)}
    return {'valid':all(all(c[k] for k in ('physical_parity','queries_match','dispatch_valid')) for c in checks.values()),'checks':checks}


def run_case(out,m,case,ledger):
    rows={}
    for arm in ARMS:
        app=read(out/'applications'/arm/(case['id']+'.json'))
        rows[arm]=execute_one(out,m,case,arm,app['program'],None,ledger)
    record={'case':case,'rows':rows,'parity':compare(out,rows)}
    write_new(out/'comparisons'/(case['id']+'.json'),record)
    print(json.dumps({'case':case['id'],'task':case['task'],'source':case['source'],'parity':record['parity']}),flush=True)
    return record


def dispatch(out):
    m=verify_seal(read(out/'manifest.json'))
    if m['implementation']!=implementation():raise ValueError('implementation drift')
    if any(sha(out/p)!=h for p,h in m['inputs'].items()):raise ValueError('input drift')
    if json.loads(subprocess.check_output(['git','show','origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()],cwd=ROOT))!=m:raise ValueError('publish before execution')
    ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner'],create=True);records=[]
    with suite_lock(out):
        for batch in (m['cases'][:3],m['cases'][3:]):
            with ThreadPoolExecutor(max_workers=m['workers']) as pool:records.extend(pool.map(lambda c:run_case(out,m,c,ledger),batch))
            if not all(r['parity']['valid'] for r in records):break
        result={'schema':'skill-roles-preflight-results-v1','status':'finished' if len(records)==30 and all(r['parity']['valid'] for r in records) else 'parity_failure',
            'manifest_sha256':m['sha256'],'completed_programs':len(records),'valid_programs':sum(r['parity']['valid'] for r in records),
            'comparison_sha256':{r['case']['id']:sha(out/'comparisons'/(r['case']['id']+'.json')) for r in records},'budget':ledger.summary(),'notes':m['notes']}
        write_new(out/'results.json',result);print(json.dumps({'status':result['status'],'programs':len(records)}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',action='store_true')
    a=p.parse_args();out=a.out.resolve()
    if not out.is_relative_to(ROOT):raise ValueError('output outside repository')
    dispatch(out) if a.run else prepare(out)


if __name__=='__main__':main()
