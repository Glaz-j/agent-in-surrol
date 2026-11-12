"""Reconstruct monitor search, counterfactual fitting, calibration and costs."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.monitor_learning.compiler import compile_pair
from repro.monitor_learning.learning import events,runtime_valid,fit_value,calibration
from repro.monitor_learning.proposal import TOOL,SYSTEM,validate_population
from repro.program_learning.artifacts import read,write_new,sha,digest,verify_seal,validate_program
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes
from repro.repair.generation import _strict_json,_usage
from run_monitor_learning_pilot import implementation,NOOP,pair_check,samples_from,summarize,feedback


def need(condition,message):
    if not condition:raise ValueError(message)


def audit(out,through_round=None):
    m=verify_seal(read(out/'manifest.json'));report=read(out/'results.json') if through_round is None else None
    need(m['implementation']==implementation(),'implementation drift')
    if report is not None:
        need(report['manifest_sha256']==m['sha256'],'report manifest differs')
        need(report['status'] in ('component_pilot_finished','no_eligible_pair'),'nonterminal report')
    else:need(through_round==0,'only completed first-round snapshots supported')
    for p,h in m['inputs'].items():need(sha(out/p)==h,'frozen input changed')
    for p,h in m['source_evidence'].items():need(sha(ROOT/p)==h,'source evidence changed')
    ledger=BudgetLedger(out/'budget',{'model_call':m['model_calls'],'rollout':m['max_rollouts']},owner='monitor_learning')
    summary=ledger.summary()
    if report is not None:need(summary==report['budget'] and not summary['unsettled'],'budget mismatch/unsettled')
    entries={e['claim']['sha256']:e for e in summary['attempts']};seen=set();episodes=[];invalid=[];matrix_names=set()
    splits={s:[c for c in m['cases'] if c['split']==s] for s in ('development','calibration','evaluation')}
    need([len(splits[s]) for s in splits]==[6,6,12],'split coverage differs')
    seedsets=[{c['seed'] for c in rows} for rows in splits.values()]
    need(all(not a&b for i,a in enumerate(seedsets) for b in seedsets[i+1:]),'scene split overlap')

    def matrix(cases,label,pair,mode,ref,*,probe=-1,coefficients=None,threshold=0.):
        matrix_names.add(label);data=read(out/'matrices'/(label+'.json'))
        need(set(data)=={c['id'] for c in cases},'matrix coverage differs: '+label)
        for c in cases:
            need(sha(out/c['program_path'])==c['program_file_sha256'],'parent changed')
            parent=read(out/c['program_path']);validate_program(parent)
            try:expected={'program':parent} if pair is None else compile_pair(parent,pair,mode,ref,probe=probe,coefficients=coefficients,threshold=threshold)
            except Exception as exc:expected={'error_type':type(exc).__name__}
            app=read(out/'applications'/label/(c['id']+'.json'));need(app==expected,'compiled application differs')
            row=data[c['id']]
            if 'error_type' in expected:
                need(row=={'valid':False,'result':None,'events':[],'compilation_error':expected['error_type']},'invalid application row differs')
                invalid.append({'label':label,'case':c['id'],'error':expected['error_type']});continue
            dest=out/label/c['id'];job_path=dest.parent/(dest.name+'-job.json')
            job=read(job_path);process=read(dest/'process.json');receipt=read(dest/'receipt.json')
            claim=verify_seal(job['claim']);entry=entries[claim['sha256']]
            need(claim['sha256'] not in seen,'attempt claim reused');seen.add(claim['sha256'])
            case={'id':dest.relative_to(out).as_posix(),'seed':c['seed'],'condition':c['condition']}
            need(job=={'program':app['program'],'case':case,'implementation':m['implementation']['runtime'],
                'manifest_sha256':m['sha256'],'claim':claim,'out':dest.relative_to(ROOT).as_posix()},'job contents differ')
            need(claim['proposal_sha256']==digest({'program':app['program']['sha256'],'case':case}),'claim proposal differs')
            need(entry['receipt']['evidence_sha256']==sha(dest/'receipt.json'),'receipt link differs')
            result=read(dest/'result.json') if (dest/'result.json').exists() else None
            valid=runtime_valid(dest,result,process);trace=[];trace_error=None
            if valid:
                try:trace=events(dest)
                except Exception as exc:trace_error=type(exc).__name__;valid=False
            need(read(dest/'monitor-events.json')=={'events':trace,'error':trace_error},'parsed events differ')
            need(receipt=={'job_sha256':sha(job_path),'process_sha256':sha(dest/'process.json'),
                'result_sha256':sha(dest/'result.json') if result else None,'events_sha256':sha(dest/'monitor-events.json'),'valid':valid},'episode receipt differs')
            need(row=={'result':result,'receipt':receipt,'events':trace,'result_path':(dest/'result.json').relative_to(out).as_posix(),'valid':valid},'matrix row differs')
            costs={'env_steps':result.get('env_steps') if result else None,'public_state_queries':result.get('public_state_queries') if result else None,
                'wall_s':result.get('total_wall_s') if result else None}
            status=('completed' if result['success'] else 'task_failure') if valid else 'runtime_error'
            need(entry['receipt']['costs']==costs and entry['receipt']['status']==status,'rollout cost/disposition differs')
            if result:
                for p,h in result['evidence_sha256'].items():need(sha(dest/p)==h,'raw evidence changed: '+str(dest/p))
                need(read(dest/'program.json')==app['program'] and result['program_sha256']==app['program']['sha256'],'executed program changed')
                need(result['implementation_sha256']==digest(m['implementation']['runtime']),'execution identity differs')
                need(result['max_episode_steps']==parent['max_episode_steps'] and result['env_steps']<=parent['max_episode_steps'],'horizon changed')
                need(result['model_calls']==0 and result['model_tokens']==0,'unexpected online model use')
                need(result['env_steps']==len(read(dest/'actions.json')),'physical action count differs')
                need(result['public_state_queries']==sum(p['name']=='view_env_state' for p in read(dest/'public_trace.json')),'query count differs')
            if pair is None:need(not trace,'unwrapped original produced monitor events')
            else:
                beta=app['coefficients']
                for e in trace:
                    score=beta[0]+sum(b*x for b,x in zip(beta[1:],e['features']))
                    need(abs(score-e['score'])<1e-12,'allocation score differs')
                    gate={'never':False,'always':True,'probe':e['index']==probe,'threshold':not bool(e['features'][0]),
                        'periodic':e['index']%2==0,'learned':score>threshold}[mode]
                    need(e['check']==bool(gate and e['allowed']),'allocation decision differs')
                    need(not e['repaired'] or (e['check'] and e['fired']),'repair without triggering observation')
                need(sum(e['repaired'] for e in trace)<=2,'repair cap exceeded')
            episodes.append({'label':label,'case':c['id'],'split':c['split'],'task':c['task'],'source':c['source'],'seed':c['seed'],
                'condition':c['condition'],'valid':valid,'success':result.get('success') if result else None,'steps':costs['env_steps'],
                'queries':costs['public_state_queries'],'wall_s':costs['wall_s'],'checks':sum(e['check'] for e in trace),
                'repairs':sum(e['repaired'] for e in trace),'cache_misses':sum(e['cache_miss'] for e in trace),
                'result_sha256':sha(dest/'result.json') if result else None})
        return data

    def paired(left,right):
        for key,row in left.items():
            if row['valid'] and right[key]['valid']:pair_check(row['result'],right[key]['result'])

    dev=splits['development']
    original=matrix(dev,'parity_original',None,'never',None)
    wrapped=matrix(dev,'parity_wrapped',NOOP,'never',{'kind':'instrumentation_parity'})
    paired(original,wrapped)
    for key,a in original.items():
        b=wrapped[key];need(a['valid'] and b['valid'],'invalid parity episode')
        for field in ('success','env_steps','public_state_queries'):need(a['result'][field]==b['result'][field],'wrapper changes outcome/cost')
        for filename in ('actions.json','final_state.json'):
            need(read((out/a['result_path']).parent/filename)==read((out/b['result_path']).parent/filename),'wrapper changes physical trajectory')
    need(read(out/'parity.json')=={'complete_valid':True,'episodes':12,'matrices':['parity_original','parity_wrapped']},'parity receipt differs')
    records={};proposals=[]
    for ri in range(m['rounds'] if through_round is None else through_round+1):
        if ri and not records:break
        pd=out/'proposals'/f'round{ri}';r=read(pd/'result.json');claim=verify_seal(read(pd/'claim.json'))
        entry=entries[claim['sha256']];need(claim['sha256'] not in seen,'model claim reused');seen.add(claim['sha256'])
        need(entry['receipt']['evidence_sha256']==sha(pd/'result.json'),'model settlement link differs')
        if ri==0:
            expected=request_bytes([{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(read(out/'learner-view.json'),ensure_ascii=False)}],TOOL)
            need(expected==(out/'request-round0.json').read_bytes(),'round-zero request differs from frozen view')
        else:
            view=feedback(out,records);view['training_context']=read(out/'learner-view.json')
            need(view==read(out/'feedback-round1.json'),'next-round feedback differs')
            expected=request_bytes([{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],TOOL)
            need(expected==(out/'request-round1.json').read_bytes(),'round-one request differs')
        need(expected==(pd/'request.body.json').read_bytes(),'sent request differs')
        need(r['request_sha256']==sha(pd/'request.body.json')==claim['proposal_sha256'],'model input digest differs')
        need(r['tool_sha256']==digest(TOOL) and r['automatic_retries']==0,'model contract/retries differ')
        tokens=None;payload=None
        if (pd/'response.body').exists():
            need(sha(pd/'response.body')==r['response_sha256'],'provider response changed')
            payload=_strict_json((pd/'response.body').read_text(encoding='utf-8'))
            try:tokens=_usage(payload)
            except (ValueError,TypeError):pass
        need(tokens==r['tokens'],'token accounting differs')
        need(entry['receipt']['costs']=={'tokens':tokens['total_tokens'] if tokens else None,'wall_s':r['wall_s'],'http_attempts':r['http_attempts']},'model cost differs')
        proposals.append({'round':ri,'status':r['status'],'tokens':tokens})
        if r['status']!='valid_proposal':continue
        need(payload['model']=='gpt-6-astra' and tokens is not None,'routing/usage mismatch')
        choice=payload['choices'][0];need(len(payload['choices'])==1 and choice['finish_reason']=='tool_calls','ambiguous/truncated proposal')
        calls=choice['message']['tool_calls'];need(len(calls)==1 and calls[0]['function']['name']==TOOL['function']['name'],'wrong proposal call')
        submitted=validate_population(_strict_json(calls[0]['function']['arguments']),used_ids=list(records))
        need(submitted==read(pd/'submission.json') and sha(pd/'submission.json')==r['submission_sha256'],'submission differs')
        ref={'path':(pd/'submission.json').relative_to(ROOT).as_posix(),'sha256':sha(pd/'submission.json')}
        for pair in submitted['pairs']:
            pid=pair['id'];never=matrix(dev,pid+'_never',pair,'never',ref);paired(never,original)
            probes={i:matrix(dev,pid+f'_probe{i}',pair,'probe',ref,probe=i) for i in m['probes']}
            samples,excluded=samples_from(out,dev,pid,never,probes)
            need(read(out/'learning'/pid/'samples.json')=={'samples':samples,'excluded':excluded},'counterfactual labels/exclusions differ')
            if not samples:record={'pair':pair,'error':'no_valid_reached_probe_samples'}
            else:
                model=fit_value(samples);need(model==read(out/'learning'/pid/'value-model.json'),'refitted value model differs')
                always=matrix(dev,pid+'_always',pair,'always',ref)
                learned=matrix(dev,pid+'_learned',pair,'learned',ref,coefficients=model['coefficients'])
                paired(always,never);paired(learned,never)
                record={'pair':pair,'ref':ref,'model':model,'never':never,'always':always,'learned':learned,
                    'always_score':summarize(always,never),'learned_score':summarize(learned,never),'round':ri}
            need(record==read(out/'learning'/pid/'record.json'),'search record differs');records[pid]=record
    if through_round is not None:
        checked=[entries[h] for h in seen]
        need(all(e['receipt'] for e in checked),'checkpoint contains unsettled attempt')
        return {'schema':'monitor-learning-development-checkpoint-v1','complete_valid':True,'full_study_complete':False,'errors':[],
            'scope':'Only parity and completed round-zero search; later claims and all calibration/evaluation are outside this snapshot.',
            'manifest_sha256':m['sha256'],'auditor_sha256':sha(__file__),'through_round':through_round,
            'proposals':proposals,'pair_count':len(records),'audited_claim_ids':sorted(e['claim']['id'] for e in checked),
            'audited_matrices':sorted(matrix_names),
            'development_scores':{pid:{k:r[k] for k in ('always_score','learned_score','error') if k in r} for pid,r in records.items()},
            'counterfactual_labels':{pid:{'samples':r['model']['sample_count'],'scene_clusters':r['model']['cluster_count'],
                'positive_values':sum(s['value']>0 for s in read(out/'learning'/pid/'samples.json')['samples'])} for pid,r in records.items() if 'model' in r},
            'physical_attempts':len(episodes),'model_attempts':len(proposals),'invalid_applications':invalid,
            'invalid_executions':sum(not r['valid'] for r in episodes),
            'known_tokens':sum(r['tokens']['total_tokens'] for r in proposals if r['tokens']),
            'simulation_steps':sum(r['steps'] or 0 for r in episodes),'state_queries':sum(r['queries'] or 0 for r in episodes),
            'episode_rows':episodes}
    need(proposals==report['proposals'],'proposal summary differs')
    eligible=[pid for pid,r in records.items() if 'error' not in r and r['learned_score']['valid']]
    scores={};comparisons={};selected=None;fitted=None
    if not eligible:
        need(report['status']=='no_eligible_pair','reported eligible pair without evidence')
        need(not (out/'selection.json').exists(),'selection exists without eligible pair')
    else:
        need(report['status']=='component_pilot_finished','eligible pilot lacks evaluation')
        selected=min(eligible,key=lambda pid:(-records[pid]['learned_score']['successes'],records[pid]['learned_score']['regressions'],-records[pid]['learned_score']['utility'],pid))
        need(read(out/'selection.json')=={'pair':selected,'scores':{pid:r.get('learned_score') for pid,r in records.items()},'calibration_seen':False,'evaluation_seen':False},'pair selection differs')
        chosen=records[selected];pair=chosen['pair'];ref=chosen['ref'];coeff=chosen['model']['coefficients'];cal=splits['calibration']
        always=matrix(cal,'calibration_always',pair,'always',ref)
        thresholds={t:matrix(cal,'calibration_'+str(t),pair,'learned',ref,coefficients=coeff,threshold=t) for t in m['thresholds']}
        need(all(r['valid'] for r in always.values()),'invalid calibration reference')
        for rows in thresholds.values():paired(rows,always)
        fitted=calibration({str(t):{k:r['result'] for k,r in rows.items()} for t,rows in thresholds.items() if all(r['valid'] for r in rows.values())},
            {k:r['result'] for k,r in always.items()})
        need(fitted==read(out/'calibration.json')==report['calibration'],'calibration differs')
        mode='learned' if fitted['selected_threshold'] is not None else 'always';threshold=fitted['selected_threshold'] or 0.
        need(read(out/'evaluation-selection.json')=={'pair':selected,'mode':mode,'threshold':threshold,'model_sha256':chosen['model']['sha256']},'evaluation selection differs')
        evaluation={label:matrix(splits['evaluation'],'evaluation_'+label,pair if md else None,md or 'never',ref,coefficients=coeff,threshold=threshold)
            for label,md in (('original',None),('policy_only','never'),('always','always'),('fixed_threshold','threshold'),('periodic','periodic'),('allocated',mode))}
        for label,rows in evaluation.items():
            paired(rows,evaluation['original']);scores[label]=summarize(rows,evaluation['policy_only'])
            comparisons[label]=[{'case':key,'valid':row['valid'],'original_success':evaluation['original'][key]['result']['success'],
                'candidate_success':row['result'].get('success') if row['result'] else None,
                'steps':row['result'].get('env_steps') if row['result'] else None,'queries':row['result'].get('public_state_queries') if row['result'] else None}
                for key,row in rows.items()]
        need(scores==report['evaluation_scores'] and selected==report['selected_pair'],'evaluation report differs')
    need(seen==set(entries),'unaccounted attempts')
    need({p.stem for p in (out/'matrices').glob('*.json')}==matrix_names,'unaccounted execution matrices')
    coverage={}
    for pid,r in records.items():
        if 'error' in r:continue
        sampled=read(out/'learning'/pid/'samples.json')
        available=[e for row in r['never'].values() if row['valid'] for e in row['events'] if e['allowed']]
        coverage[pid]={'fitted_samples':len(sampled['samples']),'fit_scene_clusters':r['model']['cluster_count'],
            'eligible_development_checkpoints':len(available),
            'eligible_checkpoints_outside_probe_indices':sum(e['index'] not in m['probes'] for e in available),
            'excluded_samples':sampled['excluded'],
            'beneficial_single_check_samples':sum(s['value']>0 for s in sampled['samples']),
            'completion_gains_in_single_check_samples':sum(not s['original_success'] and s['probe_success'] for s in sampled['samples']),
            'completion_regressions_in_single_check_samples':sum(s['original_success'] and not s['probe_success'] for s in sampled['samples'])}
    return {'schema':'monitor-learning-pilot-audit-v1','complete_valid':True,'errors':[],
        'manifest_sha256':m['sha256'],'results_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
        'proposals':proposals,'pair_count':len(records),'selected_pair':selected,'calibration':fitted,
        'development_scores':{pid:{k:r[k] for k in ('always_score','learned_score','error') if k in r} for pid,r in records.items()},
        'counterfactual_coverage':coverage,
        'evaluation_scores':scores,'evaluation_comparisons':comparisons,
        'physical_attempts':len(episodes),'model_attempts':len(proposals),'invalid_applications':invalid,
        'invalid_executions':sum(not r['valid'] for r in episodes),
        'known_tokens':sum(r['tokens']['total_tokens'] for r in proposals if r['tokens']),
        'unknown_token_attempts':sum(r['tokens'] is None for r in proposals),
        'simulation_steps':sum(r['steps'] or 0 for r in episodes),'state_queries':sum(r['queries'] or 0 for r in episodes),
        'checks':sum(r['checks'] for r in episodes),'repairs':sum(r['repairs'] for r in episodes),
        'episode_rows':episodes,'scope':'PSM component pilot; no full A/B/stack/joint, ECM or online model-escalation evidence',
        'interpretation':['Check values include conditional repair effects; not pure information value.',
            'Failure without any flag is an episode-level proxy, not event-level false-negative rate.',
            'A repair on a successful no-check control is unnecessary for completion, not necessarily useless for cost.',
            'Calibration is empirical and has three scene clusters; no population safety guarantee.']}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--through-round',type=int,choices=(0,))
    args=p.parse_args()
    try:result=audit(args.root.resolve(),args.through_round)
    except Exception as exc:result={'complete_valid':False,'errors':[{'type':type(exc).__name__,'message':str(exc)}],'auditor_sha256':sha(__file__)}
    write_new(args.out,result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('episode_rows','evaluation_comparisons','invalid_applications')}))
    return 0 if result['complete_valid'] else 2


if __name__=='__main__':raise SystemExit(main())
