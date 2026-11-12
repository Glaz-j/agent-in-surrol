"""Audit physical prefixes and replay native intervention scheduling offline."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.monitor_evolution.checkpoints import compile_boundaries,online_cell
from repro.monitor_evolution.transport import BoundaryTransport,ONLINE_TOOL,ONLINE_SYSTEM
from repro.monitor_learning.learning import runtime_valid
from repro.program_learning.artifacts import read,write_new,sha,digest,verify_seal,validate_program,original_program
from repro.program_learning.budget import BudgetLedger
from repro.repair.generation import _strict_json,_usage
from run_monitor_runtime_preflight import implementation,NOOP,PROGRAMS,pair_check,select_checkpoint


def need(condition,message):
    if not condition:raise ValueError(message)


def audit(out):
    m=verify_seal(read(out/'manifest.json'));report=read(out/'results.json')
    need(m['implementation']==implementation(),'implementation drift')
    need(report['status']=='finished' and report['manifest_sha256']==m['sha256'],'terminal report differs')
    for p,h in m['inputs'].items():need(sha(out/p)==h,'input changed')
    need(sha(ROOT/m['prior']['path'])==m['prior']['sha256'],'prior changed')
    pair=read(out/'seed-pair.json');need(pair==read(ROOT/m['prior']['path'])['pairs'][0],'prior pair differs')
    programs={}
    for i,(task,source) in enumerate(PROGRAMS):
        parent=original_program(source,task)
        expected={'original':{'program':parent},'noop':compile_boundaries(parent,NOOP,{'kind':'native_boundary_parity'}),
            'seed':compile_boundaries(parent,pair,m['prior'])}
        for name,app in expected.items():
            need(app==read(out/'programs'/f'{i}-{name}.json'),'compiled boundary program differs')
            validate_program(app['program']);programs[i,name]=app['program']
    ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner']);summary=ledger.summary()
    need(summary==report['budget'] and not summary['unsettled'],'budget mismatch/unsettled attempts')
    entries={x['claim']['sha256']:x for x in summary['attempts']};seen=set();episodes=[];models=[]

    def model_record(pd):
        r=read(pd/'result.json');claim=verify_seal(read(pd/'claim.json'));entry=entries[claim['sha256']]
        need(claim['sha256'] not in seen,'model attempt reused');seen.add(claim['sha256'])
        need(entry['receipt']['evidence_sha256']==sha(pd/'result.json'),'model settlement differs')
        need(claim['proposal_sha256']==r['request_sha256']==sha(pd/'request.body.json'),'model request digest differs')
        need(r['tool_sha256']==digest(ONLINE_TOOL) and r['automatic_retries']==0,'online contract/retries differ')
        tokens=None;payload=None
        if (pd/'response.body').exists():
            need(sha(pd/'response.body')==r['response_sha256'],'online response changed')
            try:
                payload=_strict_json((pd/'response.body').read_text(encoding='utf-8'));tokens=_usage(payload)
            except (ValueError,TypeError):pass
        need(tokens==r['tokens'],'online usage differs')
        need(entry['receipt']['costs']=={'tokens':tokens['total_tokens'] if tokens else None,'wall_s':r['wall_s'],'http_attempts':r['http_attempts']},'online cost differs')
        models.append({'path':pd.relative_to(out).as_posix(),'status':r['status'],'tokens':tokens,'wall_s':r['wall_s'],'result_sha256':sha(pd/'result.json')})
        return r,payload

    def replay_transport(dest,program,policy):
        """Use archived model responses only; no HTTP/model execution occurs."""
        transcript=read(dest/'native_runtime/messages.json');actual=read(dest/'allocation-summary.json')
        dirs=sorted((dest/'allocation/models').glob('*'),key=lambda p:int(p.name)) if (dest/'allocation/models').exists() else []
        model_index=0
        with tempfile.TemporaryDirectory(prefix='pyrua-boundary-audit-') as d:
            replay=BoundaryTransport(program,policy,Path(d)/'allocation',None,model_timeout_s=m['model_timeout_s'])
            def archived_propose(raw,tool,target,ignored_ledger,validator,**kwargs):
                nonlocal model_index
                need(model_index<len(dirs),'unrecorded model request in replay')
                pd=dirs[model_index];model_index+=1
                need(raw==(pd/'request.body.json').read_bytes() and tool==ONLINE_TOOL,'runtime model view/request differs')
                r,payload=model_record(pd)
                if r['status']=='valid_proposal':
                    need(payload and payload['model']=='gpt-6-astra' and r['tokens'] is not None,'model routing/usage invalid')
                    need(len(payload['choices'])==1 and payload['choices'][0]['finish_reason']=='tool_calls','truncated/ambiguous online reply')
                    calls=payload['choices'][0]['message']['tool_calls']
                    need(len(calls)==1 and calls[0]['function']['name']==ONLINE_TOOL['function']['name'],'wrong online tool')
                    value=validator(_strict_json(calls[0]['function']['arguments']))
                    need(value==read(pd/'submission.json') and sha(pd/'submission.json')==r['submission_sha256'],'online validation differs')
                    need(read(pd/'executable.json')=={'code':online_cell(program,value['repair_body']),'submission_sha256':sha(pd/'submission.json')},'online executable differs')
                target=Path(target);target.mkdir(parents=True)
                for filename in ('result.json','submission.json'):
                    if (pd/filename).exists():shutil.copyfile(pd/filename,target/filename)
                return r
            with patch('repro.monitor_evolution.transport.propose',side_effect=archived_propose):
                for i,message in enumerate(transcript):
                    if message.get('role')!='assistant':continue
                    _,response=replay('',{'messages':transcript[:i]},m['model_timeout_s'])
                    need(response['choices'][0]['message']==message,'native source/intervention continuation differs')
            need(model_index==len(dirs),'unused archived model attempt')
            need(replay.summary()==actual,'replayed allocation summary differs')
            expected=sorted((dest/'allocation/decisions').glob('*.json'))
            need(len(expected)==len(replay.points),'decision count differs')
            for p,decision in zip(expected,replay.points):need(read(p)==decision,'public decision differs')
            need((dest/'allocation/dispatch.jsonl').read_bytes()==replay.journal.read_bytes(),'dispatch sequence differs')
        return actual

    def matrix(cases,label,variant,policies):
        data=read(out/'matrices'/(label+'.json'));need(set(data)=={c['id'] for c in cases},'matrix coverage differs')
        for c in cases:
            dest=out/label/c['id'];jp=dest.parent/(dest.name+'-job.json');job=read(jp)
            program=programs[c['program'],variant];policy=policies[c['id']]
            process=read(dest/'process.json');receipt=read(dest/'receipt.json');claim=verify_seal(job['claim'])
            entry=entries[claim['sha256']];need(claim['sha256'] not in seen,'rollout reused');seen.add(claim['sha256'])
            case={'id':dest.relative_to(out).as_posix(),'seed':c['seed'],'condition':c['condition']}
            need(job=={'program':program,'case':case,'policy':policy,'implementation':m['implementation'],'manifest_sha256':m['sha256'],
                'claim':claim,'out':dest.relative_to(ROOT).as_posix(),'budget_path':(out/'budget').relative_to(ROOT).as_posix(),
                'budget_limits':m['limits'],'budget_owner':m['budget_owner'],'model_timeout_s':m['model_timeout_s']},'episode job differs')
            need(claim['proposal_sha256']==digest({'program':program['sha256'],'case':case,'policy':policy}),'rollout input claim differs')
            need(entry['receipt']['evidence_sha256']==sha(dest/'receipt.json'),'rollout settlement link differs')
            result=read(dest/'result.json') if (dest/'result.json').exists() else None
            valid=runtime_valid(dest,result,process)
            need(receipt=={'job_sha256':sha(jp),'process_sha256':sha(dest/'process.json'),
                'result_sha256':sha(dest/'result.json') if result else None,'valid':valid},'episode receipt differs')
            need(data[c['id']]=={'result':result,'receipt':receipt,'valid':valid,'result_path':(dest/'result.json').relative_to(out).as_posix()},'matrix result differs')
            costs={'env_steps':result.get('env_steps') if result else None,'public_state_queries':result.get('public_state_queries') if result else None,
                'episode_wall_s_including_model_wait':result.get('total_wall_s') if result else None}
            need(entry['receipt']['costs']==costs,'physical costs differ')
            need(entry['receipt']['status']==(('completed' if result['success'] else 'task_failure') if valid else 'runtime_error'),'physical disposition differs')
            allocation=None
            if result:
                for p,h in result['evidence_sha256'].items():need(sha(dest/p)==h,'episode evidence changed: '+str(dest/p))
                need(read(dest/'program.json')==program and result['program_sha256']==program['sha256'],'executed program differs')
                need(result['implementation_sha256']==digest(m['implementation']),'episode implementation differs')
                need(result['max_episode_steps']==program['max_episode_steps'] and result['env_steps']<=program['max_episode_steps'],'native horizon changed')
                need(result['env_steps']==len(read(dest/'actions.json')),'physical step count differs')
                need(result['public_state_queries']==sum(p['name']=='view_env_state' for p in read(dest/'public_trace.json')),'query count differs')
                if policy is not None and (dest/'allocation-summary.json').exists():
                    allocation=replay_transport(dest,program,policy)
                    need(result['model_calls']==allocation['model_calls'] and result['model_tokens']==allocation['known_model_tokens'], 'episode model accounting differs')
                    need(result['unknown_model_costs']==allocation['unknown_model_costs'],'unknown model cost differs')
                elif policy is None:need(result['model_calls']==0 and result['model_tokens']==0,'original made a model request')
            episodes.append({'label':label,'case':c['id'],'task':c['task'],'seed':c['seed'],'condition':c['condition'],'valid':valid,
                'success':result.get('success') if result else None,'steps':costs['env_steps'],'queries':costs['public_state_queries'],
                'allocation':allocation,'result_sha256':sha(dest/'result.json') if result else None})
        return data

    cases=m['cases'];none={c['id']:{'kind':'none','max_model_calls':0} for c in cases};matrices={}
    original=matrix(cases,'original','original',{c['id']:None for c in cases});matrices['original']=original
    noop=matrix(cases,'noop','noop',none);matrices['noop']=noop
    for c in cases:
        a=original[c['id']];b=noop[c['id']];need(a['valid'] and b['valid'],'invalid parity execution');pair_check(a['result'],b['result'])
        for key in ('success','env_steps','public_state_queries'):need(a['result'][key]==b['result'][key],'parity outcome/cost differs')
        for name in ('actions.json','final_state.json'):
            need(read((out/a['result_path']).parent/name)==read((out/b['result_path']).parent/name),'parity physical trajectory differs')
    need(read(out/'parity.json')=={'complete_valid':True,'episodes':24,'model_calls':0},'parity summary differs')
    control=matrix(cases,'control','seed',none);matrices['control']=control
    selected={c['id']:select_checkpoint(out,control[c['id']]) for c in cases}
    need(selected==read(out/'checkpoint-selection.json'),'checkpoint selection differs')
    eligible=[c for c in cases if selected[c['id']] is not None];comparisons={}
    for label in ('check','repair','refresh','model'):
        if label=='model':
            subset=[]
            for i in range(len(PROGRAMS)):
                options=[c for c in eligible if c['program']==i]
                if options:subset.append(min(options,key=lambda c:(bool(control[c['id']]['result']['success']),selected[c['id']]['priority'],c['id'])))
            need(read(out/'model-selection.json')=={'cases':[c['id'] for c in subset],'rule':m['model_case_selection']},'model case selection differs')
        else:subset=[c for c in eligible if label!='refresh' or selected[c['id']]['point']['features'][7]>.5]
        policies={c['id']:{'kind':'probe','checkpoint':selected[c['id']]['checkpoint'],'action':label,'max_model_calls':1 if label=='model' else 0} for c in subset}
        rows=matrix(subset,label,'seed',policies);matrices[label]=rows;comparisons[label]=[]
        for c in subset:
            row=rows[c['id']];base=control[c['id']];equal_prefix=None;point=selected[c['id']]['point']
            if row['valid'] and base['valid']:
                pair_check(row['result'],base['result'])
                decision=read((out/row['result_path']).parent/'allocation/decisions'/f'{point["index"]:03d}.json')
                need(decision['checkpoint']==point,'pre-intervention observation differs')
                left=read((out/base['result_path']).parent/'actions.json');right=read((out/row['result_path']).parent/'actions.json')
                equal_prefix=[a['applied'] for a in left[:point['step']]]==[a['applied'] for a in right[:point['step']]]
                need(equal_prefix,'pre-intervention physical prefix differs')
            comparisons[label].append({'case':c['id'],'checkpoint':point['index'],'prefix_steps':point['step'],'same_physical_prefix':equal_prefix,
                'valid':row['valid'],'control_success':base['result']['success'],'candidate_success':row['result']['success'] if row['result'] else None,
                'control_steps':base['result']['env_steps'],'candidate_steps':row['result']['env_steps'] if row['result'] else None,
                'control_queries':base['result']['public_state_queries'],'candidate_queries':row['result']['public_state_queries'] if row['result'] else None})
    scores={label:{'episodes':len(data),'valid':sum(row['valid'] for row in data.values()),
        'successes':sum(bool(row['result'] and row['result']['success']) for row in data.values()),
        'steps':sum(row['result']['env_steps'] for row in data.values() if row['result']),
        'queries':sum(row['result']['public_state_queries'] for row in data.values() if row['result'])} for label,data in matrices.items()}
    need(scores==report['scores'],'reported scores differ');need(seen==set(entries),'unaccounted model/physical attempts')
    return {'schema':'monitor-runtime-preflight-audit-v2','complete_valid':True,'errors':[],
        'manifest_sha256':m['sha256'],'results_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
        'physical_attempts':len(episodes),'invalid_executions':sum(not e['valid'] for e in episodes),'model_attempts':len(models),
        'known_tokens':sum(r['tokens']['total_tokens'] for r in models if r['tokens']),'unknown_token_attempts':sum(r['tokens'] is None for r in models),
        'simulation_steps':sum(e['steps'] or 0 for e in episodes),'state_queries':sum(e['queries'] or 0 for e in episodes),
        'scores':scores,'comparisons':comparisons,'model_results':models,'episode_rows':episodes,
        'scope':'native PSM cell-boundary intervention integration; not a fitted A/B/stack/joint study',
        'cost_scope':'All new physical attempts and online model calls; historical seed-pair generation remains a separately referenced shared input.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    try:r=audit(args.root.resolve())
    except Exception as exc:r={'complete_valid':False,'errors':[{'type':type(exc).__name__,'message':str(exc)}],'auditor_sha256':sha(__file__)}
    write_new(args.out,r)
    print(json.dumps({k:v for k,v in r.items() if k not in ('episode_rows','comparisons')}))
    return 0 if r['complete_valid'] else 2


if __name__=='__main__':raise SystemExit(main())
