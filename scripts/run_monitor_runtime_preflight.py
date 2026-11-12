"""Physical parity and real online intervention paths before factorial search.

This validates five runtime actions, not an A/B study or a learned allocator.
The later factorial experiment must fit separate and joint learners explicitly.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.monitor_evolution.checkpoints import compile_boundaries
from repro.monitor_learning.learning import runtime_valid
from repro.program_learning.artifacts import read,write_new,sha,seal,verify_seal,digest,original_program
from repro.program_learning.protocol import runtime_identity
from repro.program_learning.budget import BudgetLedger
from repro.paired.process_watchdog import run_process
from repro.paired.suite import suite_lock

PROGRAMS=(('NeedlePick',1),('PegTransfer',0),('BiPegTransfer',2))
PRIOR='runs/monitor-learning-pilot-v1-20261112/proposals/round0/submission.json'
NOOP={'id':'noop','rationale':'native boundary parity','failure_boundary':'no intervention','policy_rules':[],
    'monitor_expression':'False','repair_body':'return result'}
FIELDS=('initial_scene_sha256','initial_observation_sha256','initial_images','trajectory_seed','trajectory_sha256','scenario_sha256')


def implementation():
    paths=[Path(__file__).resolve(),*sorted((ROOT/'repro/monitor_evolution').glob('*.py'))]
    paths+=[ROOT/p for p in ('repro/monitor_learning/compiler.py','repro/monitor_learning/proposal.py','repro/monitor_learning/learning.py',
        'repro/program_learning/proposals.py','repro/program_learning/diagnosis.py','repro/program_learning/analysis.py',
        'repro/program_learning/budget.py','repro/operator_learning/edits.py','repro/operator_learning/proposal.py',
        'repro/repair/candidate.py','repro/repair/generation.py')]
    return {'native':runtime_identity(),'runtime_files':{p.relative_to(ROOT).as_posix():sha(p) for p in paths}}


def prepare(out):
    out.mkdir(parents=True,exist_ok=False)
    prior=read(ROOT/PRIOR);pair=prior['pairs'][0]
    ref={'path':PRIOR,'sha256':sha(ROOT/PRIOR)};cases=[];inputs={}
    write_new(out/'seed-pair.json',pair);inputs['seed-pair.json']=sha(out/'seed-pair.json')
    for i,(task,source) in enumerate(PROGRAMS):
        parent=original_program(source,task)
        variants={'original':{'program':parent},'noop':compile_boundaries(parent,NOOP,{'kind':'native_boundary_parity'}),
            'seed':compile_boundaries(parent,pair,ref)}
        for name,artifact in variants.items():
            p=out/'programs'/f'{i}-{name}.json';write_new(p,artifact);inputs[p.relative_to(out).as_posix()]=sha(p)
        for seed in (1040,1041):
            for condition in ('clean','attenuation_strong'):
                cases.append({'id':f'program{i}-scene{seed}-{condition}','program':i,'task':task,'source':source,
                    'seed':seed,'condition':condition})
    manifest=seal({'schema':'monitor-runtime-preflight-v2','cases':cases,'inputs':inputs,'prior':ref,
        'implementation':implementation(),'limits':{'model_call':3,'rollout':67},'workers':4,
        'model_timeout_s':75,'watchdog_s':150,'budget_owner':'monitor_runtime_preflight_v2',
        'checkpoint_selection':'first eligible closed-jaw cached-not-holding; else first eligible unreached move; else last eligible; require at least 6 remaining steps',
        'model_case_selection':'one case per program, prefer control failure then checkpoint priority then lexical case id; no eligible case means no request',
        'notes':['Native original versus no-op boundary parity on all 12 cases before any model call.',
            'All native source cells remain in the same Python namespace. Interventions happen at cell boundaries, not inside arbitrary Python stacks.',
            'Intervention arms reuse one already published generated policy/monitor pair. Its historical proposal cost is not newly incurred.',
            'Continue uses emitted cached state; check pays for selected-arm state; refresh pays for both arms when available.',
            'Repair invokes generated local repair with cached state; model requests a validated local function body and then resumes the pending source cells.',
            'Model attempts, including invalid responses and timeouts, consume immutable slots. No request or output repair retries.',
            'This is an integration experiment, not fitted A/B/stack/joint, cross-task transfer or ECM validation.',
            'Every observed native cell checkpoint is eligible for selection; no fixed first-four checkpoint truncation.',
            'A source/repair Python error aborts the continuation and counts as invalid execution, even if the conversation terminates normally.']})
    write_new(out/'manifest.json',manifest)
    print(json.dumps({'prepared':True,'manifest_sha256':manifest['sha256'],'limits':manifest['limits']}))


def pair_check(a,b):
    for k in FIELDS:
        if k not in a or k not in b or a[k]!=b[k]:raise ValueError('paired state differs: '+k)


def execute_one(out,m,c,label,variant,policy,ledger):
    app=read(out/'programs'/f'{c["program"]}-{variant}.json');program=app['program']
    dest=out/label/c['id'];case={'id':dest.relative_to(out).as_posix(),'seed':c['seed'],'condition':c['condition']}
    claim=ledger.claim('rollout',digest({'program':program['sha256'],'case':case,'policy':policy}))
    path=dest.parent/(dest.name+'-job.json')
    write_new(path,{'program':program,'case':case,'policy':policy,'implementation':m['implementation'],
        'manifest_sha256':m['sha256'],'claim':claim,'out':dest.relative_to(ROOT).as_posix(),
        'budget_path':(out/'budget').relative_to(ROOT).as_posix(),'budget_limits':m['limits'],
        'budget_owner':m['budget_owner'],'model_timeout_s':m['model_timeout_s']})
    process=run_process([sys.executable,'-m','repro.monitor_evolution.episode','--job',str(path)],ROOT,dest/'process.log',m['watchdog_s'])
    write_new(dest/'process.json',process)
    result=read(dest/'result.json') if (dest/'result.json').exists() else None
    valid=runtime_valid(dest,result,process)
    receipt={'job_sha256':sha(path),'process_sha256':sha(dest/'process.json'),
        'result_sha256':sha(dest/'result.json') if result else None,'valid':valid}
    write_new(dest/'receipt.json',receipt)
    costs={'env_steps':result.get('env_steps') if result else None,'public_state_queries':result.get('public_state_queries') if result else None,
        'episode_wall_s_including_model_wait':result.get('total_wall_s') if result else None}
    ledger.settle(claim,status=('completed' if result['success'] else 'task_failure') if valid else 'runtime_error',evidence_sha256=sha(dest/'receipt.json'),costs=costs)
    print(json.dumps({'label':label,'case':c['id'],'valid':valid,'success':result.get('success') if result else None,
        'model_calls':result.get('model_calls') if result else None}),flush=True)
    return {'result':result,'receipt':receipt,'valid':valid,'result_path':(dest/'result.json').relative_to(out).as_posix()}


def matrix(out,m,cases,label,variant,policies,ledger):
    def job(c):return c['id'],execute_one(out,m,c,label,variant,policies[c['id']],ledger)
    with ThreadPoolExecutor(max_workers=m['workers']) as pool:rows=dict(pool.map(job,cases))
    write_new(out/'matrices'/(label+'.json'),rows);return rows


def select_checkpoint(out,row):
    if not row['valid']:return None
    decisions=sorted(((out/row['result_path']).parent/'allocation/decisions').glob('*.json'))
    choices=[]
    for path in decisions:
        p=read(path)['checkpoint']
        if not p['allowed'] or p['remaining']<6:continue
        priority=0 if p['features'][3] and not p['features'][4] else 1 if not p['features'][0] else 2
        choices.append((priority,p['index'] if priority<2 else -p['index'],p))
    if not choices:return None
    priority,_,p=min(choices,key=lambda x:x[:2])
    return {'checkpoint':p['index'],'priority':priority,'point':p,'control_result_sha256':sha(out/row['result_path'])}


def dispatch(out):
    m=verify_seal(read(out/'manifest.json'))
    if m['implementation']!=implementation():raise ValueError('runtime implementation drift')
    for p,h in m['inputs'].items():
        if sha(out/p)!=h:raise ValueError('frozen input changed')
    if sha(ROOT/m['prior']['path'])!=m['prior']['sha256']:raise ValueError('prior proposal changed')
    if json.loads(subprocess.check_output(['git','show','origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()],cwd=ROOT))!=m:
        raise ValueError('publish protocol before execution')
    ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner'],create=True)
    cases=m['cases'];none={c['id']:{'kind':'none','max_model_calls':0} for c in cases}
    with suite_lock(out):
        original=matrix(out,m,cases,'original','original',{c['id']:None for c in cases},ledger)
        noop=matrix(out,m,cases,'noop','noop',none,ledger)
        for c in cases:
            a=original[c['id']];b=noop[c['id']]
            if not a['valid'] or not b['valid']:raise RuntimeError('boundary parity execution fault')
            pair_check(a['result'],b['result'])
            for field in ('success','env_steps','public_state_queries'):
                if a['result'][field]!=b['result'][field]:raise ValueError('boundary changes native outcome/cost')
            for name in ('actions.json','final_state.json'):
                if read((out/a['result_path']).parent/name)!=read((out/b['result_path']).parent/name):raise ValueError('boundary changes native physical execution')
        write_new(out/'parity.json',{'complete_valid':True,'episodes':24,'model_calls':0})
        control=matrix(out,m,cases,'control','seed',none,ledger)
        chosen={c['id']:select_checkpoint(out,control[c['id']]) for c in cases}
        write_new(out/'checkpoint-selection.json',chosen)
        eligible=[c for c in cases if chosen[c['id']] is not None]
        rows={'original':original,'noop':noop,'control':control}
        for action in ('check','repair','refresh'):
            selected=[c for c in eligible if action!='refresh' or chosen[c['id']]['point']['features'][7]>.5]
            policies={c['id']:{'kind':'probe','checkpoint':chosen[c['id']]['checkpoint'],'action':action,'max_model_calls':0} for c in selected}
            rows[action]=matrix(out,m,selected,action,'seed',policies,ledger)
        selected=[]
        for program in range(len(PROGRAMS)):
            options=[c for c in eligible if c['program']==program]
            if options:selected.append(min(options,key=lambda c:(bool(control[c['id']]['result']['success']),chosen[c['id']]['priority'],c['id'])))
        write_new(out/'model-selection.json',{'cases':[c['id'] for c in selected],'rule':m['model_case_selection']})
        policies={c['id']:{'kind':'probe','checkpoint':chosen[c['id']]['checkpoint'],'action':'model','max_model_calls':1} for c in selected}
        rows['model']=matrix(out,m,selected,'model','seed',policies,ledger)
        for label,data in rows.items():
            if label in ('original','noop'):continue
            for key,row in data.items():
                if row['valid'] and control[key]['valid']:pair_check(row['result'],control[key]['result'])
        scores={label:{'episodes':len(data),'valid':sum(row['valid'] for row in data.values()),
            'successes':sum(bool(row['result'] and row['result']['success']) for row in data.values()),
            'steps':sum(row['result']['env_steps'] for row in data.values() if row['result']),
            'queries':sum(row['result']['public_state_queries'] for row in data.values() if row['result'])} for label,data in rows.items()}
        result={'schema':'monitor-runtime-preflight-results-v2','status':'finished','manifest_sha256':m['sha256'],
            'scores':scores,'budget':ledger.summary(),'notes':m['notes']}
        write_new(out/'results.json',result)
        print(json.dumps({'finished':True,'scores':scores,'consumed':result['budget']['consumed']}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',action='store_true')
    args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT):raise ValueError('output outside repository')
    dispatch(out) if args.run else prepare(out)


if __name__=='__main__':main()
