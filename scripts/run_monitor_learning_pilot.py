"""Two-round physical policy/monitor search with learned paid-check allocation.

The first PSM pilot has continue versus observe-and-conditionally-repair actions.
Online model escalation, ECM, and independently trained A/B/stack/joint arms
remain separate required work; this pilot does not claim those capabilities.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.monitor_learning.compiler import compile_pair
from repro.monitor_learning.proposal import TOOL,SYSTEM,validate_population
from repro.monitor_learning.learning import events,utility,fit_value,calibration,runtime_valid
from repro.program_learning.artifacts import read,write_new,sha,digest,seal,verify_seal,original_program
from repro.program_learning.analysis import python_cells
from repro.program_learning.protocol import runtime_identity
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes,propose
from repro.paired.process_watchdog import run_process
from repro.paired.suite import suite_lock

PROGRAMS=(('NeedlePick',1),('PegTransfer',0),('BiPegTransfer',2))
NOOP={'id':'noop','rationale':'Instrumentation parity only','failure_boundary':'No monitoring or repair',
    'policy_rules':[],'monitor_expression':'False','repair_body':'return result'}
FIELDS=('initial_scene_sha256','initial_observation_sha256','initial_images','trajectory_seed','trajectory_sha256','scenario_sha256')


def implementation():
    files=[Path(__file__).resolve(),*sorted((ROOT/'repro/monitor_learning').glob('*.py'))]
    files += [ROOT/p for p in ('scripts/run_program_learning_diagnosis_pilot.py','repro/operator_learning/edits.py',
        'repro/operator_learning/proposal.py','repro/program_learning/proposals.py','repro/program_learning/budget.py',
        'repro/program_learning/diagnosis.py','repro/program_learning/analysis.py','repro/repair/candidate.py','repro/repair/generation.py')]
    return {'runtime':runtime_identity(),'monitor_files':{p.relative_to(ROOT).as_posix():sha(p) for p in files}}


def prepare(out):
    out.mkdir(parents=True,exist_ok=False);cases=[];examples=[];source_evidence={}
    prior=ROOT/'runs/program-learning-diagnosis-pilot-v1-20261112'
    for i,(task,source) in enumerate(PROGRAMS):
        parent=original_program(source,task);path=out/'parents'/f'program{i}.json';write_new(path,parent)
        old=read(prior/f'input-{i}/learner-view.json')
        evidence_path=prior/f'input-{i}/learner-view.json'
        source_evidence[evidence_path.relative_to(ROOT).as_posix()]=sha(evidence_path)
        examples.append({'program':[c['code'] for c in python_cells(parent['responses'])],
            'historical_public_failure_feedback':old['observed_tool_outputs'],'native_success':False})
        for split,seeds,conditions in (('development',(1020,),('clean','attenuation_long')),
            ('calibration',(1021,),('clean','attenuation_long')),('evaluation',(1022,1023),('clean','attenuation_strong'))):
            for seed in seeds:
                for condition in conditions:
                    cases.append({'id':f'{split}-{i}-{seed}-{condition}','split':split,'task':task,'source':source,
                        'seed':seed,'condition':condition,'cluster':f'{split}-{i}-{seed}',
                        'program_path':path.relative_to(out).as_posix(),'program_file_sha256':sha(path)})
    api=read(prior/'input-0/learner-view.json')['native_interface_and_task'].split('# Task card')[0]
    view={'round':0,'api_reference':api,'programs_and_failure_evidence':examples,
        'objective':'Improve native completion and monitor decisions under paid queries and physical action attenuation.'}
    write_new(out/'learner-view.json',view)
    raw=request_bytes([{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],TOOL)
    if len(raw)>128000:raise ValueError('request exceeds fixed cap')
    (out/'request-round0.json').write_bytes(raw)
    m=seal({'schema':'monitor-learning-pilot-v1','cases':cases,'rounds':2,'pairs_per_round':2,'probes':[0,1,2,3],
        'model_calls':2,'max_rollouts':276,'workers':4,'watchdog_s':150,'model_timeout_s':300,
        'thresholds':[-.05,0.,.05],'implementation':implementation(),'source_evidence':source_evidence,
        'inputs':{'learner-view.json':sha(out/'learner-view.json'),'request-round0.json':sha(out/'request-round0.json')},
        'selection':'max valid learned-gate development successes, min regressions versus same-policy never, max summed utility, lexical id',
        'feedback':'all pair scores plus up to two native public counterexamples per pair; prefer regressions then failed episodes then costly successes; anonymous example indices; final 3000 characters of the last Python tool output; first 8 events; full evidence remains archived',
        'notes':['PSM move endpoints only; checkpoint indices 0-3 are probed. Unreached/unavailable probes are explicit and excluded from fitting.',
            'Never and each single-checkpoint probe reexecute full Python from paired initial states; no mid-episode reset.',
            'Decision features precede the paid check and contain no task/seed/condition labels. Existing public state is cached.',
            'The fitted value is for observation + generated monitor + conditional repair, not pure information alone.',
            'Probes sharing a scene receive total cluster weight one; repeated conditions of one seed share a cluster.',
            'Calibration uses independent scenes and an empirical no-additional-failure constraint relative to always checking; no safety certificate.',
            'Evaluation compares original, changed policy without checks, always, fixed-threshold, periodic and learned checks.',
            'This component pilot does not provide separately trained A/B/stack/joint, online model escalation, direct replanning or ECM evidence.',
            'All rejected proposals, invalid compilations, physical failures and provider costs are retained.']})
    write_new(out/'manifest.json',m)
    print(json.dumps({'prepared':True,'manifest_sha256':m['sha256'],'request_bytes':len(raw),'max_rollouts':276}))


def execute_one(out,m,c,label,program,ledger):
    dest=out/label/c['id'];case={'id':dest.relative_to(out).as_posix(),'seed':c['seed'],'condition':c['condition']}
    claim=ledger.claim('rollout',digest({'program':program['sha256'],'case':case}))
    job_path=dest.parent/(dest.name+'-job.json')
    write_new(job_path,{'program':program,'case':case,'implementation':m['implementation']['runtime'],
        'manifest_sha256':m['sha256'],'claim':claim,'out':dest.relative_to(ROOT).as_posix()})
    process=run_process([sys.executable,str(ROOT/'scripts/run_program_learning_diagnosis_pilot.py'),
        '--episode-job',str(job_path)],ROOT,dest/'process.log',m['watchdog_s'])
    write_new(dest/'process.json',process)
    result=read(dest/'result.json') if (dest/'result.json').exists() else None
    valid=runtime_valid(dest,result,process)
    trace=[];trace_error=None
    if valid:
        try:trace=events(dest)
        except Exception as exc:trace_error=type(exc).__name__;valid=False
    write_new(dest/'monitor-events.json',{'events':trace,'error':trace_error})
    receipt={'job_sha256':sha(job_path),'process_sha256':sha(dest/'process.json'),
        'result_sha256':sha(dest/'result.json') if result else None,'events_sha256':sha(dest/'monitor-events.json'),'valid':valid}
    write_new(dest/'receipt.json',receipt)
    ledger.settle(claim,status=('completed' if result['success'] else 'task_failure') if valid else 'runtime_error',
        evidence_sha256=sha(dest/'receipt.json'),costs={'env_steps':result.get('env_steps') if result else None,
        'public_state_queries':result.get('public_state_queries') if result else None,'wall_s':result.get('total_wall_s') if result else None})
    print(json.dumps({'label':label,'case':c['id'],'valid':valid,'success':result.get('success') if result else None,
        'checks':sum(e['check'] for e in trace),'repairs':sum(e['repaired'] for e in trace)}),flush=True)
    return {'result':result,'receipt':receipt,'events':trace,'result_path':(dest/'result.json').relative_to(out).as_posix(),'valid':valid}


def matrix(out,m,cases,label,pair,mode,ref,ledger,*,probe=-1,coefficients=None,threshold=0.):
    plans={};rows={}
    for c in cases:
        parent=read(out/c['program_path'])
        if sha(out/c['program_path'])!=c['program_file_sha256']:raise ValueError('parent drift')
        try:
            app={'program':parent} if pair is None else compile_pair(parent,pair,mode,ref,probe=probe,coefficients=coefficients,threshold=threshold)
            plans[c['id']]=app['program']
        except Exception as exc:app={'error_type':type(exc).__name__};rows[c['id']]={'valid':False,'result':None,'events':[],'compilation_error':type(exc).__name__}
        write_new(out/'applications'/label/(c['id']+'.json'),app)
    def job(c):return c['id'],execute_one(out,m,c,label,plans[c['id']],ledger)
    with ThreadPoolExecutor(max_workers=m['workers']) as pool:
        rows.update(dict(pool.map(job,[c for c in cases if c['id'] in plans])))
    # Stable case order keeps feedback request bytes reproducible across workers.
    rows={c['id']:rows[c['id']] for c in cases};write_new(out/'matrices'/(label+'.json'),rows)
    return rows


def pair_check(left,right):
    for key in FIELDS:
        if key not in left or key not in right or left[key]!=right[key]:raise ValueError('paired state mismatch')


def samples_from(out,cases,pid,never,probes):
    samples=[];excluded=[]
    for c in cases:
        base=never[c['id']]
        for index,data in probes.items():
            row=data[c['id']]
            if not base['valid'] or not row['valid']:
                excluded.append({'case':c['id'],'probe':index,'reason':'invalid_execution'});continue
            pair_check(base['result'],row['result'])
            be={e['index']:e for e in base['events']};pe={e['index']:e for e in row['events']}
            if index not in be or index not in pe or not pe[index]['check']:
                excluded.append({'case':c['id'],'probe':index,'reason':'unreached_or_not_allowed'});continue
            if be[index]['features']!=pe[index]['features'] or be[index]['step']!=pe[index]['step']:
                raise ValueError('pre-treatment observable features differ')
            left=read((out/base['result_path']).parent/'actions.json');right=read((out/row['result_path']).parent/'actions.json')
            step=be[index]['step']
            if [x['applied'] for x in left[:step]]!=[x['applied'] for x in right[:step]]:
                raise ValueError('pre-treatment action prefix differs')
            samples.append({'pair_id':f'{pid}/{c["id"]}/{index}','cluster':c['cluster'],
                'features':be[index]['features'],'value':utility(row['result'])-utility(base['result']),
                'evidence_sha256':digest({'never':base['receipt'],'probe':row['receipt']}),
                'original_success':base['result']['success'],'probe_success':row['result']['success'],
                'fired':pe[index]['fired'],'repaired':pe[index]['repaired']})
    return samples,excluded


def summarize(rows,never):
    valid=all(r['valid'] for r in rows.values())
    return {'valid':valid,'successes':sum(bool(r['result'] and r['result']['success']) for r in rows.values()),
        'regressions':sum(bool(never[k]['result'] and never[k]['result']['success'] and (not r['result'] or not r['result']['success'])) for k,r in rows.items()),
        'utility':sum(utility(r['result']) for r in rows.values() if r['result']),
        'checks':sum(e['check'] for r in rows.values() for e in r['events']),
        'repairs':sum(e['repaired'] for r in rows.values() for e in r['events']),
        'failed_without_monitor_flag':sum(bool(r['valid'] and not r['result']['success'] and not any(e['fired'] for e in r['events'])) for r in rows.values()),
        'repair_on_successful_control':sum(bool(never[k]['result'] and never[k]['result']['success'] and any(e['repaired'] for e in r['events'])) for k,r in rows.items())}


def feedback(out,records):
    views=[]
    for pid,record in records.items():
        if 'error' in record:views.append({'pair_id':pid,**record});continue
        candidates=[]
        for case,row in record['learned'].items():
            if not row['valid']:continue
            base=record['never'][case]
            category=0 if base['result']['success'] and not row['result']['success'] else 1 if not row['result']['success'] else 2
            candidates.append((category,-row['result']['public_state_queries'],case,row))
        examples=[]
        for category,_,case,row in sorted(candidates,key=lambda x:x[:3])[:2]:
            msgs=read((out/row['result_path']).parent/'native_runtime/messages.json')
            public=[m['content'] for m in msgs if m.get('role')=='tool' and 'stdout' in json.loads(m['content'])]
            examples.append({'example_index':len(examples),'category':['regression','failure','costly_success'][category],
                'native_success':row['result']['success'],'monitor_events':row['events'][:8],
                'monitor_event_count':len(row['events']),
                'public_tool_feedback':[v[-3000:] for v in public[-1:]],
                'feedback_truncated':any(len(v)>3000 for v in public[-1:]) or len(public)>1})
        views.append({'pair':record['pair'],'always_score':record['always_score'],'learned_score':record['learned_score'],
            'value_model':record['model'],'counterexamples':examples})
    return {'round':1,'pairs':views,'instruction':'Use physical counterexamples and allocation behavior to revise the executable policy/monitor pairs. Calibration/evaluation outcomes are not available.'}


def dispatch(out):
    m=verify_seal(read(out/'manifest.json'))
    if m['implementation']!=implementation():raise ValueError('implementation drift')
    for p,h in m['inputs'].items():
        if sha(out/p)!=h:raise ValueError('input drift')
    for p,h in m['source_evidence'].items():
        if sha(ROOT/p)!=h:raise ValueError('source evidence drift')
    if json.loads(subprocess.check_output(['git','show','origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()],cwd=ROOT))!=m:
        raise ValueError('publish protocol before execution')
    ledger=BudgetLedger(out/'budget',{'model_call':m['model_calls'],'rollout':m['max_rollouts']},owner='monitor_learning',create=True)
    key=Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    splits={s:[c for c in m['cases'] if c['split']==s] for s in ('development','calibration','evaluation')}
    records={};proposal_rows=[]
    with suite_lock(out):
        original=matrix(out,m,splits['development'],'parity_original',None,'never',None,ledger)
        wrapped=matrix(out,m,splits['development'],'parity_wrapped',NOOP,'never',{'kind':'instrumentation_parity'},ledger)
        for c in splits['development']:
            a=original[c['id']];b=wrapped[c['id']]
            if not a['valid'] or not b['valid']:raise RuntimeError('parity runtime fault')
            pair_check(a['result'],b['result'])
            for field in ('success','env_steps','public_state_queries'):
                if a['result'][field]!=b['result'][field]:raise ValueError('monitor wrapper changes native behavior')
            for filename in ('actions.json','final_state.json'):
                if read((out/a['result_path']).parent/filename)!=read((out/b['result_path']).parent/filename):raise ValueError('wrapper physical parity failure')
        write_new(out/'parity.json',{'complete_valid':True,'episodes':12,'matrices':['parity_original','parity_wrapped']})
        for round_index in range(m['rounds']):
            if round_index==0:raw=(out/'request-round0.json').read_bytes()
            else:
                if not records:break
                view=feedback(out,records);view['training_context']=read(out/'learner-view.json')
                write_new(out/'feedback-round1.json',view)
                raw=request_bytes([{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],TOOL)
                if len(raw)>128000:raise ValueError('feedback exceeds request byte cap')
                (out/'request-round1.json').write_bytes(raw)
            pd=out/'proposals'/f'round{round_index}'
            r=propose(raw,TOOL,pd,ledger,lambda v:validate_population(v,used_ids=list(records)),api_key=key,timeout_s=m['model_timeout_s'])
            proposal_rows.append({'round':round_index,'status':r['status'],'tokens':r['tokens']});print(json.dumps(proposal_rows[-1]),flush=True)
            if r['status']!='valid_proposal':continue
            ref={'path':(pd/'submission.json').relative_to(ROOT).as_posix(),'sha256':sha(pd/'submission.json')}
            for pair in read(pd/'submission.json')['pairs']:
                pid=pair['id'];dev=splits['development']
                never=matrix(out,m,dev,pid+'_never',pair,'never',ref,ledger)
                probes={i:matrix(out,m,dev,pid+f'_probe{i}',pair,'probe',ref,ledger,probe=i) for i in m['probes']}
                samples,excluded=samples_from(out,dev,pid,never,probes)
                write_new(out/'learning'/pid/'samples.json',{'samples':samples,'excluded':excluded})
                if not samples:
                    records[pid]={'pair':pair,'error':'no_valid_reached_probe_samples'}
                    write_new(out/'learning'/pid/'record.json',records[pid]);continue
                model=fit_value(samples);write_new(out/'learning'/pid/'value-model.json',model)
                always=matrix(out,m,dev,pid+'_always',pair,'always',ref,ledger)
                learned=matrix(out,m,dev,pid+'_learned',pair,'learned',ref,ledger,coefficients=model['coefficients'])
                records[pid]={'pair':pair,'ref':ref,'model':model,'never':never,'always':always,'learned':learned,
                    'always_score':summarize(always,never),'learned_score':summarize(learned,never),'round':round_index}
                write_new(out/'learning'/pid/'record.json',records[pid])
                print(json.dumps({'pair':pid,'fit_samples':len(samples),'always':records[pid]['always_score'],'learned':records[pid]['learned_score']}),flush=True)
        eligible=[pid for pid,r in records.items() if 'error' not in r and r['learned_score']['valid']]
        if not eligible:
            write_new(out/'results.json',{'schema':'monitor-learning-pilot-results-v1','status':'no_eligible_pair',
                'manifest_sha256':m['sha256'],'proposals':proposal_rows,'budget':ledger.summary()});return
        selected=min(eligible,key=lambda pid:(-records[pid]['learned_score']['successes'],records[pid]['learned_score']['regressions'],
            -records[pid]['learned_score']['utility'],pid))
        chosen=records[selected]
        write_new(out/'selection.json',{'pair':selected,'scores':{pid:r.get('learned_score') for pid,r in records.items()},'calibration_seen':False,'evaluation_seen':False})
        cal=splits['calibration'];pair=chosen['pair'];ref=chosen['ref'];coeff=chosen['model']['coefficients']
        cal_ref=matrix(out,m,cal,'calibration_always',pair,'always',ref,ledger)
        thresholds={t:matrix(out,m,cal,'calibration_'+str(t),pair,'learned',ref,ledger,coefficients=coeff,threshold=t) for t in m['thresholds']}
        if not all(r['valid'] for r in cal_ref.values()):raise RuntimeError('calibration reference fault')
        candidates={str(t):{k:r['result'] for k,r in rows.items()} for t,rows in thresholds.items() if all(r['valid'] for r in rows.values())}
        fitted=calibration(candidates,{k:r['result'] for k,r in cal_ref.items()});write_new(out/'calibration.json',fitted)
        final_mode='learned' if fitted['selected_threshold'] is not None else 'always';threshold=fitted['selected_threshold'] or 0.
        write_new(out/'evaluation-selection.json',{'pair':selected,'mode':final_mode,'threshold':threshold,'model_sha256':chosen['model']['sha256']})
        evaluation={}
        for label,mode in (('original',None),('policy_only','never'),('always','always'),('fixed_threshold','threshold'),('periodic','periodic'),('allocated',final_mode)):
            evaluation[label]=matrix(out,m,splits['evaluation'],'evaluation_'+label,pair if mode else None,mode or 'never',ref,ledger,coefficients=coeff,threshold=threshold)
        scores={label:summarize(rows,evaluation['policy_only']) for label,rows in evaluation.items()}
        report={'schema':'monitor-learning-pilot-results-v1','status':'component_pilot_finished','manifest_sha256':m['sha256'],
            'proposals':proposal_rows,'selected_pair':selected,'calibration':fitted,'evaluation_scores':scores,
            'budget':ledger.summary(),'notes':m['notes']}
        write_new(out/'results.json',report)
        print(json.dumps({'finished':True,'selected':selected,'evaluation':scores,'consumed':report['budget']['consumed']}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',action='store_true')
    args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT):raise ValueError('output outside repository')
    dispatch(out) if args.run else prepare(out)


if __name__=='__main__':main()
