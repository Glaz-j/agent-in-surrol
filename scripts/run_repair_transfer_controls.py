"""Four-call whole-program and retrieval controls on the audited 160-case bank.

All twelve model batches finish before any new evaluation. Original/earlier
operator results are shared audited comparison evidence, never proposal input.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.repair_transfer.proposal import ARMS,SYSTEM,tool,validate_submission,build_memory,view
from repro.program_learning.artifacts import read,write_new,sha,seal,verify_seal,validate_program
from repro.program_learning.diagnosis import candidate_program
from repro.program_learning.proposals import request_bytes
from repro.program_learning.budget import BudgetLedger
from repro.skill_learning.engine import request
from repro.monitor_factorial.learning import fitness
from repro.paired.suite import suite_lock
from scripts.run_monitor_factorial import execute_one,pair_check,implementation as execution_implementation

PRIOR='runs/diagnosis-operator-factorial-v1-20261112'
HISTORY='runs/operator-learning-pilot-v1-20261112'
BATCHES=((3,4,5),(6,7,8),(9,10),(11,12))


def implementation():
    files=[Path(__file__).resolve(),*sorted((ROOT/'repro/repair_transfer').glob('*.py')),
        ROOT/'repro/program_learning/proposals.py',ROOT/'repro/skill_learning/engine.py']
    return {'execution':execution_implementation(),'control_files':{p.relative_to(ROOT).as_posix():sha(p) for p in files}}


def task_contract(task):
    path=ROOT/'runs/program-learning-preflight-v1-20261112'/f'{task}_r0_repeat0/prompt.txt'
    source=path.read_text(encoding='utf-8');card=source.split('# Task card',1)[1]
    instruction=next(line.split(': ',1)[1] for line in card.splitlines() if line.startswith('- task instruction (authoritative):'))
    success=next(line.split(': ',1)[1] for line in card.splitlines() if line.startswith('- success means:'))
    family='ecm' if task in ('ECMReach','MisOrient','StaticTrack','ActiveTrack') else 'psm'
    interface='# API reference'+source.split('# API reference',1)[1].split('# Operating knowledge:',1)[0].split('# Task card',1)[0]
    return {'interface':family,'instruction':instruction,'success':success},interface,path


def prepare(out):
    ap=ROOT/'results/diagnosis-operator-factorial-v1-20261112/final-audit.json';audit=read(ap);prior=ROOT/PRIOR
    if not audit['audit_valid'] or not audit['complete_valid'] or sha(prior/'results.json')!=audit['results_sha256']:raise ValueError('prior factorial audit differs')
    history_audit=ROOT/'results/operator-learning-pilot-v1-20261112/final-audit.json';h=read(history_audit)
    if not h['complete_valid'] or h['results_sha256']!=sha(ROOT/HISTORY/'results.json'):raise ValueError('historical audit differs')
    out.mkdir(parents=True,exist_ok=False)
    pm=verify_seal(read(prior/'manifest.json'));cases=[c for c in pm['cases'] if c['split']=='evaluation']
    parents={};cards={};interfaces={};external={}
    for i in sorted({c['program'] for c in cases}):
        parent=read(prior/'parents'/f'{i}.json');validate_program(parent);parents[f'p{i}']=parent
        write_new(out/'parents'/f'{i}.json',parent)
        card,interface,path=task_contract(parent['task']);cards[parent['task']]=card;external[path.relative_to(ROOT).as_posix()]=sha(path)
        if card['interface'] in interfaces and interfaces[card['interface']]!=interface:raise ValueError('public interface differs across task prompts')
        interfaces[card['interface']]=interface
    history=read(ROOT/HISTORY/'learner-view.json');operators=read(prior/'initial-operators.json')['operators']
    memory=build_memory(operators,history['verified_examples'])
    write_new(out/'memory.json',memory);write_new(out/'task-contracts.json',cards);write_new(out/'interfaces.json',interfaces)
    for rel in (HISTORY+'/learner-view.json',PRIOR+'/initial-operators.json',PRIOR+'/manifest.json',PRIOR+'/results.json',PRIOR+'/matrices/evaluation/original.json',HISTORY+'/results.json'):
        external[rel]=sha(ROOT/rel)
    external[ap.relative_to(ROOT).as_posix()]=sha(ap);external[history_audit.relative_to(ROOT).as_posix()]=sha(history_audit)
    batches=[];sizes=[]
    for arm in ARMS:
        for bi,indices in enumerate(BATCHES):
            keys=[f'p{i}' for i in indices];label=f'{arm}/batch{bi}';selected={key:parents[key] for key in keys}
            v=view(arm,selected,interfaces,cards,memory);t=tool(keys)
            path=out/'planned'/label;write_new(path/'view.json',v);write_new(path/'tool.json',t)
            raw=request_bytes([{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(v,ensure_ascii=False)}],t)
            if len(raw)>128000:raise ValueError('model request exceeds fixed byte limit')
            (path/'request.json').write_bytes(raw);sizes.append(len(raw));batches.append({'arm':arm,'batch':bi,'label':label,'targets':keys,'request_sha256':sha(path/'request.json')})
    inputs={p.relative_to(out).as_posix():sha(p) for p in out.rglob('*.json')}
    m=seal({'schema':'repair-transfer-controls-v1','implementation':implementation(),'inputs':inputs,'external_inputs':external,'cases':cases,'batches':batches,
        'prior_audit':{'path':ap.relative_to(ROOT).as_posix(),'sha256':sha(ap)},'prior_study':PRIOR,'arms':list(ARMS),
        'limits':{'rollout':480,'model_call':12},'per_arm_limits':{'rollout':160,'model_call':4},'budget_owner':'repair_transfer_controls_v1',
        'workers':2,'model_workers':2,'watchdog_s':150,'model_timeout_s':75,'proposal_timeout_s':300,
        'notes':['Post-result control extension. Researchers have seen the prior results; target outcomes are never shown to any proposal model.',
            'Each arm has four calls and ten targets in frozen batches of 3,3,2,2. Calls are independent; no target execution occurs until all twelve finish.',
            'direct receives target source, public API and task contract. text_guidance retrieves model-generated explanations/boundaries plus short code patterns from the shared initial operator library.',
            'text_guidance is a retrieval-as-guidance adaptation with snippets, not a pure-prose baseline or complete ASPIRE reproduction.',
            'code_retrieval retrieves two historical verified full before/after programs and their original/repaired native outcomes.',
            'Retrieval uses public method-name Jaccard overlap, excluding state, top three positive matches and lexical tie-break; no task identity or evaluation feedback.',
            'Both memories derive from the same historical example lineage, but differ in representation and prior compression cost; those histories remain separately disclosed.',
            'All outputs can change full native programs. Candidate validity is checked per target; invalid targets or entire failed requests execute original fallback with explicit provenance.',
            'No outcome-based selection or retries. Every generated/fallback arm runs all 160 cases, including failures.',
            'Reuse the exact audited original 160 cases for paired comparison. They are shared historical physical evidence, not 160 new attempts per arm.',
            'Ten tasks x ten clean seeds plus six manipulation tasks x ten strong seeds. Seeds match prior factorial for paired comparisons; they are not researcher-unseen.',
            'Equal call ceilings do not imply equal token cost or equal total prior learning cost. All actual costs and invalid generations are reported.',
            'Generation is per target program and amortized over its scenes; it is not an online model call for every episode.',
            'Curves for one through four batches may reuse unchanged original-case evidence; reused rows must never be counted as additional physical attempts.',
            'These controls complete a missing comparison, not the monitor adaptive-counterexample or continual-skill studies.']})
    write_new(out/'manifest.json',m);print(json.dumps({'prepared':True,'sha256':m['sha256'],'request_bytes_min':min(sizes),'request_bytes_max':max(sizes),'limits':m['limits']}),flush=True)


def generation(out,m,batch,ledger,key):
    label=batch['label'];parents={p:read(out/'parents'/(p[1:]+'.json')) for p in batch['targets']};v=read(out/'planned'/label/'view.json');t=tool(batch['targets'])
    submitted,ref=request(out,m,label,SYSTEM,t,v,lambda x:validate_submission(x,parents),ledger,key)
    if (out/'search'/label/'proposal/request.body.json').read_bytes()!=(out/'planned'/label/'request.json').read_bytes():raise ValueError('frozen request differs')
    apps={}
    for pid,parent in parents.items():
        target=submitted['targets'][pid] if submitted else None
        if target and target['status']=='valid_candidate':app={'status':'generated','program':candidate_program(parent,target['candidate'],ref),'proposal_ref':ref,'target':pid}
        else:app={'status':'original_fallback','program':parent,'proposal_ref':ref,'target':pid,
            'reason':'individual_candidate_rejected' if submitted else 'request_rejected_or_failed','error_type':target['error_type'] if target else None}
        write_new(out/'applications'/batch['arm']/(pid+'.json'),app);apps[pid]={'path':f'applications/{batch["arm"]}/{pid}.json','sha256':sha(out/'applications'/batch['arm']/(pid+'.json')),'status':app['status']}
    record={'batch':batch,'proposal_ref':ref,'applications':apps}
    write_new(out/'generation'/label/'record.json',record);print(json.dumps({'generated_batch':label,'statuses':{p:a['status'] for p,a in apps.items()}}),flush=True)
    return record


def dispatch(out):
    m=verify_seal(read(out/'manifest.json'))
    if m['implementation']!=implementation():raise ValueError('implementation drift')
    for p,h in m['inputs'].items():
        if sha(out/p)!=h:raise ValueError('input drift')
    for p,h in m['external_inputs'].items():
        if sha(ROOT/p)!=h:raise ValueError('external evidence drift')
    if json.loads(subprocess.check_output(['git','show','origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()],cwd=ROOT))!=m:raise ValueError('publish before execution')
    ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner'],create=True)
    key=Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    with suite_lock(out):
        with ThreadPoolExecutor(max_workers=m['model_workers']) as pool:records=list(pool.map(lambda b:generation(out,m,b,ledger,key),m['batches']))
        plan={'generation_records':{r['batch']['label']:sha(out/'generation'/r['batch']['label']/'record.json') for r in records},'all_proposals_completed_before_evaluation':True}
        write_new(out/'evaluation-plan.json',plan)
        baseline=read(ROOT/m['prior_study']/'matrices/evaluation/original.json');scores={}
        for arm in ARMS:
            apps={i:read(out/'applications'/arm/f'p{i}.json') for i in sorted({c['program'] for c in m['cases']})}
            def job(c):
                row=execute_one(out,m,c,'evaluation/'+arm,apps[c['program']]['program'],None,ledger)
                if baseline[c['id']]['valid'] and row['valid']:pair_check(baseline[c['id']]['result'],row['result'])
                return c['id'],row
            with ThreadPoolExecutor(max_workers=m['workers']) as pool:rows=dict(pool.map(job,m['cases']))
            write_new(out/'matrices/evaluation'/(arm+'.json'),rows);scores[arm]=fitness(rows,baseline)
        report={'schema':'repair-transfer-controls-results-v1','status':'finished','manifest_sha256':m['sha256'],'scores':scores,
            'evaluation_plan_sha256':sha(out/'evaluation-plan.json'),'budget':ledger.summary(),'notes':m['notes']}
        write_new(out/'results.json',report);print(json.dumps({'finished':True,'scores':scores}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',action='store_true');a=p.parse_args();out=a.out.resolve()
    if not out.is_relative_to(ROOT):raise ValueError('output outside repository')
    dispatch(out) if a.run else prepare(out)


if __name__=='__main__':main()
