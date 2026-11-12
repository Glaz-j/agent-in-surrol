"""Audit operator proposal lineage, physical search, selection and held-out use."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.operator_learning.edits import apply_operator
from repro.operator_learning.proposal import TOOL,SYSTEM,validate_population
from repro.program_learning.artifacts import read,write_new,sha,digest,verify_seal,validate_program
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes
from repro.repair.generation import _strict_json,_usage
from run_operator_learning_pilot import fitness,choose,feedback,implementation


def need(condition,message):
    if not condition:raise ValueError(message)


def audit(out):
    m=verify_seal(read(out/'manifest.json'));report=read(out/'results.json')
    need(m['implementation']==implementation(),'implementation drift')
    need(report['manifest_sha256']==m['sha256'] and report['status']=='component_pilot_finished','terminal report/manifest mismatch')
    for p,h in m['input_sha256'].items():need(sha(out/p)==h,'initial request/view drift')
    ledger=BudgetLedger(out/'budget',{'model_call':m['model_calls'],'rollout':m['max_rollouts']},owner='operator_learning')
    summary=ledger.summary();need(summary==report['budget'] and not summary['unsettled'],'budget mismatch or unsettled attempt')
    entries={x['claim']['sha256']:x for x in summary['attempts']};seen=set();episode_rows=[]
    dev=[c for c in m['cases'] if c['split']=='development'];transfer=[c for c in m['cases'] if c['split']=='transfer']
    need(len(dev)==4 and len(transfer)==8,'split coverage differs')

    def matrix(cases,label,operator,ref):
        data=read(out/'matrices'/(label+'.json'))
        need(set(data)=={c['id'] for c in cases},'matrix case coverage differs')
        for c in cases:
            need(sha(out/c['program_path'])==c['program_sha256'],'parent changed')
            parent=read(out/c['program_path']);validate_program(parent)
            if operator is None:expected={'status':'baseline','program':parent,'edits':[]}
            else:
                try:expected=apply_operator(parent,operator,ref)
                except Exception as exc:expected={'status':'invalid_application','error_type':type(exc).__name__}
            application=read(out/'applications'/label/(c['id']+'.json'))
            need(application==expected,'operator compilation or edit record differs')
            row=data[c['id']]
            if application['status']=='invalid_application':
                need(row=={'result':None,'receipt':None,'application_status':'invalid_application','edit_count':0},'invalid application row differs')
                continue
            dest=out/label/c['id']/'pair0-program';job_path=dest.parent/'pair0-program-job.json'
            job=read(job_path);process=read(dest/'process.json');receipt=read(dest/'receipt.json')
            claim=verify_seal(job['claim']);entry=entries[claim['sha256']]
            need(claim['sha256'] not in seen,'physical claim reused');seen.add(claim['sha256'])
            need(job['manifest_sha256']==m['sha256'] and job['program']==application['program'],'job ancestry differs')
            need(job['implementation']==m['implementation']['runtime'],'runtime identity differs')
            need(job['case']=={'id':dest.relative_to(out).as_posix(),'seed':c['seeds'][0],'condition':'clean'},'executed scene differs')
            need(claim['proposal_sha256']==digest({'program':application['program']['sha256'],'case':job['case']}),'claim input differs')
            need(entry['receipt']['evidence_sha256']==sha(dest/'receipt.json'),'settlement link differs')
            need(receipt['job_sha256']==sha(job_path) and receipt['process_sha256']==sha(dest/'process.json'),'job/process evidence differs')
            result=read(dest/'result.json') if (dest/'result.json').exists() else None
            valid=bool(not process['exit_code'] and not process['timed_out'] and result and result['status']=='completed' and result['error'] is None)
            need(receipt['valid_execution']==valid,'execution validity differs')
            if result:
                need(receipt['result_sha256']==sha(dest/'result.json'),'episode result changed')
                for p,h in result['evidence_sha256'].items():need(sha(dest/p)==h,'episode artifact changed: '+p)
                need(read(dest/'program.json')==application['program'] and result['program_sha256']==application['program']['sha256'],'executed program differs')
                need(result['model_calls']==0 and result['model_tokens']==0,'unexpected online model cost')
                need(result['max_episode_steps']==parent['max_episode_steps'] and result['env_steps']<=parent['max_episode_steps'],'horizon changed')
                need(result['public_state_queries']==sum(x['name']=='view_env_state' for x in read(dest/'public_trace.json')),'query cost differs')
            costs={'env_steps':result.get('env_steps') if result else None,'public_state_queries':result.get('public_state_queries') if result else None,
                'wall_s':result.get('total_wall_s') if result else None}
            need(entry['receipt']['costs']==costs,'episode cost differs')
            need(row=={'result':result,'receipt':receipt,'result_path':f'{label}/{c["id"]}/pair0-program/result.json',
                'application_status':application['status'],'edit_count':len(application['edits'])},'matrix result differs')
            episode_rows.append({'label':label,'case':c['id'],'task':c['task'],'source':c['source'],
                'seed':c['seeds'][0],'valid':valid,'success':result.get('success') if result else None,
                'env_steps':costs['env_steps'],'queries':costs['public_state_queries'],'application':application['status'],
                'edits':len(application['edits']),'result_sha256':sha(dest/'result.json') if result else None})
        return data

    def check_pairs(candidate,baseline):
        for c,row in candidate.items():
            if not row['receipt'] or not row['receipt']['valid_execution']:continue
            a=row['result'];b=baseline[c]['result']
            need(b is not None,'missing paired original')
            for key in ('initial_scene_sha256','initial_observation_sha256','initial_images','trajectory_seed','trajectory_sha256','scenario_sha256'):
                need(key in a and key in b and a[key]==b[key],'paired initial state mismatch')

    baseline=matrix(dev,'development_baseline',None,None)
    scores={'baseline':fitness(baseline,baseline,is_baseline=True)};all_ops={};matrices={};refs={};selections=[];generations=[]
    for generation in range(m['generations']):
        pd=out/'proposals'/f'round{generation}'
        if generation==1 and not all_ops:
            need(not pd.exists(),'unexpected extra generation');break
        r=read(pd/'result.json');claim=verify_seal(read(pd/'claim.json'));entry=entries[claim['sha256']]
        need(claim['sha256'] not in seen,'model claim reused');seen.add(claim['sha256'])
        need(entry['receipt']['evidence_sha256']==sha(pd/'result.json'),'proposal settlement mismatch')
        if generation==0:expected=(out/'request-round0.json').read_bytes()
        else:
            view=feedback(out,all_ops,matrices,scores,baseline);view['training_context']=read(out/'learner-view.json')
            need(view==read(out/'feedback-round1.json'),'feedback differs from development evidence')
            expected=request_bytes([{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],TOOL)
            need(expected==(out/'request-round1.json').read_bytes(),'feedback request differs')
        need(expected==(pd/'request.body.json').read_bytes(),'sent request differs')
        need(sha(pd/'request.body.json')==r['request_sha256']==claim['proposal_sha256'],'request digest differs')
        need(r['tool_sha256']==digest(TOOL),'tool contract differs')
        tokens=None
        if (pd/'response.body').exists():
            need(sha(pd/'response.body')==r['response_sha256'],'response changed')
            payload=_strict_json((pd/'response.body').read_text(encoding='utf-8'))
            try:tokens=_usage(payload)
            except (ValueError,TypeError):pass
        need(tokens==r['tokens'],'provider usage differs')
        need(entry['receipt']['costs']=={'tokens':tokens['total_tokens'] if tokens else None,'wall_s':r['wall_s'],'http_attempts':r['http_attempts']},'model costs differ')
        generations.append({'generation':generation,'status':r['status'],'tokens':tokens})
        if r['status']=='valid_proposal':
            need(payload['model']=='gpt-6-astra' and tokens is not None,'provider identity/usage invalid')
            value=_strict_json(payload['choices'][0]['message']['tool_calls'][0]['function']['arguments'])
            submitted=validate_population(value,parents=list(all_ops),round_index=generation)
            need(submitted==read(pd/'submission.json') and sha(pd/'submission.json')==r['submission_sha256'],'submission differs')
            for op in submitted['operators']:
                oid=op['id'];ref={'path':(pd/'submission.json').relative_to(ROOT).as_posix(),'sha256':sha(pd/'submission.json')}
                all_ops[oid]=op;refs[oid]=ref
                data=matrix(dev,'development_'+oid,op,ref);check_pairs(data,baseline)
                matrices[oid]=data;scores[oid]=fitness(data,baseline)
        selection={'generation':generation,'selected':choose(scores),'scores':dict(scores),'proposal_result_sha256':sha(pd/'result.json')}
        need(selection==read(out/f'selection-round{generation}.json'),'selection differs from frozen objective')
        selections.append(selection)
    need(generations==report['generations'] and scores==report['development_scores'],'search summary differs')
    selected={'initial':selections[0]['selected'] if selections else 'baseline','evolved':selections[-1]['selected'] if selections else 'baseline'}
    need(read(out/'transfer-selection.json')=={'selected':selected,'development_scores':scores,'transfer_used_for_selection':False},'transfer selection differs')
    need(selected==report['selected'],'reported selection differs')
    tb=matrix(transfer,'transfer_baseline',None,None);transfer_scores={};transfer_comparisons={}
    for arm,oid in selected.items():
        data=matrix(transfer,'transfer_'+arm,all_ops.get(oid),refs.get(oid));check_pairs(data,tb)
        transfer_scores[arm]=fitness(data,tb,is_baseline=oid=='baseline')
        comparisons=[]
        for c in transfer:
            row=data[c['id']];base=tb[c['id']];valid=bool(row['receipt'] and row['receipt']['valid_execution'] and base['receipt']['valid_execution'])
            same_actions=None
            if valid:
                left=read((out/row['result_path']).parent/'actions.json')
                right=read((out/base['result_path']).parent/'actions.json')
                same_actions=[x['applied'] for x in left]==[x['applied'] for x in right]
            comparisons.append({'case':c['id'],'task':c['task'],'source':c['source'],'seed':c['seeds'][0],
                'valid':valid,'structurally_covered':row['application_status']=='applied',
                'structural_edits':row['edit_count'],'same_applied_actions_as_original':same_actions,
                'original_success':base['result']['success'] if base['result'] else None,
                'candidate_success':row['result']['success'] if row['result'] else None,
                'original_steps':base['result']['env_steps'] if base['result'] else None,
                'candidate_steps':row['result']['env_steps'] if row['result'] else None,
                'original_queries':base['result']['public_state_queries'] if base['result'] else None,
                'candidate_queries':row['result']['public_state_queries'] if row['result'] else None})
        transfer_comparisons[arm]=comparisons
    need(transfer_scores==report['transfer_scores'],'transfer summary differs')
    need(seen==set(entries),'unaccounted model or physical attempt')
    return {'schema':'operator-learning-pilot-audit-v1','complete_valid':True,'errors':[],
        'manifest_sha256':m['sha256'],'results_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
        'generations':generations,'operator_count':len(all_ops),'development_scores':scores,'selected':selected,
        'transfer_scores':transfer_scores,'transfer_comparisons':transfer_comparisons,
        'physical_attempts':len(episode_rows),'model_attempts':len(generations),
        'known_tokens':sum(g['tokens']['total_tokens'] for g in generations if g['tokens']),
        'unknown_token_attempts':sum(g['tokens'] is None for g in generations),
        'simulation_steps':sum(x['env_steps'] or 0 for x in episode_rows),
        'state_queries':sum(x['queries'] or 0 for x in episode_rows),
        'invalid_applications':sum(x['application_status']=='invalid_application' for mat in matrices.values() for x in mat.values()),
        'coverage_interpretation':'Syntactic matching only. A matched replacement may keep original behavior through a runtime guard; action equality is reported separately.',
        'episode_rows':episode_rows,'scope':'component induction/evolution/transfer pilot; full A/B/stack/joint and both other studies remain incomplete'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    try:r=audit(args.root.resolve())
    except Exception as exc:r={'complete_valid':False,'errors':[{'type':type(exc).__name__,'message':str(exc)}],'auditor_sha256':sha(__file__)}
    write_new(args.out,r);print(json.dumps({k:v for k,v in r.items() if k not in ('episode_rows','transfer_comparisons','development_scores')}))
    return 0 if r['complete_valid'] else 2


if __name__=='__main__':raise SystemExit(main())
