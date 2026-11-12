"""Audit source-failure validation without turning shared controls into samples."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.program_learning.artifacts import read,write_new,sha,digest,verify_seal,validate_program
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.diagnosis import candidate_program


def need(condition,message):
    if not condition:raise ValueError(message)


def action_prefix(left,right):
    exact=0;near=0
    for a,b in zip(left,right):
        if a['applied']!=b['applied']:break
        exact+=1
    for a,b in zip(left,right):
        if len(a['applied'])!=len(b['applied']) or any(abs(x-y)>1e-7 for x,y in zip(a['applied'],b['applied'])):break
        near+=1
    return {'exact_applied_action_prefix':exact,'prefix_with_absolute_tolerance_1e_7':near,
            'left_actions':len(left),'right_actions':len(right),
            'interpretation':'Observed action-prefix agreement only; not proof of a single isolated causal change.'}


def audit(out):
    m=verify_seal(read(out/'manifest.json'));report=read(out/'results.json')
    need(report['manifest_sha256']==m['sha256'],'manifest mismatch')
    pm_path=ROOT/m['pilot_manifest_path'];pm=verify_seal(read(pm_path))
    need(pm['sha256']==m['pilot_manifest_sha256'],'pilot manifest mismatch')
    for p,h in m['implementation']['validation_files'].items():need(sha(ROOT/p)==h,'validation code drift')
    ledger=BudgetLedger(out/'budget',{'model_call':0,'rollout':m['max_rollouts']},owner='failure_validation')
    summary=ledger.summary();need(summary==report['budget'],'budget differs')
    need(not summary['unsettled'],'unsettled attempts')
    claims={e['claim']['sha256']:e for e in summary['attempts']};seen=set();rows=[];prefixes=[]
    for c in m['cases']:
        pc=next(x for x in pm['cases'] if x['id']==c['id']);pilot=pm_path.parent
        parent=read(pilot/pc['input']/'parent.json');validate_program(parent,verify_native=True)
        pd=pilot/'proposals'/c['id'];s=read(pd/'submission.json');r=read(pd/'result.json')
        need(r['status']=='valid_proposal' and sha(pd/'submission.json')==r['submission_sha256'],'proposal differs')
        expected_programs={'original':parent,**{name:candidate_program(parent,candidate,{
            'path':(pd/'submission.json').relative_to(ROOT).as_posix(),'sha256':sha(pd/'submission.json')})
            for name,candidate in s['candidates'].items()}}
        results={};receipts={}
        for variant,item in c['programs'].items():
            program=read(out/item['path']);need(sha(out/item['path'])==item['sha256'],'frozen program changed')
            need(program==expected_programs[variant],'program not from frozen proposal')
            dest=out/'validation'/c['id']/f'pair0-{variant}';job_path=dest.parent/(dest.name+'-job.json')
            job=read(job_path);receipt=read(dest/'receipt.json');process=read(dest/'process.json')
            claim=verify_seal(job['claim']);entry=claims[claim['sha256']]
            need(claim['sha256'] not in seen,'duplicate claim');seen.add(claim['sha256'])
            need(job['program']==program and job['manifest_sha256']==m['sha256'],'job program/manifest differs')
            need(job['case']=={'id':dest.relative_to(out).as_posix(),'seed':c['seeds'][0],'condition':'clean'},'case differs')
            need(claim['proposal_sha256']==digest({'program':program['sha256'],'case':job['case']}),'claimed input differs')
            need(receipt['job_sha256']==sha(job_path) and receipt['process_sha256']==sha(dest/'process.json'),'job/process changed')
            need(entry['receipt']['evidence_sha256']==sha(dest/'receipt.json'),'settlement differs')
            result=read(dest/'result.json') if (dest/'result.json').exists() else None
            valid=bool(not process['exit_code'] and not process['timed_out'] and result and
                       result['status']=='completed' and result['error'] is None)
            need(valid==receipt['valid_execution'],'execution classification differs')
            if result:
                need(receipt['result_sha256']==sha(dest/'result.json'),'result changed')
                need(result['max_episode_steps']==parent['max_episode_steps'] and result['env_steps']<=parent['max_episode_steps'],'horizon changed')
                need(result['model_calls']==0 and result['model_tokens']==0,'unexpected model call')
                for p,h in result['evidence_sha256'].items():need(sha(dest/p)==h,'evidence changed: '+p)
                need(read(dest/'program.json')==program,'executed program differs')
                need(result['public_state_queries']==sum(x['name']=='view_env_state' for x in read(dest/'public_trace.json')),'query count differs')
            costs={'env_steps':result.get('env_steps') if result else None,
                'public_state_queries':result.get('public_state_queries') if result else None,
                'wall_s':result.get('total_wall_s') if result else None}
            need(entry['receipt']['costs']==costs,'cost differs')
            results[variant]=result;receipts[variant]=receipt
        baseline=results['original'];reference=read(ROOT/c['reference_path'])
        need(sha(ROOT/c['reference_path'])==c['reference_sha256']==pc['training_result_sha256'],'reference differs')
        fields=('initial_scene_sha256','initial_observation_sha256','initial_images','trajectory_seed','trajectory_sha256','scenario_sha256')
        if receipts['original']['valid_execution']:
            need(not baseline['success'] and all(baseline[f]==reference[f] for f in fields),'failure not reproduced')
            for filename in ('actions.json','final_state.json'):
                need(read((ROOT/c['reference_path']).parent/filename)==read(out/'validation'/c['id']/'pair0-original'/filename),'original trajectory changed')
        for variant in ('e0','e1'):
            intervention=results[variant];valid=receipts['original']['valid_execution'] and receipts[variant]['valid_execution']
            if valid:need(all(baseline[f]==intervention[f] for f in fields),'paired initial states differ')
            rows.append({'case':c['id'],'task':c['task'],'intervention':variant,'valid_pair':bool(valid),
                'original_success':baseline.get('success') if baseline else None,
                'intervention_success':intervention.get('success') if intervention else None,
                'original_receipt':receipts['original'],'intervention_receipt':receipts[variant],
                'eligible_patch_example':bool(valid and not baseline['success'] and intervention['success'])})
        action_dir=out/'validation'/c['id']
        if all(receipts[v]['valid_execution'] for v in ('original','e0','e1')):
            actions={v:read(action_dir/f'pair0-{v}'/'actions.json') for v in ('original','e0','e1')}
            prefixes.append({'case':c['id'],**{f'{a}_vs_{b}':action_prefix(actions[a],actions[b])
                for a,b in (('original','e0'),('original','e1'),('e0','e1'))}})
    need(rows==report['rows'],'reported validation differs')
    need(seen==set(claims),'unaccounted attempt')
    return {'schema':'program-learning-failure-validation-audit-v1','complete_valid':True,'errors':[],
        'manifest_sha256':m['sha256'],'results_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
        'physical_attempts':len(seen),'shared_original_controls':len(m['cases']),
        'intervention_comparisons':len(rows),'verified_repairs':sum(x['eligible_patch_example'] for x in rows),
        'simulation_steps':sum(x['receipt']['costs']['env_steps'] or 0 for x in summary['attempts']),
        'state_queries':sum(x['receipt']['costs']['public_state_queries'] or 0 for x in summary['attempts']),
        'new_model_calls':0,'proposal_costs_ref':m['pilot_manifest_path'],
        'action_prefix_diagnostics':prefixes,
        'patches':[{'case':x['case'],'intervention':x['intervention'],'task':x['task']} for x in rows if x['eligible_patch_example']],
        'scope':'known failure development validation; comparisons share three initial scenes, not six independent samples'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    try:r=audit(args.root.resolve())
    except Exception as exc:r={'complete_valid':False,'errors':[{'type':type(exc).__name__,'message':str(exc)}]}
    write_new(args.out,r);print(json.dumps(r));return 0 if r['complete_valid'] else 2


if __name__=='__main__':raise SystemExit(main())
