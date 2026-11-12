"""Audit terminal diagnosis pilot, including decisions, ancestry and all costs."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.program_learning.artifacts import read,write_new,sha,digest,verify_seal,validate_program
from repro.program_learning.active import ActiveDiagnosis
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.diagnosis import validate_submission,candidate_program,DIAGNOSIS_TOOL
from repro.repair.generation import _strict_json,_usage


def need(condition,message):
    if not condition:raise ValueError(message)


def audit(out):
    m=verify_seal(read(out/'manifest.json'));report=read(out/'pilot-results.json')
    need(report['manifest_sha256']==m['sha256'],'report manifest mismatch')
    need(report['status']=='pilot_finished_not_full_study','pilot not terminal')
    files=m['implementation']['pilot_files']|m['implementation']['proposal_dependencies']
    for p,h in files.items():need(sha(ROOT/p)==h,'code drift: '+p)
    ledgers={'shared':BudgetLedger(out/'shared-proposal-budget',{'model_call':m['model_calls'],'rollout':0},owner='shared_proposals')}
    ledgers.update({a:BudgetLedger(out/(a+'-budget'),{'model_call':0,'rollout':m['rollouts_per_arm']},owner=a) for a in m['arms']})
    summaries={a:l.summary() for a,l in ledgers.items()}
    for a,s in summaries.items():need(s['unsettled']==0,'unsettled budget: '+a)
    need(summaries['shared']==report['shared_model_cost'],'shared budget mismatch')
    for a in m['arms']:need(summaries[a]==report['arm_costs'][a],'arm budget mismatch')
    known_claims={a:{x['claim']['sha256']:x for x in s['attempts']} for a,s in summaries.items()}
    seen={a:set() for a in summaries};rows=[];proposal_rows=[]
    for c in m['cases']:
        for name,h in c['input_hashes'].items():need(sha(out/c['input']/name)==h,'input changed')
        parent=read(out/c['input']/'parent.json');validate_program(parent,verify_native=True)
        need(parent['sha256']==c['parent_sha256'],'parent differs')
        pd=out/'proposals'/c['id'];r=read(pd/'result.json');claim=verify_seal(read(pd/'claim.json'))
        entry=known_claims['shared'][claim['sha256']];seen['shared'].add(claim['sha256'])
        need(entry['receipt']['evidence_sha256']==sha(pd/'result.json'),'proposal receipt differs')
        need((pd/'request.body.json').read_bytes()==(out/c['input']/'request.json').read_bytes(),'request differs')
        need(r['request_sha256']==sha(pd/'request.body.json')==claim['proposal_sha256'],'request hash differs')
        need(r['tool_sha256']==digest(DIAGNOSIS_TOOL),'submission tool differs')
        tokens=None
        if (pd/'response.body').exists():
            need(sha(pd/'response.body')==r['response_sha256'],'response changed')
            payload=_strict_json((pd/'response.body').read_text(encoding='utf-8'))
            try:tokens=_usage(payload)
            except (ValueError,TypeError):pass
            need(tokens==r['tokens'],'provider token counters differ')
        expected_cost={'tokens':tokens['total_tokens'] if tokens else None,
            'wall_s':r['wall_s'],'http_attempts':r['http_attempts']}
        need(entry['receipt']['costs']==expected_cost,'proposal cost mismatch')
        proposal_rows.append({'case':c['id'],'status':r['status'],'tokens':tokens,
                             'result_sha256':sha(pd/'result.json')})
        if r['status']!='valid_proposal':
            need(not (pd/'submission.json').exists(),'invalid proposal has accepted submission')
            continue
        need(payload['model']=='gpt-6-astra' and tokens is not None,'provider identity/usage missing')
        s=read(pd/'submission.json')
        args=_strict_json(payload['choices'][0]['message']['tool_calls'][0]['function']['arguments'])
        need(s==validate_submission(args,parent),'validated submission differs')
        need(sha(pd/'submission.json')==r['submission_sha256'],'submission hash differs')
        programs={name:candidate_program(parent,candidate,{'path':(pd/'submission.json').relative_to(ROOT).as_posix(),
            'sha256':sha(pd/'submission.json')}) for name,candidate in s['candidates'].items()}
        for arm in m['arms']:
            diagnosis=ActiveDiagnosis(s['prediction_model']);remaining=4*parent['max_episode_steps']
            for pair in range(m['pairs_per_case']):
                base=out/arm/c['id'];decision=read(base/f'decision-{pair}.json')
                expected=diagnosis.choose(remaining)
                selected=expected['selected']['experiment'] if expected['selected'] else None
                if arm=='random':selected=c['random_schedule'][pair]
                expected.update(actual_selected=selected,arm=arm,remaining_simulation_step_cap=remaining)
                need(decision==expected,'acquisition decision differs')
                if selected is None:break
                results=[];receipts=[];valid=True
                for variant,program in (('original',parent),('intervention',programs[selected])):
                    dest=base/f'pair{pair}-{variant}';job_path=base/(dest.name+'-job.json');job=read(job_path)
                    receipt=read(dest/'receipt.json');process=read(dest/'process.json')
                    need(job['manifest_sha256']==m['sha256'] and job['program']==program,'job lineage differs')
                    need(job['case']=={'id':dest.relative_to(out).as_posix(),'seed':c['seeds'][pair],'condition':'clean'},'case differs')
                    need(job['implementation']==m['implementation']['runtime'],'job runtime differs')
                    claim=verify_seal(job['claim']);entry=known_claims[arm][claim['sha256']]
                    need(claim['sha256'] not in seen[arm],'duplicate physical claim');seen[arm].add(claim['sha256'])
                    need(claim['proposal_sha256']==digest({'program':program['sha256'],'case':job['case']}),'rollout proposal differs')
                    need(entry['receipt']['evidence_sha256']==sha(dest/'receipt.json'),'rollout receipt link differs')
                    need(receipt['job_sha256']==sha(job_path) and receipt['process_sha256']==sha(dest/'process.json'),'process/job changed')
                    result=read(dest/'result.json') if (dest/'result.json').exists() else None
                    actual_valid=bool(not process['exit_code'] and not process['timed_out'] and result
                        and result['status']=='completed' and result['error'] is None)
                    need(actual_valid==receipt['valid_execution'],'execution validity mismatch')
                    if result:
                        need(receipt['result_sha256']==sha(dest/'result.json'),'result changed')
                        for p,h in result['evidence_sha256'].items():need(sha(dest/p)==h,'episode evidence changed: '+p)
                        need(read(dest/'program.json')==program and result['program_sha256']==program['sha256'],'executed program differs')
                        need(result['model_calls']==0 and result['model_tokens']==0,'unexpected online generation')
                        need(result['max_episode_steps']==parent['max_episode_steps'],'native horizon differs')
                        need(result['env_steps']<=parent['max_episode_steps'],'native horizon exceeded')
                        traces=read(dest/'public_trace.json')
                        need(result['public_state_queries']==sum(x['name']=='view_env_state' for x in traces),'query count differs')
                    costs={'env_steps':result.get('env_steps') if result else None,
                        'public_state_queries':result.get('public_state_queries') if result else None,
                        'wall_s':result.get('total_wall_s') if result else None}
                    need(entry['receipt']['costs']==costs,'rollout costs differ')
                    receipts.append(receipt);results.append(result);valid &= actual_valid
                evidence=read(base/f'pair-{pair}.json')
                need(evidence=={'original':receipts[0],'intervention':receipts[1],'selected':selected,
                    'decision_sha256':sha(base/f'decision-{pair}.json')},'pair evidence differs')
                if not valid:
                    rows.append({'case':c['id'],'arm':arm,'pair':pair,'status':'execution_fault'});break
                p0,p1=results
                for field in ('initial_scene_sha256','initial_observation_sha256','initial_images',
                              'trajectory_seed','trajectory_sha256','scenario_sha256'):
                    need(field in p0 and field in p1 and p0[field]==p1[field],'pair initial state differs')
                remaining-=p0['env_steps']+p1['env_steps']
                outcome=str(int(p0['success']))+str(int(p1['success']))
                update=diagnosis.observe(selected,outcome,pair_cluster=f"{c['id']}-scene{pair}",
                    attempt_ids=[p0['id'],p1['id']],evidence_sha256=digest(evidence))
                need(read(base/f'posterior-{pair}.json')==update,'posterior differs')
                row={'case':c['id'],'arm':arm,'pair':pair,'selected':selected,'outcome':outcome,
                    'steps':p0['env_steps']+p1['env_steps'],'posterior':dict(diagnosis.posterior),
                    'stopping':diagnosis.stopping(**m['stopping'])}
                rows.append(row)
                if row['stopping']['stop']:break
    for arm,claims in known_claims.items():need(set(claims)==seen[arm],'unaccounted attempt: '+arm)
    expected_rows=[]
    for p in proposal_rows:
        if p['status']!='valid_proposal':expected_rows.append({'case':p['case'],'status':p['status']})
        expected_rows.extend(x for x in rows if x['case']==p['case'])
    need(expected_rows==report['rows'],'reported outcomes/posteriors differ')
    summary={arm:{'pairs':sum(x.get('arm')==arm and 'outcome' in x for x in rows),
        'gains':sum(x.get('arm')==arm and x.get('outcome')=='01' for x in rows),
        'regressions':sum(x.get('arm')==arm and x.get('outcome')=='10' for x in rows),
        'unchanged_success':sum(x.get('arm')==arm and x.get('outcome')=='11' for x in rows),
        'unchanged_failure':sum(x.get('arm')==arm and x.get('outcome')=='00' for x in rows),
        'simulation_steps':sum(x['receipt']['costs']['env_steps'] or 0 for x in summaries[arm]['attempts']),
        'state_queries':sum(x['receipt']['costs']['public_state_queries'] or 0 for x in summaries[arm]['attempts'])}
        for arm in m['arms']}
    return {'schema':'program-learning-diagnosis-pilot-audit-v1','complete_valid':True,
        'manifest_sha256':m['sha256'],'results_sha256':sha(out/'pilot-results.json'),
        'auditor_sha256':sha(__file__),'errors':[],'proposal_results':proposal_rows,'arms':summary,
        'actual_model_attempts':len(seen['shared']),
        'actual_rollouts':sum(len(seen[a]) for a in m['arms']),
        'known_tokens':sum(p['tokens']['total_tokens'] for p in proposal_rows if p['tokens']),
        'unknown_token_attempts':sum(p['tokens'] is None for p in proposal_rows),
        'rows':rows,'scope':'development mechanism pilot; no full-method or transfer claim'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    try:result=audit(args.root.resolve())
    except Exception as exc:
        result={'schema':'program-learning-diagnosis-pilot-audit-v1','complete_valid':False,
                'errors':[{'type':type(exc).__name__,'message':str(exc)}],'auditor_sha256':sha(__file__)}
    write_new(args.out,result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('rows','proposal_results')}))
    return 0 if result['complete_valid'] else 2


if __name__=='__main__':raise SystemExit(main())
