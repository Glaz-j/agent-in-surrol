"""Verify the terminal fix without claiming new model samples or free inference."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.monitor_continuation.transport import NativeTerminalTransport,canonical_request
from repro.monitor_learning.learning import runtime_valid
from repro.program_learning.artifacts import read,write_new,sha,digest,verify_seal
from repro.program_learning.budget import BudgetLedger
from run_monitor_runtime_preflight import pair_check
from run_monitor_runtime_terminal import implementation


def need(condition,message):
    if not condition:raise ValueError(message)


def audit(out):
    m=verify_seal(read(out/'manifest.json'));report=read(out/'results.json')
    need(m['implementation']==implementation(),'implementation drift')
    need(report['status']=='finished' and report['manifest_sha256']==m['sha256'],'terminal report differs')
    need(sha(ROOT/m['source_audit']['path'])==m['source_audit']['sha256'],'source audit changed')
    ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner']);summary=ledger.summary()
    need(summary==report['budget'] and summary['consumed']=={'model_call':0,'rollout':3} and not summary['unsettled'],'cost/coverage mismatch')
    entries={e['claim']['sha256']:e for e in summary['attempts']};seen=set();rows=[]
    need(set(report['rows'])=={c['id'] for c in m['cases']},'case coverage differs')
    for c in m['cases']:
        need(sha(ROOT/c['source_job'])==c['source_job_sha256'] and sha(ROOT/c['source_result'])==c['source_result_sha256'],'source case changed')
        source=read(ROOT/c['source_job']);old=read(ROOT/c['source_result']);old_dir=(ROOT/c['source_result']).parent
        old_model=ROOT/c['model_source']
        for p,h in c['model_files'].items():need(sha(old_model/p)==h,'historical model artifact changed')
        dest=out/c['id'];jp=out/(c['id']+'-job.json');job=read(jp);claim=verify_seal(job['claim']);entry=entries[claim['sha256']]
        need(claim['sha256'] not in seen,'physical claim reused');seen.add(claim['sha256'])
        case={**source['case'],'id':c['id']}
        need(claim['proposal_sha256']==digest({'program':source['program']['sha256'],'case':case,'source_job_sha256':c['source_job_sha256']}),'claim input differs')
        expected={**source,'case':case,'implementation':m['implementation'],'manifest_sha256':m['sha256'],'claim':claim,
            'out':dest.relative_to(ROOT).as_posix(),'budget_path':(out/'budget').relative_to(ROOT).as_posix(),
            'budget_limits':m['limits'],'budget_owner':m['budget_owner'],'replay_sources':[c['model_source']]}
        need(job==expected,'correction job differs')
        process=read(dest/'process.json');result=read(dest/'result.json');receipt=read(dest/'receipt.json')
        valid=runtime_valid(dest,result,process)
        need(receipt=={'job_sha256':sha(jp),'process_sha256':sha(dest/'process.json'),'result_sha256':sha(dest/'result.json'),'valid':valid},'receipt differs')
        need(report['rows'][c['id']]=={'result':result,'receipt':receipt,'valid':valid},'result row differs')
        need(entry['receipt']['evidence_sha256']==sha(dest/'receipt.json'),'settlement link differs')
        need(entry['receipt']['status']==(('completed' if result['success'] else 'task_failure') if valid else 'runtime_error'),'disposition differs')
        need(entry['receipt']['costs']=={'env_steps':result['env_steps'],'public_state_queries':result['public_state_queries'],'wall_s':result['total_wall_s']},'cost differs')
        for p,h in result['evidence_sha256'].items():need(sha(dest/p)==h,'raw correction evidence changed')
        need(read(dest/'program.json')==source['program'] and result['program_sha256']==source['program']['sha256'],'executed program changed')
        need(result['implementation_sha256']==digest(m['implementation']),'implementation receipt differs')
        need(result['model_calls']==0 and result['model_tokens']==0 and result['unknown_model_costs']==0,'new model cost incorrectly claimed')
        need(result['max_episode_steps']==old['max_episode_steps'] and result['env_steps']<=old['max_episode_steps'],'horizon changed')
        pair_check(old,result)
        for filename in ('actions.json','final_state.json'):
            need(read(old_dir/filename)==read(dest/filename),'physical execution differs from original online episode')
        need(result['success']==old['success'] and result['public_state_queries']==old['public_state_queries'],'native outcome/query count differs')
        need(result['public_state_queries']==sum(x['name']=='view_env_state' for x in read(dest/'public_trace.json')),'query evidence differs')
        source_root=old_dir.parent.parent
        control=source_root/'control'/c['id'];control_result=read(control/'result.json')
        pair_check(control_result,result)
        selected=read(source_root/'checkpoint-selection.json')[c['id']]['point']
        need(read(dest/'allocation/decisions'/f'{selected["index"]:03d}.json')['checkpoint']==selected,'corrected pre-treatment observation differs')
        before=read(control/'actions.json');after=read(dest/'actions.json')
        need([a['applied'] for a in before[:selected['step']]]==[a['applied'] for a in after[:selected['step']]],'corrected pre-treatment actions differ')
        allocation=read(dest/'allocation-summary.json')
        transcript=read(dest/'native_runtime/messages.json')
        with tempfile.TemporaryDirectory(prefix='pyrua-terminal-audit-') as d:
            transport=NativeTerminalTransport(source['program'],source['policy'],Path(d)/'allocation',None,replay_sources=[old_model])
            for i,message in enumerate(transcript):
                if message.get('role')!='assistant':continue
                _,payload=transport('',{'messages':transcript[:i]},75)
                need(payload['choices'][0]['message']==message,'continuation replay differs')
            need(transport.summary()==allocation,'allocation summary differs')
            need(transport.journal.read_bytes()==(dest/'allocation/dispatch.jsonl').read_bytes(),'dispatch sequence differs')
        need(allocation['replayed_model_calls']==1 and allocation['model_calls']==0,'replayed/requested calls conflated')
        pd=dest/'allocation/models/0';replay=read(pd/'replay.json')
        need(not (pd/'claim.json').exists(),'historical replay carries a new model claim')
        expected={'source':c['model_source'],'request_sha256':sha(old_model/'request.body.json'),'response_sha256':sha(old_model/'response.body'),
            'result_sha256':sha(old_model/'result.json'),'submission_sha256':sha(old_model/'submission.json'),
            'replay_request_sha256':sha(pd/'replay-request.body.json'),
            'canonical_request_sha256':digest(canonical_request((pd/'replay-request.body.json').read_bytes())),
            'ignored_context_fields':['recent_public_outputs[*].elapsed_s'],'new_model_calls':0,'new_tokens':0}
        need(replay==expected,'archived-response provenance differs')
        need(canonical_request((pd/'replay-request.body.json').read_bytes())==canonical_request((old_model/'request.body.json').read_bytes()),'replay changed model context')
        rows.append({'case':c['id'],'old_valid':read(old_dir/'receipt.json')['valid'],'corrected_valid':valid,
            'native_success':result['success'],'control_success':control_result['success'],'same_control_prefix':True,
            'same_initial_state':True,'same_physical_actions':True,'same_final_state':True,
            'steps':result['env_steps'],'queries':result['public_state_queries'],'native_terminal_boundaries':allocation['native_terminal_boundaries'],
            'source_result_sha256':c['source_result_sha256'],'corrected_result_sha256':sha(dest/'result.json')})
    need(seen==set(entries),'unaccounted correction attempt')
    return {'schema':'monitor-native-terminal-audit-v1','complete_valid':True,'errors':[],
        'manifest_sha256':m['sha256'],'results_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
        'physical_attempts':3,'valid_executions':sum(r['corrected_valid'] for r in rows),'new_model_calls':0,'new_tokens':0,
        'replayed_historical_model_responses':3,'valid_completions':sum(r['corrected_valid'] and r['native_success'] for r in rows),
        'simulation_steps':sum(r['steps'] for r in rows),'state_queries':sum(r['queries'] for r in rows),'rows':rows,
        'scope':'paired implementation correction with fixed historical repair bodies; not new independent model trials or inference-latency evidence'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    try:r=audit(args.root.resolve())
    except Exception as exc:r={'complete_valid':False,'errors':[{'type':type(exc).__name__,'message':str(exc)}],'auditor_sha256':sha(__file__)}
    write_new(args.out,r);print(json.dumps(r));return 0 if r['complete_valid'] else 2


if __name__=='__main__':raise SystemExit(main())
