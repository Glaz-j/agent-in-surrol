"""Independently reconstruct boundary proposals, native execution and selection."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,write_new,sha,digest,verify_seal,validate_program
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes
from repro.repair.generation import _strict_json,_usage
from repro.monitor_learning.learning import runtime_valid
from repro.monitor_factorial.learning import fitness,choose,archive
from repro.boundary_learning.compiler import compile_layout
from scripts.report_monitor_factorial import replay,need
from scripts.run_boundary_learning import implementation,feedback,identical,NOOP,NO_CUT,ALL_CUT,SYSTEM,TOOL,validate_population


def audit(out):
    m=verify_seal(read(out/'manifest.json'));report=read(out/'results.json')
    need(m['implementation']==implementation(),'implementation drift')
    need(report['status'] in ('finished','no_eligible_candidate'),'study not terminal')
    for p,h in m['inputs'].items():need(sha(out/p)==h,'input drift')
    need(sha(ROOT/m['prior_failure']['path']/'result.json')==m['prior_failure']['result_sha256'],'historical failure drift')
    budget=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner']).summary()
    need(budget==report['budget'] and not budget['unsettled'],'terminal ledger differs or pending')
    entries={e['claim']['sha256']:e for e in budget['attempts']};seen=set();models=[];records={};validated=set();compiled={}
    for rnd in range(m['rounds']):
        view={'round':rnd,'context':read(out/'training-context.json'),'feedback':feedback(out,records)}
        need(read(out/'search'/f'view-{rnd}.json')==view,'adaptive model feedback differs')
        pd=out/'search'/f'proposal-{rnd}';r=read(pd/'result.json');claim=verify_seal(read(pd/'claim.json'))
        entry=entries[claim['sha256']];need(claim['sha256'] not in seen,'model reused');seen.add(claim['sha256'])
        raw=request_bytes([{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],TOOL)
        need((pd/'request.body.json').read_bytes()==raw and sha(pd/'request.body.json')==r['request_sha256']==claim['proposal_sha256'],'proposal request differs')
        need(r['tool_sha256']==digest(TOOL) and r['automatic_retries']==0,'model interface/retries differ')
        payload=None;tokens=None
        if (pd/'response.body').exists():
            need(sha(pd/'response.body')==r['response_sha256'],'response hash differs')
            try:payload=_strict_json((pd/'response.body').read_text());tokens=_usage(payload)
            except (ValueError,TypeError):pass
        need(tokens==r['tokens'],'provider usage differs')
        need(entry['receipt']['evidence_sha256']==sha(pd/'result.json'),'model settlement differs')
        need(entry['receipt']['costs']=={'tokens':tokens['total_tokens'] if tokens else None,'wall_s':r['wall_s'],'http_attempts':r['http_attempts']},'model cost differs')
        if r['status']=='valid_proposal':
            need(payload['model']=='gpt-6-astra' and r['http_status']==200 and len(payload['choices'])==1 and payload['choices'][0]['finish_reason']=='tool_calls','accepted model reply differs')
            calls=payload['choices'][0]['message']['tool_calls'];need(len(calls)==1 and calls[0]['function']['name']==TOOL['function']['name'],'proposal tool differs')
            submission=validate_population(_strict_json(calls[0]['function']['arguments']),used_ids=list(records))
            need(submission==read(pd/'submission.json') and r['submission_sha256']==sha(pd/'submission.json'),'validated proposal differs')
            ref={'path':(pd/'submission.json').relative_to(ROOT).as_posix(),'sha256':sha(pd/'submission.json')}
            for candidate in submission['pairs']:
                rec=read(out/'learning'/candidate['id']/'record.json')
                need(rec['candidate']==candidate and rec['ref']==ref,'candidate lineage differs');records[candidate['id']]=rec
        models.append({'round':rnd,'status':r['status'],'tokens':tokens,'wall_s':r['wall_s']})
    case_map={c['id']:c for c in m['cases']};rows_by_path={};episodes=[]
    need(len(case_map)==len(m['cases']),'duplicate protocol case')
    for jp in sorted(out.rglob('*-job.json')):
        job=read(jp);dest=ROOT/job['out'];c=case_map[dest.name];label=dest.parent.relative_to(out);parts=label.parts
        need(job['case']=={'id':dest.relative_to(out).as_posix(),'seed':c['seed'],'condition':c['condition']},'physical case differs')
        need(job['implementation']==m['implementation'] and job['manifest_sha256']==m['sha256'],'job protocol differs')
        claim=verify_seal(job['claim']);need(claim['sha256'] in entries and claim['sha256'] not in seen,'physical attempt reused/unclaimed');seen.add(claim['sha256'])
        entry=entries[claim['sha256']]
        need(claim['proposal_sha256']==digest({'program':job['program']['sha256'],'case':job['case'],'policy':job['policy']}),'physical claim differs')
        parent=read(out/'parents'/f'{c["program"]}.json')
        if parts[0]=='parity':
            pair,rule,ref=(None,None,{'kind':'original'}) if parts[1]=='original' else (NOOP,ALL_CUT,{'kind':'maximal_cut_parity'})
        elif parts[0]=='evaluation' and parts[1]=='original':pair,rule,ref=None,None,{'kind':'original'}
        else:
            record=records[parts[1] if parts[0]=='development' else report['selected']]
            candidate=record['candidate'];pair={k:v for k,v in candidate.items() if k!='boundary_rule'};ref=record['ref']
            rule=NO_CUT if parts[-1].startswith('base_') else candidate['boundary_rule']
        policy=None if pair is None else {'kind':'fixed','action':'check','max_model_calls':0} if parts[-1].endswith('_checks') else {'kind':'none','max_model_calls':0}
        need(job['policy']==policy,'execution policy differs')
        key=digest({'parent':parent,'pair':pair,'rule':rule,'ref':ref})
        if key not in compiled:compiled[key]={'program':parent} if pair is None else compile_layout(parent,pair,rule,ref)
        app=compiled[key]
        need(read(out/'applications'/label/f'{c["program"]}.json')==app and job['program']==app['program'],'learned layout compilation differs')
        verify_seal(job['program'])
        if job['program']['sha256'] not in validated:validate_program(job['program']);validated.add(job['program']['sha256'])
        process=read(dest/'process.json');r=read(dest/'result.json') if (dest/'result.json').exists() else None
        valid=runtime_valid(dest,r,process)
        receipt={'job_sha256':sha(jp),'process_sha256':sha(dest/'process.json'),'result_sha256':sha(dest/'result.json') if r else None,'valid':valid,'model_result_hashes':{}}
        need(read(dest/'receipt.json')==receipt and entry['receipt']['evidence_sha256']==sha(dest/'receipt.json'),'physical receipt differs')
        costs={'env_steps':r.get('env_steps') if r else None,'public_state_queries':r.get('public_state_queries') if r else None,
            'episode_wall_s_including_model_wait':r.get('total_wall_s') if r else None}
        need(entry['receipt']['costs']==costs,'settled physical cost differs')
        need(entry['receipt']['status']==(('completed' if r['success'] else 'task_failure') if valid else 'runtime_error'),'physical outcome disposition differs')
        if r:
            need(r['model_calls']==0 and r['model_tokens']==0,'unexpected runtime model call')
            need(r['implementation_sha256']==digest(m['implementation']) and r['program_sha256']==job['program']['sha256'],'executed implementation differs')
            for p,h in r['evidence_sha256'].items():need(sha(dest/p)==h,'native evidence changed')
            if 'env_steps' in r:
                need(r['env_steps']==len(read(dest/'actions.json'))<=parent['max_episode_steps'],'native horizon/actions differ')
                need(r['public_state_queries']==sum(v['name']=='view_env_state' for v in read(dest/'public_trace.json')),'state-query count differs')
            if policy is not None and (dest/'allocation-summary.json').exists():replay(dest,job)
        events=[]
        if (dest/'native_runtime/messages.json').exists():
            for message in read(dest/'native_runtime/messages.json'):
                if message.get('role')!='tool':continue
                try:output=json.loads(message['content'])
                except (ValueError,TypeError):continue
                if not isinstance(output,dict):continue
                for line in output.get('stdout','').splitlines():
                    if line.startswith('EVOLUTION_INTERVENTION '):events.append(json.loads(line.split(' ',1)[1]))
        if (dest/'allocation-summary.json').exists() and valid:
            summary=read(dest/'allocation-summary.json')
            need(len(events)==summary['interventions']['check'],'recorded checks differ from executed tool feedback')
        path=(dest/'result.json').relative_to(out).as_posix()
        rows_by_path[path]={'result':r,'valid':valid,'receipt':receipt,'model_wall_s':0. if r else None,'result_path':path}
        episodes.append({'path':dest.relative_to(out).as_posix(),'valid':valid,'success':bool(valid and r['success']),
            'steps':costs['env_steps'],'queries':costs['public_state_queries'],
            'checks':len(events),'fired_checks':sum(bool(e.get('fired')) for e in events),
            'repairs_invoked':sum(bool(e.get('repair_invoked')) for e in events)})
    need(seen==set(entries),'unaccounted physical/model attempt')
    expected_matrices={'parity/original','parity/split'}
    expected_matrices.update(f'development/{pid}/{name}' for pid in records for name in ('base_none','cut_none','base_checks','cut_checks'))
    if report['status']=='finished':expected_matrices.update(f'evaluation/{name}' for name in ('original','base_none','cut_none','base_checks','cut_checks'))
    paths=sorted((out/'matrices').rglob('*.json'))
    need({p.relative_to(out/'matrices').with_suffix('').as_posix() for p in paths}==expected_matrices,'missing or unexpected matrix')
    referenced=set()
    for p in paths:
        matrix=read(p)
        label=p.relative_to(out/'matrices').with_suffix('');split='evaluation' if label.parts[0]=='evaluation' else 'development'
        need(set(matrix)=={c['id'] for c in m['cases'] if c['split']==split},'matrix case coverage differs')
        for k,row in matrix.items():
            if row.get('compilation_error'):
                need(not row['valid'] and row['result'] is None,'compilation failure counted as success')
                app=read(out/'applications'/label/f'{case_map[k]["program"]}.json')
                need('compilation_error' in app,'compilation failure unrecorded')
            else:
                path=(label/k/'result.json').as_posix()
                need(row['result_path']==path and path not in referenced,'matrix reuses or redirects physical evidence')
                need(row==rows_by_path[path],'matrix differs from native evidence');referenced.add(path)
    need(referenced==set(rows_by_path),'unreferenced physical attempt')
    baseline=read(out/'matrices/parity/original.json');split=read(out/'matrices/parity/split.json')
    need(identical(out,baseline,split) and read(out/'parity.json')=={'valid':True,'episodes':12},'initial parity differs')
    scores={}
    for pid,r in records.items():
        variants={name:read(out/'matrices/development'/pid/(name+'.json')) for name in ('base_none','cut_none','base_checks','cut_checks')}
        need(all(r[name]==rows for name,rows in variants.items()),'learning record matrices differ')
        fs={k:fitness(v,baseline) for k,v in variants.items()};parity=identical(out,variants['base_none'],variants['cut_none'])
        score={**fs['cut_checks'],'eligible':bool(parity and fs['cut_checks']['eligible'])}
        need(r['scores']==fs and r['parity']==parity and r['selection_score']==score,'development score/parity differs');scores[pid]=score
    selected=choose(scores);need(read(out/'selection.json')=={'selected':selected,'scores':scores,'pareto_archive':archive(scores)},'selection differs')
    evaluation_scores=None;resources=None;monitor_pairs=None
    if report['status']=='finished':
        need(report['selected']==selected and report['manifest_sha256']==m['sha256'],'final identity differs')
        matrices={k:read(out/'matrices/evaluation'/f'{k}.json') for k in ('original','base_none','cut_none','base_checks','cut_checks')}
        expected={c['id'] for c in m['cases'] if c['split']=='evaluation'}
        need(all(set(rows)==expected for rows in matrices.values()),'held-out coverage differs')
        evaluation_scores={k:fitness(v,matrices['original']) for k,v in matrices.items()}
        need(report['scores']==evaluation_scores,'final evaluation scores differ')
        need(report['evaluation_no_check_parity']==identical(out,matrices['base_none'],matrices['cut_none']),'final physical parity differs')
        by_path={e['path']:e for e in episodes}
        resources={arm:{field:sum(by_path[f'evaluation/{arm}/{k}'][field] or 0 for k in expected)
            for field in ('steps','queries','checks','fired_checks','repairs_invoked')} for arm in matrices}
        monitor_pairs={}
        for checked in ('base_checks','cut_checks'):
            paired=[]
            for k in sorted(expected):
                base=by_path[f'evaluation/base_none/{k}'];check=by_path[f'evaluation/{checked}/{k}']
                paired.append({'case':k,'no_check_success':base['success'],'checked_success':check['success'],
                    'alarm':bool(check['fired_checks']),'repairs_invoked':check['repairs_invoked'],
                    'extra_queries':check['queries']-base['queries'],
                    'identical_actions':read(out/f'evaluation/base_none/{k}/actions.json')==read(out/f'evaluation/{checked}/{k}/actions.json')})
            monitor_pairs[checked]={'gains':sum(not p['no_check_success'] and p['checked_success'] for p in paired),
                'regressions':sum(p['no_check_success'] and not p['checked_success'] for p in paired),
                'no_check_failures_without_alarm':sum(not p['no_check_success'] and not p['alarm'] for p in paired),
                'alarms_on_no_check_successes':sum(p['no_check_success'] and p['alarm'] for p in paired),'pairs':paired}
    else:need(selected is None,'no-eligible declaration differs')
    return {'schema':'boundary-learning-audit-v1','complete_valid':True,'manifest_sha256':m['sha256'],
        'results_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),'transport_auditor_sha256':sha(ROOT/'scripts/report_monitor_factorial.py'),
        'physical_attempts':len(episodes),'invalid_executions':sum(not e['valid'] for e in episodes),'model_attempts':len(models),
        'known_tokens':sum(r['tokens']['total_tokens'] for r in models if r['tokens']),
        'unknown_token_attempts':sum(r['tokens'] is None for r in models),'simulation_steps':sum(e['steps'] or 0 for e in episodes),
        'state_queries':sum(e['queries'] or 0 for e in episodes),'selected':selected,'evaluation_scores':evaluation_scores,
        'evaluation_resources':resources,'monitor_pairs':monitor_pairs,
        'scope':'learned statement placement and program/monitor search, not a completed three-study research program',
        'model_results':models,'episode_rows':episodes}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    try:r=audit(a.root.resolve())
    except Exception as exc:r={'complete_valid':False,'errors':[{'type':type(exc).__name__,'message':str(exc)}],'auditor_sha256':sha(__file__)}
    write_new(a.out,r);print(json.dumps({k:v for k,v in r.items() if k not in ('episode_rows','model_results')}))
    return 0 if r['complete_valid'] else 2


if __name__=='__main__':raise SystemExit(main())
