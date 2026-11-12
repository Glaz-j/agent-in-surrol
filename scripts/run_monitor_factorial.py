"""Native A/B/independent-stack/joint search with paid multi-action evidence.

Frozen development, calibration and 120-case PSM transfer evaluation. This
study does not complete the separate diagnosis, skill-learning or ECM studies.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.monitor_factorial.learning import reward,fitness,choose,archive,fit_values,learned_policy,calibrate
from repro.monitor_factorial.proposal import SYSTEM,TOOL,validate_population
from repro.monitor_evolution.checkpoints import compile_boundaries
from repro.monitor_evolution.transport import public_cells
from repro.monitor_learning.learning import runtime_valid
from repro.program_learning.artifacts import read,write_new,sha,digest,seal,verify_seal,original_program
from repro.program_learning.analysis import python_cells
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes,propose
from repro.paired.process_watchdog import run_process
from repro.paired.suite import suite_lock
from scripts.run_monitor_runtime_preflight import implementation as prior_implementation,pair_check,NOOP

PROGRAMS=(('NeedlePick',1),('PegTransfer',0),('BiPegTransfer',2),('NeedleReach',0),('GauzeRetrieve',0),('NeedleRegrasp',0))
PRIOR='runs/monitor-learning-pilot-v1-20261112/proposals/round0/submission.json'
NONE={'kind':'none','max_model_calls':0}
FIXED={'kind':'fixed','action':'check','max_model_calls':0}


def implementation():
    prior=prior_implementation()
    paths=[Path(__file__).resolve(),*sorted((ROOT/'repro/monitor_factorial').glob('*.py')),
        *sorted((ROOT/'repro/monitor_continuation').glob('*.py'))]
    prior['factorial_files']={p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    return prior


def prepare(out):
    out.mkdir(parents=True,exist_ok=False);cases=[]
    pairs=read(ROOT/PRIOR)['pairs']
    pair=next(p for p in pairs if p['id']=='proactive_caps_live_delivery_correction')
    write_new(out/'seed-pair.json',pair)
    sources=[]
    for i,(task,source) in enumerate(PROGRAMS):
        parent=original_program(source,task);write_new(out/'parents'/f'{i}.json',parent)
        if i<3:sources.append([c['code'] for c in python_cells(parent['responses'])])
        for split,seeds,conditions in (
            ('development',(1050,),('clean','attenuation_long','attenuation_strong','position6')),
            ('calibration',(1052,),('clean','attenuation_strong')),
            ('evaluation',tuple(range(1060,1070)),('clean','attenuation_strong'))):
            if i>=3 and split!='evaluation':continue
            for seed in seeds:
                for condition in conditions:
                    cases.append({'id':f'{split}-p{i}-s{seed}-{condition}','split':split,'program':i,
                        'task':task,'source':source,'seed':seed,'condition':condition,'cluster':f'p{i}-s{seed}'})
    api_path=ROOT/'runs/program-learning-diagnosis-pilot-v1-20261112/input-0/learner-view.json'
    api=read(api_path)['native_interface_and_task'].split('# Task card')[0]
    write_new(out/'training-context.json',{'api_reference':api,'source_programs':sources,
        'seed_pair':pair,'objective':'Native completion versus all physical, observation and model inference costs.'})
    inputs={p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*.json'))}
    m=seal({'schema':'monitor-factorial-v1','cases':cases,'inputs':inputs,'implementation':implementation(),
        'prior':{'path':PRIOR,'sha256':sha(ROOT/PRIOR),'selection':'best published pair from prior component pilot'},
        'api_source':{'path':api_path.relative_to(ROOT).as_posix(),'sha256':sha(api_path)},
        'limits':{'model_call':650,'rollout':2700},'budget_owner':'monitor_factorial_v1','workers':4,
        'watchdog_s':150,'model_timeout_s':75,'proposal_timeout_s':300,'rounds':2,'pairs_per_round':2,
        'checkpoint_cap_per_case':4,'model_probes_per_pair':3,'thresholds':[-.03,0.,.03],
        'selection':'eligible max valid successes; min regressions versus original development; max utility; lexical',
        'checkpoint_selection':'all reachable allowed cells considered; take first discrepancy-priority point, then farthest index coverage until four; models choose one per program, failed controls first',
        'notes':[
            'Seed pair and its historical learning cost are shared prior input, not a new discovery.',
            'A and joint have two requests of two candidates each and identical acquisition caps. Actual consumption can differ and is reported.',
            'A collects paired action evidence but never fits or sees B during search. Its auxiliary rollouts use fixed periodic checks; selection uses fixed checks.',
            'Joint fits B for each candidate and feeds learned deployment outcomes back to the next proposal; selection uses learned outcomes.',
            'B-only fits seed evidence. Stack fits selected A evidence only after A selection is written; no further A updates.',
            'Every probe reexecutes full Python from paired initial conditions, paying prefix and suffix costs. No physics-only restoration.',
            'Calibration compares three thresholds against fixed checks, requiring empirical zero added failures. This is not a safety guarantee.',
            '120 evaluation cases: six PSM programs x ten scenes x clean/strong. Three program families are learner-held-out; researcher exposure remains.',
            'Source-program variation, ECM tasks, adaptive perturbation search and other environments remain separate required evidence.',
            'Proposal rejection, compilation failure, invalid episodes and unknown costs stay in results; no automatic request or output-repair retries.',
            'Frozen physical conditions provide realizable counterexamples; this pilot does not claim learned adversarial disturbance synthesis.',
            'Only public features enter allocation. No task/source/seed/condition identity or host diagnostic state enters learned decisions.',
            'Utility includes model request seconds, tokens, actions and queries. Raw wall time and costs are also retained.',
            'A learned action-value model estimates combined intervention effects, not pure information value.'
        ]})
    write_new(out/'manifest.json',m)
    print(json.dumps({'prepared':True,'sha256':m['sha256'],'cases':{s:sum(c['split']==s for c in cases) for s in ('development','calibration','evaluation')}}))


def execute_one(out,m,c,label,program,policy,ledger):
    dest=out/label/c['id'];case={'id':dest.relative_to(out).as_posix(),'seed':c['seed'],'condition':c['condition']}
    claim=ledger.claim('rollout',digest({'program':program['sha256'],'case':case,'policy':policy}))
    path=dest.parent/(dest.name+'-job.json')
    write_new(path,{'program':program,'case':case,'policy':policy,'implementation':m['implementation'],
        'manifest_sha256':m['sha256'],'claim':claim,'out':dest.relative_to(ROOT).as_posix(),
        'budget_path':(out/'budget').relative_to(ROOT).as_posix(),'budget_limits':m['limits'],
        'budget_owner':m['budget_owner'],'model_timeout_s':m['model_timeout_s']})
    process=run_process([sys.executable,'-m','repro.monitor_factorial.episode','--job',str(path)],ROOT,dest/'process.log',m['watchdog_s'])
    write_new(dest/'process.json',process)
    result=read(dest/'result.json') if (dest/'result.json').exists() else None
    valid=runtime_valid(dest,result,process)
    models=[read(p) for p in sorted((dest/'allocation/models').glob('*/result.json'))]
    model_wall=sum(r['wall_s'] for r in models) if result and len(models)==result['model_calls'] else None
    receipt={'job_sha256':sha(path),'process_sha256':sha(dest/'process.json'),
        'result_sha256':sha(dest/'result.json') if result else None,'valid':valid,
        'model_result_hashes':{p.relative_to(dest).as_posix():sha(p) for p in sorted((dest/'allocation/models').glob('*/result.json'))}}
    write_new(dest/'receipt.json',receipt)
    ledger.settle(claim,status=('completed' if result['success'] else 'task_failure') if valid else 'runtime_error',
        evidence_sha256=sha(dest/'receipt.json'),costs={
            'env_steps':result.get('env_steps') if result else None,
            'public_state_queries':result.get('public_state_queries') if result else None,
            'episode_wall_s_including_model_wait':result.get('total_wall_s') if result else None})
    print(json.dumps({'label':label,'case':c['id'],'valid':valid,'success':result.get('success') if result else None}),flush=True)
    return {'result':result,'valid':valid,'receipt':receipt,'model_wall_s':model_wall,
        'result_path':(dest/'result.json').relative_to(out).as_posix()}


def matrix(out,m,cases,label,pair,policy,ledger,ref=None):
    plans={};rows={}
    for i in sorted({c['program'] for c in cases}):
        parent=read(out/'parents'/f'{i}.json')
        try:
            app={'program':parent} if pair is None else compile_boundaries(parent,pair,ref or {'label':label})
            plans[i]=app['program']
        except Exception as exc:app={'error_type':type(exc).__name__}
        write_new(out/'applications'/label/f'{i}.json',app)
    def job(c):return c['id'],execute_one(out,m,c,label,plans[c['program']],policy,ledger)
    for c in cases:
        if c['program'] not in plans:rows[c['id']]={'valid':False,'result':None,'model_wall_s':None,'compilation_error':True}
    with ThreadPoolExecutor(max_workers=m['workers']) as pool:
        rows.update(dict(pool.map(job,[c for c in cases if c['program'] in plans])))
    rows={c['id']:rows[c['id']] for c in cases}
    write_new(out/'matrices'/(label+'.json'),rows);return rows


def points(out,row):
    if not row['valid']:return []
    return [read(p)['checkpoint'] for p in sorted(((out/row['result_path']).parent/'allocation/decisions').glob('*.json'))]


def priority(p):return 0 if p['features'][3] and not p['features'][4] else 1 if not p['features'][0] else 2


def select_points(all_points,cap):
    candidates=[p for p in all_points if p['allowed'] and p['remaining']>=6]
    if not candidates:return []
    chosen=[min(candidates,key=lambda p:(priority(p),p['index']))]
    while len(chosen)<min(cap,len(candidates)):
        remaining=[p for p in candidates if p not in chosen]
        chosen.append(min(remaining,key=lambda p:(-min(abs(p['index']-q['index']) for q in chosen),priority(p),p['index'])))
    return sorted(chosen,key=lambda p:p['index'])


def sample(out,c,action,point,control,probe,pid):
    if not control['valid'] or not probe['valid']:return None,'invalid_execution'
    pair_check(control['result'],probe['result'])
    found=[p for p in points(out,probe) if p['index']==point['index']]
    if len(found)!=1 or found[0]!=point:raise ValueError('paired pre-intervention state differs')
    pd=(out/probe['result_path']).parent
    decision=read(pd/'allocation/decisions'/f'{point["index"]:03d}.json')
    if decision['action']!=action:return None,'intervention_not_selected'
    left=read((out/control['result_path']).parent/'actions.json');right=read(pd/'actions.json')
    if [x['applied'] for x in left[:point['step']]]!=[x['applied'] for x in right[:point['step']]]:raise ValueError('paired action prefix differs')
    a,b=reward(control),reward(probe)
    if a is None or b is None:return None,'unknown_cost'
    return {'id':f'{pid}/{c["id"]}/{point["index"]}/{action}','cluster':c['cluster'],'action':action,
        'features':point['features'],'value':b-a,'evidence_sha256':digest({'control':control['receipt'],'probe':probe['receipt']}),
        'control_result_path':control['result_path'],'probe_result_path':probe['result_path']},None


def acquire(out,m,cases,pid,pair,ref,ledger,original,fit):
    base='development/'+pid
    control=matrix(out,m,cases,base+'/none',pair,NONE,ledger,ref)
    always=matrix(out,m,cases,base+'/always',pair,FIXED,ledger,ref)
    selected={c['id']:select_points(points(out,control[c['id']]),m['checkpoint_cap_per_case']) for c in cases}
    write_new(out/'learning'/pid/'checkpoint-selection.json',selected)
    jobs=[]
    for c in cases:
        for point in selected[c['id']]:
            for action in ('check','repair','refresh'):
                if action=='refresh' and point['features'][7]<=.5:continue
                jobs.append((c,point,action))
    for i in range(3):
        candidates=[(c,p) for c in cases if c['program']==i for p in selected[c['id']]]
        if candidates:
            c,p=min(candidates,key=lambda cp:(bool(control[cp[0]['id']]['result']['success']),priority(cp[1]),cp[0]['id'],cp[1]['index']))
            jobs.append((c,p,'model'))
    write_new(out/'learning'/pid/'probe-plan.json',[{'case':c['id'],'point':p,'action':a} for c,p,a in jobs])
    # The compilation is identical to the none control; probes use the same artifact.
    def run_probe(job):
        c,p,a=job;app=read(out/'applications'/base/'none'/f'{c["program"]}.json')
        label=base+f'/probe-{p["index"]}-{a}'
        row=execute_one(out,m,c,label,app['program'],{'kind':'probe','checkpoint':p['index'],'action':a,'max_model_calls':int(a=='model')},ledger)
        item,reason=sample(out,c,a,p,control[c['id']],row,pid)
        return {'case':c['id'],'checkpoint':p['index'],'action':a,'row':row,'sample':item,'excluded_reason':reason}
    with ThreadPoolExecutor(max_workers=m['workers']) as pool:probes=list(pool.map(run_probe,jobs))
    write_new(out/'learning'/pid/'probe-results.json',probes)
    samples=[p['sample'] for p in probes if p['sample'] is not None]
    write_new(out/'learning'/pid/'samples.json',samples)
    model=fit_values(samples) if fit else None
    if fit:write_new(out/'learning'/pid/'value-model.json',model)
    policy=learned_policy(model) if fit else {'kind':'periodic','max_model_calls':0}
    aux=matrix(out,m,cases,base+'/aux',pair,policy,ledger,ref)
    record={'pair':pair,'ref':ref,'pid':pid,'none':control,'always':always,'aux':aux,'model':model,
        'always_score':fitness(always,original),'aux_score':fitness(aux,original),
        'aux_kind':'learned' if fit else 'periodic','samples_path':f'learning/{pid}/samples.json'}
    write_new(out/'learning'/pid/'record.json',record)
    print(json.dumps({'candidate':pid,'samples':len(samples),'always':record['always_score'],'aux':record['aux_score']}),flush=True)
    return record


def feedback(out,records,branch):
    views=[]
    for record in records.values():
        rows=record['aux'] if branch=='joint' else record['always']
        ordered=sorted(rows,key=lambda k:(bool(rows[k]['valid'] and rows[k].get('result') and rows[k]['result']['success']),k))
        examples=[]
        for k in ordered[:2]:
            row=rows[k];example={'valid':row['valid'],'native_success':row['result']['success'] if row.get('result') else False}
            if row.get('result_path'):
                d=(out/row['result_path']).parent
                if (d/'native_runtime/messages.json').exists():
                    messages=read(d/'native_runtime/messages.json')
                    public=[v['content'] for v in messages if v.get('role')=='tool']
                    example.update(public_feedback=[v[-2500:] for v in public[-2:]],feedback_truncated=True)
                app=read(d/'program.json');example['executed_source']=public_cells(app)
            examples.append(example)
        v={'pair':record['pair'],'fixed_score':record['always_score'],'counterexamples':examples}
        samples=read(out/record['samples_path'])
        v['paired_interventions']=[{k:s[k] for k in ('action','features','value')} for s in sorted(samples,key=lambda s:(s['value'],s['id']))[:4]]
        if branch=='joint':v.update(allocation_model=record['model'],learned_score=record['aux_score'])
        views.append(v)
    return views


def dispatch(out):
    m=verify_seal(read(out/'manifest.json'))
    if m['implementation']!=implementation():raise ValueError('implementation drift')
    for p,h in m['inputs'].items():
        if sha(out/p)!=h:raise ValueError('input drift')
    for key in ('prior','api_source'):
        if sha(ROOT/m[key]['path'])!=m[key]['sha256']:raise ValueError('historical source drift')
    if json.loads(subprocess.check_output(['git','show','origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()],cwd=ROOT))!=m:
        raise ValueError('publish protocol before execution')
    ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner'],create=True)
    key=Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    splits={s:[c for c in m['cases'] if c['split']==s] for s in ('development','calibration','evaluation')}
    dev=splits['development'];seed=read(out/'seed-pair.json')
    with suite_lock(out):
        original=matrix(out,m,dev,'parity/original',None,None,ledger)
        noop=matrix(out,m,dev,'parity/noop',NOOP,NONE,ledger)
        for c in dev:
            a,b=original[c['id']],noop[c['id']]
            if not a['valid'] or not b['valid']:raise RuntimeError('native parity invalid')
            pair_check(a['result'],b['result'])
            for f in ('success','env_steps','public_state_queries'):
                if a['result'][f]!=b['result'][f]:raise ValueError('native parity outcome/cost mismatch')
            for f in ('actions.json','final_state.json'):
                if read((out/a['result_path']).parent/f)!=read((out/b['result_path']).parent/f):raise ValueError('native parity physical mismatch')
        write_new(out/'parity.json',{'valid':True,'episodes':24})
        common=acquire(out,m,dev,'seed',seed,m['prior'],ledger,original,True)
        branches={}
        for branch in ('A','joint'):
            records={'seed':common}
            for rnd in range(m['rounds']):
                # Entire A view is assembled through a path which omits learned scores/models.
                view={'branch':branch,'round':rnd,'training':read(out/'training-context.json'),
                    'candidate_feedback':feedback(out,records,branch)}
                write_new(out/'search'/branch/f'view-{rnd}.json',view)
                raw=request_bytes([{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],TOOL)
                if len(raw)>128000:raise ValueError('frozen request cap exceeded')
                pd=out/'search'/branch/f'proposal-{rnd}'
                result=propose(raw,TOOL,pd,ledger,lambda v:validate_population(v,used_ids=[r['pair']['id'] for r in records.values()]),
                    api_key=key,timeout_s=m['proposal_timeout_s'])
                if result['status']!='valid_proposal':continue
                ref={'path':(pd/'submission.json').relative_to(ROOT).as_posix(),'sha256':sha(pd/'submission.json')}
                for pair in read(pd/'submission.json')['pairs']:
                    pid=f'{branch}/{pair["id"]}'
                    records[pair['id']]=acquire(out,m,dev,pid,pair,ref,ledger,original,branch=='joint')
            score_key='always_score' if branch=='A' else 'aux_score'
            scores={k:r[score_key] for k,r in records.items()};selected=choose(scores)
            write_new(out/'search'/branch/'selection.json',{'selected':selected,'scores':scores,'pareto_archive':archive(scores)})
            if selected is None:
                write_new(out/'results.json',{'status':'no_eligible_'+branch,'budget':ledger.summary()});return
            branches[branch]=records[selected]
        # The A selection is immutable before stack fitting; A never receives this model.
        a=branches['A'];joint=branches['joint']
        stack_model=fit_values(read(out/a['samples_path']))
        write_new(out/'stack-fit.json',{'A_selection_sha256':sha(out/'search/A/selection.json'),'model':stack_model,
            'source_samples_sha256':sha(out/a['samples_path'])})
        learned={'B':(common,common['model']),'stack':(a,stack_model),'joint':(joint,joint['model'])}
        calibrated={}
        for name,(record,model) in learned.items():
            cases=splits['calibration'];pair=record['pair'];ref=record['ref']
            baseline=matrix(out,m,cases,f'calibration/{name}/fixed',pair,FIXED,ledger,ref)
            options={t:matrix(out,m,cases,f'calibration/{name}/t{t}',pair,learned_policy(model,t),ledger,ref) for t in m['thresholds']}
            decision=calibrate(options,baseline);write_new(out/'calibration'/name/'selection.json',decision)
            calibrated[name]=FIXED if decision['threshold'] is None else learned_policy(model,decision['threshold'])
        plans={'original':(None,None,None),'seed_fixed':(seed,FIXED,m['prior']),
            'A':(a['pair'],FIXED,a['ref']),**{name:(r['pair'],calibrated[name],r['ref']) for name,(r,model) in learned.items()},
            'threshold':(joint['pair'],{'kind':'threshold','max_model_calls':0},joint['ref']),
            'periodic':(joint['pair'],{'kind':'periodic','max_model_calls':0},joint['ref']),
            'direct_replan':(joint['pair'],{'kind':'direct_replan','max_model_calls':1},joint['ref'])}
        write_new(out/'evaluation-plan.json',{k:{'pair':v[0],'policy':v[1],'ref':v[2]} for k,v in plans.items()})
        evaluation={}
        for name,(pair,policy,ref) in plans.items():
            evaluation[name]=matrix(out,m,splits['evaluation'],f'evaluation/{name}',pair,policy,ledger,ref)
            write_new(out/'checkpoints'/f'evaluation-{name}.json',{'score':fitness(evaluation[name],evaluation['original']),
                'budget':ledger.summary()})
        result={'status':'finished','manifest_sha256':m['sha256'],
            'scores':{k:fitness(v,evaluation['original']) for k,v in evaluation.items()},'budget':ledger.summary(),'notes':m['notes']}
        write_new(out/'results.json',result);print(json.dumps({'finished':True,'scores':result['scores']}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',action='store_true')
    args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT):raise ValueError('output outside repository')
    dispatch(out) if args.run else prepare(out)


if __name__=='__main__':main()
