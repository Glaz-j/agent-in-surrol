"""All six generated candidate positions on all 48 declared development cases."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,sha,digest,seal,verify_seal,write_new
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_native_sources.registry import registered
from repro.recovery_gripper_fault.scenarios import specification,transformed_action
from repro.recovery_search import engine,execution_audit
from repro.recovery_joint_state.compact import logged
from repro.recovery_motion_progress.analysis import replay,load_events
from repro.recovery_grasp_screen.analysis import compare
from repro.recovery_suffix_screen.analysis import monitor_evidence,rank_pair,qualify_clean_pairs
from scripts import readmit_runtime_suffix_proposals as generation
from scripts import run_motion_progress_control as progress
from scripts.run_grasp_refinement_screen import runtime_errors
from scripts.run_gripper_fault_controls import fault_evidence
from scripts.analyze_grasp_refinement_controls import recovery_witnesses
from scripts.run_recovery_fixed_pool import published

SOURCE=ROOT/'runs/recovery-runtime-suffix-scope-correction-v1-20261116'
PROOF=ROOT/'results/recovery-runtime-suffix-scope-correction-v1-20261116/final-audit.json'
PROTOCOL=ROOT/'docs/recovery-runtime-suffix-screen-v1.md'
FIXED=ROOT/'runs/recovery-motion-progress-control-v1-20261116'
FIXED_PROOF=ROOT/'results/recovery-motion-progress-control-v1-20261116/final-audit.json'
ARMS={f'{branch}-{i}':{'branch':branch,'candidate_index':i}
    for branch in generation.BRANCHES for i in range(2)}


def implementation():
    files=[Path(__file__),ROOT/'repro/recovery_suffix_screen/analysis.py',
        ROOT/'repro/recovery_grasp_screen/analysis.py',ROOT/'scripts/run_grasp_refinement_screen.py',
        ROOT/'scripts/run_gripper_fault_controls.py',ROOT/'scripts/analyze_grasp_refinement_controls.py']
    return {'generation':generation.implementation(),'screen':{p.relative_to(ROOT).as_posix():sha(p) for p in files}}


def prerequisite():
    m=generation.verify(SOURCE);proof=verify_seal(read(PROOF))
    if (not proof['complete_accounting'] or proof['manifest_sha256']!=m['sha256']
            or proof['terminal_sha256']!=sha(SOURCE/'results.json')
            or proof['auditor_sha256']!=sha(generation.__file__)
            or proof['generation_audit']['model_attempts_verified']!=3):
        raise ValueError('complete original generation and scope-correction audit required')
    for path,expected in proof['raw_inputs'].items():
        if sha(SOURCE/path)!=expected:raise ValueError('generation raw evidence drift')
    generation.dataset()
    return m,proof


def applications(m,proof):
    index={(r['branch'],r['candidate_index'],r['program']):r for r in proof['compilations']}
    apps={}
    for arm,spec in ARMS.items():
        result=read(SOURCE/'proposals'/spec['branch']/'result.json')
        for pid in sorted({c['program'] for c in m['cases']}):
            if result['status']!='valid_proposal':
                app={'unsupported':True,'reason':'proposal_not_accepted','proposal_status':result['status']}
            else:
                row=index[(spec['branch'],spec['candidate_index'],pid)]
                if row['status']!='compiled':
                    app={'unsupported':True,'reason':'compilation_rejected','compilation_record':row}
                else:
                    app=read(SOURCE/row['application_path'])
                    if digest(app)!=row['application_digest']:raise ValueError('compiled application drift')
            apps[(arm,pid)]=app
    return apps


def prepare(out):
    m,proof=prerequisite();apps=applications(m,proof)
    count=sum('program' in apps[(a,c['program'])] for a in ARMS for c in m['cases'])
    if len(m['cases'])!=48 or not 0<=count<=288:raise ValueError('complete 288-slot schedule required')
    out.mkdir(parents=True,exist_ok=False)
    for (arm,pid),app in apps.items():write_new(out/'prepared'/arm/f'{pid}.json',app)
    external=[PROTOCOL,PROOF,SOURCE/'manifest.json',SOURCE/'results.json',FIXED_PROOF,
        FIXED/'manifest.json',FIXED/'results.json',progress.PROOF]
    write_new(out/'manifest.json',seal({'schema':'runtime-suffix-primary-screen-v1',
        'implementation':implementation(),'cases':m['cases'],'arms':list(ARMS),'arm_definitions':ARMS,
        'inputs':{p.relative_to(out).as_posix():sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs':{p.relative_to(ROOT).as_posix():sha(p) for p in external},
        'limits':{'rollout':count,'model_call':0},'budget_owner':'runtime_suffix_primary_screen_v1',
        'planned_slots':288,'watchdog_s':240,'model_timeout_s':75,
        'scope':'Complete primary development screen of every frozen candidate position, with unchanged progress middleware. Generated predicates and assigned runtime context; no transfer or final-test claim.'}))
    print(json.dumps({'prepared':True,'planned_slots':288,'native_attempts':count,'unsupported_slots':288-count}),flush=True)


def verify(out,reconstruct=False):
    m=verify_seal(read(out/'manifest.json'))
    if (m['implementation']!=implementation() or m['arms']!=list(ARMS) or m['arm_definitions']!=ARMS
            or m['cases']!=read(SOURCE/'manifest.json')['cases'] or m['planned_slots']!=288):
        raise ValueError('frozen implementation or schedule differs')
    for root,table in ((out,m['inputs']),(ROOT,m['external_inputs'])):
        for path,expected in table.items():
            if sha(root/path)!=expected:raise ValueError('frozen input differs')
    count=sum('program' in read(out/'prepared'/a/f"{c['program']}.json") for a in ARMS for c in m['cases'])
    if m['limits']!={'rollout':count,'model_call':0}:raise ValueError('budget differs from supported cases')
    if reconstruct:
        prior,proof=prerequisite()
        for (arm,pid),app in applications(prior,proof).items():
            if read(out/'prepared'/arm/f'{pid}.json')!=app:raise ValueError('prepared application substituted')
    return m


def run(out):
    m=verify(out,True);published(out,'manifest.json');published(PROOF.parent,PROOF.name)
    original=engine.run_process
    def process(command,*args,**kwargs):
        if command[1:3]!=['-m','repro.adaptive_monitor.episode']:raise ValueError('unexpected worker')
        return original([*command[:2],'repro.recovery_motion_progress.episode',*command[3:]],*args,**kwargs)
    with suite_lock(out):
        ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner'],create=True);hashes={}
        with registered(progress.distribution.direct.replay.MAPPING),patch.object(engine,'specification',specification),patch.object(engine,'run_process',process):
            for arm in ARMS:
                rows={}
                for c in m['cases']:
                    app=read(out/'prepared'/arm/f"{c['program']}.json")
                    rows[c['id']]=engine.execute_one(out,m,c,arm,app['program'],None,ledger) if 'program' in app else app
                write_new(out/'matrices'/f'{arm}.json',rows);hashes[arm]=sha(out/'matrices'/f'{arm}.json')
        write_new(out/'results.json',{'status':'finished','manifest_sha256':m['sha256'],'matrices':hashes,'budget':ledger.summary()})


def audit(out,destination):
    m=verify(out,True)
    with registered(progress.distribution.direct.replay.MAPPING),patch.object(execution_audit,'specification',specification),patch.object(execution_audit,'transformed_action',transformed_action):
        snapshot=execution_audit.audit(out,implementation())
    terminal=read(out/'results.json');ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner']).summary()
    if (terminal['status']!='finished' or terminal['manifest_sha256']!=m['sha256'] or terminal['budget']!=ledger
            or ledger['unsettled'] or ledger['consumed']!=m['limits'] or set(terminal['matrices'])!=set(ARMS)):
        raise ValueError('complete ledger and terminal required')
    records,tables,summaries,coverage=[],{},{},set()
    for arm in ARMS:
        path=out/'matrices'/f'{arm}.json';rows=read(path);table={}
        if sha(path)!=terminal['matrices'][arm] or set(rows)!={c['id'] for c in m['cases']}:
            raise ValueError('complete matrix required')
        for c in m['cases']:
            cid=c['id'];row=rows[cid];app=read(out/'prepared'/arm/f"{c['program']}.json")
            if 'program' not in app:
                if row!=app:raise ValueError('unsupported candidate substituted')
                table[cid]={'supported':False,'valid':False,'success':False,'steps':None,'queries':None}
                records.append({'arm':arm,'case':cid,**table[cid],'rejection':app});continue
            directory=out/arm/cid;job=read(out/arm/(cid+'-job.json'))
            result=read(directory/'result.json') if (directory/'result.json').exists() else None
            expected_case={'id':arm+'/'+cid,'seed':c['seed'],
                'condition':specification(c['parameters'],c['task'],app['program']['max_episode_steps'])['condition']}
            if (job['program']!=app['program'] or job['policy'] is not None or job['case']!=expected_case
                    or job['scenario_parameters']!=c['parameters'] or row['result']!=result
                    or row['receipt']!=read(directory/'receipt.json') or row['valid']!=row['receipt']['valid']
                    or row['result_path']!=f'{arm}/{cid}/result.json'):
                raise ValueError('planned job, receipt or result differs')
            checks={'native_valid':row['valid']};errors=runtime_errors(directory)
            repairs,witnesses,decision,fault=[],[],None,None
            if row['valid']:
                fixed=read(FIXED/'fixed_progress'/cid/'result.json')
                clean_row=rows[c['reference_case']]
                clean_dir=out/arm/c['reference_case']
                clean=read(clean_dir/'result.json') if (clean_dir/'result.json').exists() else None
                clean_errors=runtime_errors(clean_dir)
                checks['paired_clean_native_valid']=bool(clean_row.get('valid') and clean and not clean_errors)
                checks['same_initial']=bool(clean and all(result[k]==fixed[k]==clean[k]
                    for k in ('initial_scene_sha256','initial_observation_sha256')))
                try:
                    fault=fault_evidence(directory,result,c)
                    if c['parameters']['enabled']:
                        actions=read(directory/'actions.json')
                        clean_actions=read(clean_dir/'actions.json') if (clean_dir/'actions.json').exists() else []
                        start=c['parameters']['start']
                        checks['prefault_action_parity']=actions[:start]==clean_actions[:start]
                        checks['first_fault_request']=len(actions)<=start or len(clean_actions)<=start or actions[start]['requested']==clean_actions[start]['requested']
                    if not errors:
                        decision=replay(read(directory/'public_trace.json'),load_events(directory))
                        checks['progress_decisions_replayed']=decision['all_decisions_replayed']
                        events=logged(directory,'MONITOR_EVENT')
                        repairs=monitor_evidence(events,app['runtime_suffix']['sites'],app['runtime_suffix']['masked'])
                        witnesses=recovery_witnesses(directory,repairs)
                        checks['runtime_context_and_repair_limits']=True
                except (ValueError,KeyError,TypeError,IndexError,FileNotFoundError) as exc:
                    errors.append({'stage':'runtime_context_and_recovery_audit','error_type':type(exc).__name__})
            checks['runtime_errors_absent']=not errors
            valid=all(checks.values())
            table[cid]={'supported':True,'valid':valid,'success':bool(valid and result and result['success']),
                'steps':result.get('env_steps') if result else None,'queries':result.get('public_state_queries') if result else None}
            records.append({'arm':arm,'case':cid,**table[cid],
                'actual_environment_success':result.get('success') if result else None,'checks':checks,
                'runtime_errors':errors,'repairs':repairs,'physical_recovery':witnesses,'progress_decisions':decision,'fault':fault})
            coverage.add(arm+'/'+cid)
        qualify_clean_pairs(m['cases'],table,[r for r in records if r['arm']==arm])
        tables[arm]=table
        summaries[arm]={'denominator':48,'attempted':sum(r['supported'] for r in table.values()),
            'unsupported':sum(not r['supported'] for r in table.values()),
            'invalid_executions':sum(r['supported'] and not r['valid'] for r in table.values()),
            'successes':sum(r['success'] for r in table.values()),
            'condition_successes':{label:sum(table[c['id']]['success'] for c in m['cases'] if c['condition_label']==label)
                for label in ('clean','fault14','fault22','fault30')},
            'known_steps':sum(r['steps'] or 0 for r in table.values()),'known_queries':sum(r['queries'] or 0 for r in table.values()),
            'unknown_cost_attempts':sum(r['supported'] and (r['steps'] is None or r['queries'] is None) for r in table.values())}
    if (len(records)!=288 or len(coverage)!=m['limits']['rollout']
            or coverage!={r['path'] for r in snapshot['episode_rows']} or len(list(out.rglob('*-job.json')))!=len(coverage)):
        raise ValueError('missing slot or unaccounted native execution')
    # A clean episode can be native-valid but fail a semantic recovery audit.
    # Such a result must not silently validate the corresponding fault pairing.
    for arm,table in tables.items():
        for c in m['cases']:
            if table[c['id']]['valid'] and not table[c['reference_case']]['valid']:
                raise ValueError('fault pairing depends on an invalid clean control')
    baselines={'full_progress':{r['case']:r for r in verify_seal(read(FIXED_PROOF))['records']},
        'direct_regrasp':progress.baseline_rows(m['cases'])}
    comparisons={a:{b:compare(table,ref) for b,ref in baselines.items()} for a,table in tables.items()}
    selection={}
    for branch in generation.BRANCHES:
        ranking=rank_pair([f'{branch}-0',f'{branch}-1'],tables)
        eligible=[a for a in ranking['ranked'] if comparisons[a]['full_progress']['transfer_screen_warranted']]
        selection[branch]={**ranking,'advancing_candidate':eligible[0] if eligible else None}
    report=seal({'schema':'runtime-suffix-primary-screen-audit-v1','complete_accounting':True,
        'all_executed_cases_valid':all(r['valid'] for r in records if r['supported']),
        'manifest_sha256':m['sha256'],'terminal_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
        'records':records,'summaries':summaries,'comparisons':comparisons,'selection':selection,'snapshot':snapshot,
        'context_blind_treatment_comparison_available':all(
            summaries[f'matched_blind-{i}']['attempted']==48 and summaries[f'matched_blind-{i}']['invalid_executions']==0
            for i in range(2)),
        'missing_branch_interpretation':'Unsupported positions preserve proposal coverage, not physical failure measurements or evidence of a context treatment benefit.',
        'generation_costs':read(PROOF)['generation_audit']['budget'],
        'inherited_costs':read(PROOF)['inherited_costs'],
        'costs':{'native_attempts':len(coverage),'model_calls':0,'planned_slots':288,
            'known_steps':sum(s['known_steps'] for s in summaries.values()),
            'known_queries':sum(s['known_queries'] for s in summaries.values()),
            'unknown_cost_attempts':sum(s['unknown_cost_attempts'] for s in summaries.values())},
        'raw_inputs':{p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'scope':m['scope'],'learned_method_admitted':False})
    write_new(destination,report)
    print(json.dumps({'complete_accounting':True,'summaries':summaries,
        'advancing':{b:s['advancing_candidate'] for b,s in selection.items()},'costs':report['costs']}),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare',action='store_true');g.add_argument('--run',action='store_true');g.add_argument('--audit',type=Path)
    a=p.parse_args();out=a.out.resolve()
    if a.prepare:prepare(out)
    elif a.run:run(out)
    else:audit(out,a.audit.resolve())
