"""Native functional parity of split, merged and observed parameterized skills.

This is a prerequisite for learned structure/version experiments, not their
empirical result. Thirty original source programs retain their native horizons.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.skill_learning.compiler import compile_skills
from repro.program_learning.artifacts import read,write_new,seal,verify_seal,sha,digest,original_program,validate_program
from repro.program_learning.budget import BudgetLedger
from repro.monitor_learning.learning import runtime_valid
from repro.paired.suite import TASKS,suite_lock
from scripts.run_monitor_factorial import execute_one,pair_check,implementation as execution_implementation

SPLIT={'cut_expression':'1','max_statements':1,'parameterize_literals':False}
MERGED={'cut_expression':'0','max_statements':8,'parameterize_literals':True}
ARMS=('original','split','merged','observed')


def implementation():
    files=[Path(__file__).resolve(),*[ROOT/'repro/skill_learning'/name for name in ('__init__.py','compiler.py','runtime.py','routing.py','versions.py')],
        ROOT/'repro/operator_learning/edits.py',ROOT/'repro/program_learning/analysis.py']
    return {'execution':execution_implementation(),'skill_files':{p.relative_to(ROOT).as_posix():sha(p) for p in files}}


def entries(dest):
    result=[]
    for message in read(dest/'native_runtime/messages.json'):
        if message.get('role')!='tool':continue
        try:output=json.loads(message['content'])
        except (ValueError,TypeError):continue
        if not isinstance(output,dict):continue
        for line in output.get('stdout','').splitlines():
            if line.startswith('SKILL_ENTRY '):result.append(json.loads(line.split(' ',1)[1]))
    return result


def compare(out,rows):
    original=rows['original'];checks={};valid=all(r['valid'] for r in rows.values())
    if not valid:return {'valid':False,'reason':'invalid_native_execution','checks':checks}
    for arm in ARMS[1:]:
        row=rows[arm];a,b=original['result'],row['result'];pair_check(a,b)
        dest=(out/row['result_path']).parent;base=(out/original['result_path']).parent
        e=entries(dest) if arm=='observed' else []
        physical=(a['success']==b['success'] and a['env_steps']==b['env_steps'] and
            read(base/'actions.json')==read(dest/'actions.json') and read(base/'final_state.json')==read(dest/'final_state.json'))
        query_parity=b['public_state_queries']==a['public_state_queries']+len(e)
        event_valid=(not e or ([v['index'] for v in e]==list(range(len(e))) and all(v['version']==0 and len(v['features'])==10 for v in e)))
        checks[arm]={'physical_parity':physical,'query_accounting':query_parity,'event_valid':event_valid,'observed_invocations':len(e)}
    return {'valid':all(all(v[k] for k in ('physical_parity','query_accounting','event_valid')) for v in checks.values()),'checks':checks}


def prepare(out):
    out.mkdir(parents=True,exist_ok=False)
    first=[('NeedlePick',1),('BiPegTransfer',2),('ActiveTrack',0)]
    programs=first+[(task,source) for source in range(3) for task in TASKS if (task,source) not in first]
    cases=[]
    for i,(task,source) in enumerate(programs):
        parent=original_program(source,task);write_new(out/'parents'/f'{i}.json',parent)
        cases.append({'id':f'p{i}-s1200','program':i,'seed':1200,'condition':'clean','task':task,'source':source})
    m=seal({'schema':'skill-structure-preflight-v1','cases':cases,'arms':list(ARMS),'split':SPLIT,'merged':MERGED,
        'implementation':implementation(),'inputs':{p.relative_to(out).as_posix():sha(p) for p in (out/'parents').glob('*.json')},
        'limits':{'rollout':120,'model_call':0},'budget_owner':'skill_structure_preflight_v1','workers':2,'watchdog_s':150,'model_timeout_s':75,
        'notes':['Thirty native source programs: ten tasks x three source generations, scene 1200.',
            'Every program runs original, one-statement skills, merged literal-parameterized skills, and observed merged original-version dispatch.',
            'The initial three programs cover single arm, dual arm and full-horizon ActiveTrack before the remaining batch.',
            'No learned structure/version efficacy claim, no Astra calls and no hand-authored recovery policy.',
            'Actions, final states, success, horizon and paired initial state must match. Observed dispatch pays one extra state query per skill invocation.',
            'Pure Python exception-side partial namespace writes are not guaranteed equivalent; any Python error invalidates execution.',
            'Learned structure search, version intervention fitting, task orders and all A/B/stack/joint controls remain required.']})
    write_new(out/'manifest.json',m);print(json.dumps({'prepared':True,'sha256':m['sha256'],'physical_ceiling':120}),flush=True)


def run_case(out,m,c,ledger):
    parent=read(out/'parents'/f'{c["program"]}.json');rows={};graphs={}
    for arm in ARMS:
        ref={'kind':'skill_structure_parity','arm':arm,'manifest_sha256':m['sha256']}
        try:
            app={'program':parent} if arm=='original' else compile_skills(parent,SPLIT if arm=='split' else MERGED,[],ref,
                {'kind':'fixed','version':0} if arm=='observed' else None)
        except Exception as exc:app={'compilation_error':type(exc).__name__}
        write_new(out/'applications'/arm/(c['id']+'.json'),app)
        if 'program' in app:rows[arm]=execute_one(out,m,c,arm,app['program'],None,ledger)
        else:rows[arm]={'valid':False,'result':None,'model_wall_s':None,'compilation_error':True}
        if 'graph' in app:graphs[arm]={k:app['graph'][k] for k in ('static_calls','unique_skills','reused_calls')}
    result={'case':c,'rows':rows,'graphs':graphs,'parity':compare(out,rows)}
    write_new(out/'comparisons'/(c['id']+'.json'),result)
    print(json.dumps({'case':c['id'],'task':c['task'],'source':c['source'],'parity':result['parity'],'graphs':graphs}),flush=True)
    return result


def dispatch(out):
    m=verify_seal(read(out/'manifest.json'))
    if m['implementation']!=implementation():raise ValueError('implementation drift')
    for p,h in m['inputs'].items():
        if sha(out/p)!=h:raise ValueError('input drift')
    if json.loads(subprocess.check_output(['git','show','origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()],cwd=ROOT))!=m:raise ValueError('publish protocol before execution')
    ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner'],create=True);records=[]
    with suite_lock(out):
        for batch in (m['cases'][:3],m['cases'][3:]):
            with ThreadPoolExecutor(max_workers=m['workers']) as pool:records.extend(pool.map(lambda c:run_case(out,m,c,ledger),batch))
            if not all(r['parity']['valid'] for r in records):break
        report={'status':'finished' if len(records)==len(m['cases']) and all(r['parity']['valid'] for r in records) else 'parity_failure',
            'manifest_sha256':m['sha256'],'completed_programs':len(records),'valid_programs':sum(r['parity']['valid'] for r in records),
            'comparison_sha256':{r['case']['id']:sha(out/'comparisons'/(r['case']['id']+'.json')) for r in records},'budget':ledger.summary(),'notes':m['notes']}
        write_new(out/'results.json',report);print(json.dumps({k:v for k,v in report.items() if k not in ('budget','comparison_sha256','notes')}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',action='store_true')
    a=p.parse_args();out=a.out.resolve()
    if not out.is_relative_to(ROOT):raise ValueError('output outside repository')
    dispatch(out) if a.run else prepare(out)

if __name__=='__main__':main()
