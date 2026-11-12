"""Bounded real-Astra check of conditional skill-body transfer via API roles.

One model call, independent selection, then new program/scene evaluation. This
checks the representation bottleneck before full continual structure learning.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.skill_policy.proposal import SYSTEM,VERSION_TOOL,template_library,validate_versions
from repro.skill_roles.compiler import compile_roles
from repro.program_learning.artifacts import read,write_new,sha,seal,verify_seal,original_program
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes
from repro.skill_learning.engine import request
from repro.monitor_factorial.learning import fitness,choose
from repro.paired.suite import TASKS,suite_lock
from scripts.run_monitor_factorial import execute_one
from scripts.run_skill_roles_preflight import implementation as parity_implementation
from scripts.run_skill_learning_pilot import DEV


def implementation():
    files=[Path(__file__).resolve(),*sorted((ROOT/'repro/skill_policy').glob('*.py')),ROOT/'repro/skill_learning/engine.py',ROOT/'repro/skill_learning/proposal.py',ROOT/'repro/program_learning/proposals.py']
    return {'parity':parity_implementation(),'learning_files':{p.relative_to(ROOT).as_posix():sha(p) for p in files}}


def prepare(out):
    ap=ROOT/'results/skill-roles-preflight-v1-20261112/final-audit.json';audit=read(ap)
    if not audit['audit_valid'] or not audit['complete_parity']:raise ValueError('role parity not established')
    prior=ROOT/'runs/skill-roles-preflight-v1-20261112'
    if read(prior/'manifest.json')['implementation']!=parity_implementation() or sha(prior/'results.json')!=audit['results_sha256']:raise ValueError('parity drift')
    out.mkdir(parents=True,exist_ok=False);cases=[];parents=[]
    for i,(task,source) in enumerate(DEV):
        parent=original_program(source,task);parents.append(parent);write_new(out/'parents'/f'{i}.json',parent)
        for condition in ('clean','attenuation_strong'):cases.append({'id':f'selection-p{i}-s1250-{condition}','program':i,'seed':1250,'condition':condition,'split':'selection'})
    for ti,task in enumerate(TASKS):
        i=ti+3;source={'NeedlePick':2,'PegTransfer':2,'BiPegTransfer':0}.get(task,0)
        write_new(out/'parents'/f'{i}.json',original_program(source,task))
        for seed in (1254,1255):
            for condition in (('clean','attenuation_strong') if ti<6 else ('clean',)):
                cases.append({'id':f'evaluation-p{i}-s{seed}-{condition}','program':i,'seed':seed,'condition':condition,'split':'evaluation'})
    templates,graphs=template_library(parents)
    contextpath=ROOT/'runs/diagnosis-operator-factorial-v1-20261112/training-context.json';context=read(contextpath)
    view={'context':{k:context[k] for k in ('api_reference','programs','objective','visibility')},'canonical_role_templates':templates,
        'prior_versions':[],'instruction':'Two conditional full-body alternatives. No current selection or evaluation outcomes are supplied.'}
    write_new(out/'proposal-view.json',view);raw=request_bytes([{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],VERSION_TOOL)
    if len(raw)>128000:raise ValueError('proposal exceeds declared byte cap')
    (out/'planned-request.json').write_bytes(raw)
    m=seal({'schema':'skill-roles-transfer-v1','implementation':implementation(),'inputs':{p.relative_to(out).as_posix():sha(p) for p in out.rglob('*.json')},'cases':cases,
        'parity_audit':{'path':ap.relative_to(ROOT).as_posix(),'sha256':sha(ap)},'historical_context':{'path':contextpath.relative_to(ROOT).as_posix(),'sha256':sha(contextpath)},
        'limits':{'rollout':82,'model_call':1},'budget_owner':'skill_roles_transfer_v1','workers':2,'watchdog_s':150,'model_timeout_s':75,'proposal_timeout_s':300,
        'notes':['One real Astra request, two complete skill-body versions, generated solely from shared historical development evidence and canonical role interfaces.',
            'Three training programs at seed 1250 in clean/strong conditions: original and two candidate variants, at most 18 selection executions.',
            'Select by valid completion count, regressions, failure-inclusive utility and lexical tie-break. Original is always eligible.',
            'Evaluation: ten tasks at two new clean scenes plus six manipulation tasks at two strong scenes; original and selected arms, 64 executions.',
            'Evaluation uses different source programs for trained task families and seven learner-new task families.',
            'Fixed variant dispatch pays one public query per invocation; actual nonidentity matching and invocation coverage must be reported.',
            'Selected original fallback is not learned-skill transfer. Invalid generation is retained and charged, without output repair or retries.',
            'This is a bounded representation/conditional-body pilot, not learned hierarchy, learned competence routing, independent A/B factorial or continual task orders.',
            'Shared historical generation and completed parity have prior costs reported separately; this campaign does not make those inputs free.']})
    write_new(out/'manifest.json',m);print(json.dumps({'prepared':True,'sha256':m['sha256'],'request_bytes':len(raw),'limits':m['limits']}),flush=True)


def matrix(out,m,cases,label,versions,selected,ref,ledger):
    apps={}
    for i in sorted({c['program'] for c in cases}):
        parent=read(out/'parents'/f'{i}.json')
        try:app={'program':parent} if selected==0 else compile_roles(parent,versions,ref,{'kind':'fixed','version':selected})
        except Exception as exc:app={'compilation_error':type(exc).__name__}
        apps[i]=app;write_new(out/'applications'/label/f'{i}.json',app)
    def job(c):
        app=apps[c['program']]
        return c['id'],execute_one(out,m,c,label,app['program'],None,ledger) if 'program' in app else {'valid':False,'result':None,'model_wall_s':None,'compilation_error':True}
    with ThreadPoolExecutor(max_workers=m['workers']) as pool:rows=dict(pool.map(job,cases))
    write_new(out/'matrices'/(label+'.json'),rows);return rows


def dispatch(out):
    m=verify_seal(read(out/'manifest.json'))
    if m['implementation']!=implementation():raise ValueError('implementation drift')
    if any(sha(out/p)!=h for p,h in m['inputs'].items()):raise ValueError('input drift')
    for name in ('parity_audit','historical_context'):
        if sha(ROOT/m[name]['path'])!=m[name]['sha256']:raise ValueError('prior evidence drift')
    if json.loads(subprocess.check_output(['git','show','origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()],cwd=ROOT))!=m:raise ValueError('publish before execution')
    ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner'],create=True)
    parents=[read(out/'parents'/f'{i}.json') for i in range(3)];templates,_=template_library(parents)
    key=Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    selection=[c for c in m['cases'] if c['split']=='selection'];evaluation=[c for c in m['cases'] if c['split']=='evaluation']
    with suite_lock(out):
        proposal,ref=request(out,m,'versions',SYSTEM,VERSION_TOOL,read(out/'proposal-view.json'),lambda v:validate_versions(v,templates,parents),ledger,key)
        if (out/'search/versions/proposal/request.body.json').read_bytes()!=(out/'planned-request.json').read_bytes():raise ValueError('request reconstruction differs')
        versions=proposal['versions'] if proposal else []
        original=matrix(out,m,selection,'selection/original',[],0,None,ledger);scores={'original':fitness(original,original)}
        for i,version in enumerate(versions,1):
            rows=matrix(out,m,selection,'selection/'+version['id'],versions,i,ref,ledger);scores[version['id']]=fitness(rows,original)
        selected=choose(scores);index=next((i for i,v in enumerate(versions,1) if v['id']==selected),0)
        plan={'selected':selected,'version':index,'versions':versions,'proposal_ref':ref,'scores':scores,'evaluation_used_for_selection':False}
        write_new(out/'evaluation-plan.json',plan)
        original=matrix(out,m,evaluation,'evaluation/original',[],0,None,ledger)
        modified=matrix(out,m,evaluation,'evaluation/selected',versions,index,ref,ledger)
        result={'schema':'skill-roles-transfer-results-v1','status':'finished','manifest_sha256':m['sha256'],'plan':plan,
            'scores':{'original':fitness(original,original),'selected':fitness(modified,original)},'budget':ledger.summary(),'notes':m['notes']}
        write_new(out/'results.json',result);print(json.dumps({'finished':True,'scores':result['scores'],'selected':selected}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',action='store_true');a=p.parse_args();out=a.out.resolve()
    if not out.is_relative_to(ROOT):raise ValueError('output outside repository')
    dispatch(out) if a.run else prepare(out)


if __name__=='__main__':main()
