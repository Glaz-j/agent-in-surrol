"""Audit settled factorial evidence, including offline runtime decision replay.

May run during execution: snapshot claims with no receipt are pending, never
silently counted as completed. This tool makes no network/model requests.
"""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.monitor_factorial.transport import FactorialTransport
from repro.monitor_factorial.learning import fitness,fit_values,choose,archive,calibrate,learned_policy
from repro.monitor_evolution.transport import ONLINE_TOOL
from repro.monitor_evolution.checkpoints import online_cell,compile_boundaries
from repro.monitor_learning.learning import runtime_valid
from repro.program_learning.artifacts import read,write_new,sha,digest,verify_seal,validate_program
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes
from repro.repair.generation import _strict_json,_usage
from scripts.run_monitor_factorial import implementation,feedback,sample,select_points,points,SYSTEM,TOOL,validate_population,NOOP,FIXED,pair_check


def need(value,message):
    if not value:raise ValueError(message)


def replay(dest,job):
    transcript=read(dest/'native_runtime/messages.json');dirs=sorted((dest/'allocation/models').glob('*/result.json'))
    model_index=0
    with tempfile.TemporaryDirectory(prefix='factorial-audit-') as directory:
        transport=FactorialTransport(job['program'],job['policy'],Path(directory)/'allocation',None,
            model_timeout_s=job['model_timeout_s'])
        def archived(raw,tool,target,ledger,validator,**kwargs):
            nonlocal model_index
            need(model_index<len(dirs),'runtime replay requests unrecorded model')
            pd=dirs[model_index].parent;model_index+=1;r=read(pd/'result.json')
            need(raw==(pd/'request.body.json').read_bytes() and tool==ONLINE_TOOL,'runtime request context differs')
            if r['status']=='valid_proposal':
                payload=_strict_json((pd/'response.body').read_text())
                value=validator(_strict_json(payload['choices'][0]['message']['tool_calls'][0]['function']['arguments']))
                need(value==read(pd/'submission.json'),'online submission differs')
                need(read(pd/'executable.json')=={'code':online_cell(job['program'],value['repair_body']),
                    'submission_sha256':sha(pd/'submission.json')},'online executable differs')
            target=Path(target);target.mkdir(parents=True)
            for name in ('submission.json','result.json'):
                if (pd/name).exists():shutil.copyfile(pd/name,target/name)
            return r
        with patch('repro.monitor_evolution.transport.propose',side_effect=archived):
            for i,message in enumerate(transcript):
                if message.get('role')!='assistant':continue
                _,response=transport('',{'messages':transcript[:i]},job['model_timeout_s'])
                need(response['choices'][0]['message']==message,'native continuation differs')
        need(model_index==len(dirs),'recorded model not reached in replay')
        need(transport.summary()==read(dest/'allocation-summary.json'),'allocation summary differs')
        for folder in ('decisions','support'):
            actual={p.name:read(p) for p in (dest/'allocation'/folder).glob('*.json')}
            reproduced={p.name:read(p) for p in (transport.out/folder).glob('*.json')}
            need(actual==reproduced,'allocation '+folder+' differs')
        need((dest/'allocation/dispatch.jsonl').read_bytes()==transport.journal.read_bytes(),'dispatch journal differs')


def audit(out):
    m=verify_seal(read(out/'manifest.json'));need(m['implementation']==implementation(),'implementation drift')
    for p,h in m['inputs'].items():need(sha(out/p)==h,'frozen input drift')
    for key in ('prior','api_source'):need(sha(ROOT/m[key]['path'])==m[key]['sha256'],'historical evidence drift')
    budget=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner']).summary()
    entries={e['claim']['sha256']:e for e in budget['attempts'] if e['receipt'] is not None}
    jobs={read(p)['claim']['sha256']:p for folder in ('parity','development','calibration','evaluation') for p in (out/folder).rglob('*-job.json')}
    model_paths={read(p)['sha256']:p.parent for folder in ('search','development','calibration','evaluation') for p in (out/folder).rglob('claim.json')}
    episodes=[];models=[];verified_rows={};compiled={};application_cache={};validated_programs=set()
    cases_by_id={c['id']:c for c in m['cases']}
    for h,e in entries.items():
        claim=e['claim'];receipt=e['receipt']
        if claim['kind']=='model_call':
            need(h in model_paths,'model claim lacks request artifact');pd=model_paths[h];r=read(pd/'result.json')
            need(receipt['evidence_sha256']==sha(pd/'result.json'),'model receipt differs')
            need(claim['proposal_sha256']==r['request_sha256']==sha(pd/'request.body.json'),'model request hash differs')
            raw=_strict_json((pd/'request.body.json').read_text());tool=raw['tools'][0]
            need(r['tool_sha256']==digest(tool),'model tool hash differs')
            need((pd/'request.body.json').read_bytes()==request_bytes(raw['messages'],tool),'model controls differ')
            tokens=None;payload=None
            if (pd/'response.body').exists():
                need(sha(pd/'response.body')==r['response_sha256'],'model response changed')
                try:payload=_strict_json((pd/'response.body').read_text());tokens=_usage(payload)
                except (ValueError,TypeError):pass
            need(tokens==r['tokens'] and r['automatic_retries']==0,'model usage/retries differ')
            need(receipt['costs']=={'tokens':tokens['total_tokens'] if tokens else None,'wall_s':r['wall_s'],'http_attempts':r['http_attempts']},'model settled costs differ')
            if r['status']=='valid_proposal':
                need(r['http_status']==200 and payload['model']=='gpt-6-astra' and tokens is not None,'accepted model status/routing differs')
                need(len(payload['choices'])==1 and payload['choices'][0]['finish_reason']=='tool_calls','model completion ambiguous')
                calls=payload['choices'][0]['message']['tool_calls'];need(len(calls)==1,'model call count differs')
                need(calls[0]['function']['name']==tool['function']['name'],'model tool name differs')
                value=_strict_json(calls[0]['function']['arguments'])
                need(value==read(pd/'submission.json') and sha(pd/'submission.json')==r['submission_sha256'],'model submission differs')
                if tool==TOOL:validate_population(value)
                else:need(tool==ONLINE_TOOL,'unknown proposal tool')
            models.append({'path':pd.relative_to(out).as_posix(),'status':r['status'],'tokens':tokens,'wall_s':r['wall_s']})
            continue
        need(h in jobs,'rollout claim lacks job');jp=jobs[h];job=read(jp);dest=ROOT/job['out']
        need(job['manifest_sha256']==m['sha256'] and job['implementation']==m['implementation'],'job protocol differs')
        c=cases_by_id[dest.name]
        need(job['case']=={'id':dest.relative_to(out).as_posix(),'seed':c['seed'],'condition':c['condition']},'physical case differs')
        need(job['budget_path']==(out/'budget').relative_to(ROOT).as_posix()
            and job['budget_limits']==m['limits'] and job['budget_owner']==m['budget_owner'],'budget ownership differs')
        label=dest.parent.relative_to(out)
        if label.name.startswith('probe-'):label=label.parent/'none'
        ap=out/'applications'/label/f'{c["program"]}.json'
        if ap not in compiled:
            app=read(ap);parent=read(out/'parents'/f'{c["program"]}.json')
            application_key=digest({'parent':parent,'application':app})
            if application_key in application_cache:pass
            elif app['program']['kind']=='original':need(app=={'program':parent},'native application differs')
            else:
                refs=app['program']['proposal_refs'];need(len(refs)==1,'ambiguous proposal ancestry')
                ref=refs[0]
                if 'path' in ref:
                    need(sha(ROOT/ref['path'])==ref['sha256'],'candidate proposal drift')
                    pairs=read(ROOT/ref['path'])['pairs']
                else:
                    need(label.as_posix()=='parity/noop' and ref=={'label':'parity/noop'},'unproven generated candidate')
                    pairs=[NOOP]
                matches=[]
                for pair in pairs:
                    try:matches.append(compile_boundaries(parent,pair,ref)==app)
                    except (ValueError,TypeError):matches.append(False)
                need(any(matches),'compiled application not derived from proposal')
            application_cache[application_key]=True
            compiled[ap]=app['program']
        need(job['program']==compiled[ap],'job program differs from compiled proposal')
        need(claim['proposal_sha256']==digest({'program':job['program']['sha256'],'case':job['case'],'policy':job['policy']}),'rollout claim inputs differ')
        # Recheck the complete content seal every time; run the expensive native
        # static validator once per identical sealed program in this snapshot.
        verify_seal(job['program'])
        if job['program']['sha256'] not in validated_programs:
            validate_program(job['program']);validated_programs.add(job['program']['sha256'])
        process=read(dest/'process.json');r=read(dest/'result.json') if (dest/'result.json').exists() else None
        valid=runtime_valid(dest,r,process);rec=read(dest/'receipt.json')
        need(receipt['evidence_sha256']==sha(dest/'receipt.json'),'physical settlement differs')
        expected={'job_sha256':sha(jp),'process_sha256':sha(dest/'process.json'),'result_sha256':sha(dest/'result.json') if r else None,
            'valid':valid,'model_result_hashes':{p.relative_to(dest).as_posix():sha(p) for p in sorted((dest/'allocation/models').glob('*/result.json'))}}
        need(rec==expected,'physical receipt differs')
        costs={'env_steps':r.get('env_steps') if r else None,'public_state_queries':r.get('public_state_queries') if r else None,
            'episode_wall_s_including_model_wait':r.get('total_wall_s') if r else None}
        need(receipt['costs']==costs,'physical settled cost differs')
        need(receipt['status']==(('completed' if r['success'] else 'task_failure') if valid else 'runtime_error'),'physical disposition differs')
        mr=[read(p) for p in sorted((dest/'allocation/models').glob('*/result.json'))]
        wall=sum(x['wall_s'] for x in mr) if r and len(mr)==r['model_calls'] else None
        path=(dest/'result.json').relative_to(out).as_posix()
        verified_rows[path]={'result':r,'valid':valid,'receipt':rec,'model_wall_s':wall,'result_path':path}
        if r:
            for p,value in r['evidence_sha256'].items():need(sha(dest/p)==value,'episode evidence drift: '+path+'/'+p)
            need(r['program_sha256']==job['program']['sha256'] and read(dest/'program.json')==job['program'],'program identity differs')
            need(r['implementation_sha256']==digest(m['implementation']),'runtime implementation differs')
            if 'env_steps' in r:
                need(r['env_steps']==len(read(dest/'actions.json'))<=job['program']['max_episode_steps'],'native actions/horizon differs')
                need(r['public_state_queries']==sum(v['name']=='view_env_state' for v in read(dest/'public_trace.json')),'query count differs')
            if job['policy'] is not None and (dest/'allocation-summary.json').exists():
                replay(dest,job);allocation=read(dest/'allocation-summary.json')
                need(r['model_calls']==allocation['model_calls'] and r['model_tokens']==allocation['known_model_tokens'],'runtime model accounting differs')
        episodes.append({'path':dest.relative_to(out).as_posix(),'valid':valid,'success':bool(valid and r['success']),
            'steps':costs['env_steps'],'queries':costs['public_state_queries']})
    # Matrices and sample/model artifacts are only emitted after constituent jobs settle.
    verified_matrices=0
    for p in sorted((out/'matrices').rglob('*.json')):
        rows=read(p)
        if any(r.get('result_path') not in verified_rows for r in rows.values() if not r.get('compilation_error')):continue
        for row in rows.values():
            if row.get('compilation_error'):need(not row['valid'] and row['result'] is None,'compilation failure counted as success')
            else:need(row==verified_rows[row['result_path']],'matrix differs from settled evidence')
        verified_matrices+=1
    records={}
    for p in sorted((out/'learning').rglob('record.json')):
        r=read(p);pid=r['pid'];cases=[c for c in m['cases'] if c['split']=='development'];cases_by_id={c['id']:c for c in cases}
        probes=read(out/'learning'/pid/'probe-results.json');reproduced=[]
        selection={c['id']:select_points(points(out,r['none'][c['id']]),m['checkpoint_cap_per_case']) for c in cases}
        need(selection==read(out/'learning'/pid/'checkpoint-selection.json'),'acquisition selection differs')
        for probe in probes:
            c=cases_by_id[probe['case']];point=next(p for p in selection[c['id']] if p['index']==probe['checkpoint'])
            value,reason=sample(out,c,probe['action'],point,r['none'][c['id']],probe['row'],pid)
            need(value==probe['sample'] and reason==probe['excluded_reason'],'paired sample differs')
            if value is not None:reproduced.append(value)
        need(reproduced==read(out/r['samples_path']),'fit sample set differs')
        if r['model'] is not None:need(r['model']==fit_values(reproduced),'fitted model differs')
        else:need(pid.startswith('A/') and r['aux_kind']=='periodic','independent search received a fitted model')
        baseline=read(out/'matrices/parity/original.json')
        need(r['always_score']==fitness(r['always'],baseline) and r['aux_score']==fitness(r['aux'],baseline),'development selection score differs')
        records[pid]=r
    isolated_views=0
    if 'seed' in records:
        for branch in ('A','joint'):
            available={'seed':records['seed']}
            for rnd in range(m['rounds']):
                vp=out/'search'/branch/f'view-{rnd}.json'
                if not vp.exists():break
                expected={'branch':branch,'round':rnd,'training':read(out/'training-context.json'),'candidate_feedback':feedback(out,available,branch)}
                need(read(vp)==expected,'branch feedback leaks or differs');isolated_views+=1
                pd=out/'search'/branch/f'proposal-{rnd}'
                if (pd/'request.body.json').exists():
                    need((pd/'request.body.json').read_bytes()==request_bytes([{'role':'system','content':SYSTEM},
                        {'role':'user','content':json.dumps(expected,ensure_ascii=False)}],TOOL),'proposal feedback request differs')
                if (pd/'submission.json').exists():
                    for pair in read(pd/'submission.json')['pairs']:
                        pid=branch+'/'+pair['id']
                        if pid in records:available[pair['id']]=records[pid]
            sp=out/'search'/branch/'selection.json'
            if sp.exists():
                scores={k:r['always_score' if branch=='A' else 'aux_score'] for k,r in available.items()}
                need(read(sp)=={'selected':choose(scores),'scores':scores,'pareto_archive':archive(scores)},'branch selection differs')
    terminal=(out/'results.json').exists()
    if terminal:
        result=read(out/'results.json');need(not budget['unsettled'],'terminal ledger unsettled')
        need(result['budget']==budget,'terminal cost ledger differs')
        if result['status']=='finished':
            need(read(out/'parity.json')=={'valid':True,'episodes':24},'parity declaration differs')
            before=read(out/'matrices/parity/original.json');after=read(out/'matrices/parity/noop.json')
            for k,left in before.items():
                right=after[k];need(left['valid'] and right['valid'],'parity invalid');pair_check(left['result'],right['result'])
                for field in ('success','env_steps','public_state_queries'):
                    need(left['result'][field]==right['result'][field],'parity cost/outcome differs')
                for name in ('actions.json','final_state.json'):
                    need(read((out/left['result_path']).parent/name)==read((out/right['result_path']).parent/name),'parity physics differs')
            a_id=read(out/'search/A/selection.json')['selected'];j_id=read(out/'search/joint/selection.json')['selected']
            a=records['seed' if a_id=='seed' else 'A/'+a_id]
            joint=records['seed' if j_id=='seed' else 'joint/'+j_id]
            stack=read(out/'stack-fit.json');stack_model=fit_values(read(out/a['samples_path']))
            need(stack=={'A_selection_sha256':sha(out/'search/A/selection.json'),'model':stack_model,
                'source_samples_sha256':sha(out/a['samples_path'])},'stack fit/selection differs')
            chosen={'B':(records['seed'],records['seed']['model']),'stack':(a,stack_model),'joint':(joint,joint['model'])}
            plan=read(out/'evaluation-plan.json')
            for arm,(record,model) in chosen.items():
                reference=read(out/'matrices/calibration'/arm/'fixed.json')
                options={t:read(out/'matrices/calibration'/arm/f't{t}.json') for t in m['thresholds']}
                expected=calibrate(options,reference)
                need(expected==read(out/'calibration'/arm/'selection.json'),'calibration decision differs')
                policy=FIXED if expected['threshold'] is None else learned_policy(model,expected['threshold'])
                need(plan[arm]=={'pair':record['pair'],'policy':policy,'ref':record['ref']},'evaluation allocation differs')
            expected_ids={c['id'] for c in m['cases'] if c['split']=='evaluation'}
            original=read(out/'matrices/evaluation/original.json')
            need(set(result['scores'])=={'original','seed_fixed','A','B','stack','joint','threshold','periodic','direct_replan'},'evaluation arms missing')
            for arm,score in result['scores'].items():
                rows=read(out/'matrices/evaluation'/f'{arm}.json')
                need(set(rows)==expected_ids and score==fitness(rows,original),'held-out coverage/score differs')
                for k,row in rows.items():
                    if row.get('compilation_error'):continue
                    d=out/'evaluation'/arm/k;j=read(d.parent/(d.name+'-job.json'))
                    need(j['policy']==plan[arm]['policy'],'evaluation runtime policy differs from frozen plan')
    return {'schema':'monitor-factorial-evidence-audit-v1','snapshot_verified':True,'study_terminal':terminal,
        'scope':'settled costs, proposal-derived programs, hashed runtime evidence, decision replay, paired values, branch feedback isolation and observed selection; terminal audit additionally verifies calibration and coverage; population transfer inference requires separate statistical analysis',
        'manifest_sha256':m['sha256'],'auditor_sha256':sha(__file__),'physical_attempts':len(episodes),
        'invalid_executions':sum(not e['valid'] for e in episodes),'model_attempts':len(models),
        'known_tokens':sum(r['tokens']['total_tokens'] for r in models if r['tokens']),
        'unknown_token_attempts':sum(r['tokens'] is None for r in models),'pending_at_snapshot':budget['unsettled'],
        'simulation_steps':sum(e['steps'] or 0 for e in episodes),'state_queries':sum(e['queries'] or 0 for e in episodes),
        'verified_matrices':verified_matrices,'learned_candidates':len(records),'isolated_feedback_views':isolated_views,
        'episode_rows':episodes,'model_results':models}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    try:r=audit(args.root.resolve())
    except Exception as exc:r={'snapshot_verified':False,'errors':[{'type':type(exc).__name__,'message':str(exc)}],'auditor_sha256':sha(__file__)}
    write_new(args.out,r);print(json.dumps({k:v for k,v in r.items() if k not in ('episode_rows','model_results')}))
    return 0 if r['snapshot_verified'] else 2


if __name__=='__main__':raise SystemExit(main())
