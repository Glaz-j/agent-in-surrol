"""Qualify runtime suffix metadata and masking through complete native traces."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_native_sources.registry import registered
from repro.recovery_runtime_suffix.compiler import application
from repro.recovery_grasp_tolerance.baseline import BODY, MONITOR
from repro.recovery_gripper_fault.scenarios import specification, transformed_action
from repro.recovery_search import engine, execution_audit
from repro.recovery_motion_progress.analysis import replay, load_events
from repro.recovery_joint_state.compact import logged
from scripts import run_motion_progress_control as baseline
from scripts.run_grasp_refinement_screen import runtime_errors
from scripts.run_recovery_refresh_probe_preflight import semantic_trace
from scripts.run_recovery_fixed_pool import published

SOURCE = ROOT/'runs/recovery-motion-progress-control-v1-20261116'
PARENTS = ROOT/'runs/recovery-fresh-source-replay-v1-20261116/parents'
PROOF = ROOT/'results/recovery-motion-progress-control-v1-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-runtime-suffix-preflight-v1.md'
ARMS = ('context', 'masked')


def implementation():
    files = [Path(__file__), ROOT/'repro/recovery_suffix_context/dependencies.py',
        ROOT/'repro/recovery_joint_state/compact.py', ROOT/'scripts/run_recovery_refresh_probe_preflight.py',
        *sorted((ROOT/'repro/recovery_runtime_suffix').glob('*.py'))]
    return {'progress': baseline.implementation(), 'suffix': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def prerequisite():
    baseline.prerequisite(); m = baseline.verify(SOURCE); proof = verify_seal(read(PROOF))
    if (not proof['complete_accounting'] or not proof['comparison_valid']
            or proof['manifest_sha256'] != m['sha256'] or proof['terminal_sha256'] != sha(SOURCE/'results.json')
            or proof['auditor_sha256'] != sha(baseline.__file__) or len(proof['records']) != 48):
        raise ValueError('complete fixed progress evidence required')
    for path, expected in proof['raw_inputs'].items():
        if sha(SOURCE/path) != expected: raise ValueError('parent raw evidence changed')
    return m


def cases():
    return [c for c in read(SOURCE/'manifest.json')['cases']
        if c['seed'] == 52000 and c['condition_label'] in ('clean', 'fault14')]


def compile_all(ref):
    apps = {}
    with registered(baseline.distribution.direct.replay.MAPPING):
        for pid in sorted({c['program'] for c in cases()}):
            parent = read(PARENTS/f'{pid}.json')
            for arm in ARMS:
                apps[(arm,pid)] = application(parent, ref, body=BODY, monitor=MONITOR, masked=arm=='masked')
    return apps


def prepare(out):
    prerequisite(); selected = cases()
    if len(selected) != 12 or len({c['program'] for c in selected}) != 6:
        raise ValueError('every source, clean/fault14, seed 52000 required')
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    apps = compile_all(ref)
    out.mkdir(parents=True, exist_ok=False)
    for (arm,pid), app in apps.items(): write_new(out/'prepared'/arm/f'{pid}.json', app)
    external = [PROTOCOL, PROOF, SOURCE/'manifest.json', SOURCE/'results.json',
        *[PARENTS/f'{pid}.json' for pid in sorted({c['program'] for c in selected})]]
    write_new(out/'manifest.json', seal({'schema': 'runtime-suffix-preflight-v1',
        'implementation': implementation(), 'ref': ref, 'cases': selected, 'arms': list(ARMS),
        'limits': {'rollout': 24, 'model_call': 0}, 'budget_owner': 'runtime_suffix_preflight_v1',
        'watchdog_s': 240, 'model_timeout_s': 75,
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'scope': 'Read-only source-operation context and masking parity with fixed bodies on every source. No generated policy, source-state repair, efficacy or transfer claim.'}))
    print(json.dumps({'prepared': True, 'compiled_applications': len(apps), 'native_attempts': 24, 'model_calls': 0}), flush=True)


def verify(out, reconstruct=False):
    m = verify_seal(read(out/'manifest.json'))
    if (m['implementation'] != implementation() or m['cases'] != cases() or m['arms'] != list(ARMS)
            or m['limits'] != {'rollout': 24, 'model_call': 0}):
        raise ValueError('frozen context implementation or schedule differs')
    for root, table in ((out,m['inputs']), (ROOT,m['external_inputs'])):
        for path, expected in table.items():
            if sha(root/path) != expected: raise ValueError('frozen input differs')
    if reconstruct:
        for (arm,pid), app in compile_all(m['ref']).items():
            if app != read(out/'prepared'/arm/f'{pid}.json'):
                raise ValueError('context application reconstruction differs')
    return m


def run(out):
    prerequisite(); m = verify(out, True); published(out, 'manifest.json')
    original = engine.run_process
    def process(command,*args,**kwargs):
        if command[1:3] != ['-m','repro.adaptive_monitor.episode']: raise ValueError('unexpected worker')
        return original([*command[:2], 'repro.recovery_motion_progress.episode', *command[3:]], *args, **kwargs)
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        rows = {arm:{} for arm in ARMS}
        with registered(baseline.distribution.direct.replay.MAPPING), patch.object(engine,'specification',specification), patch.object(engine,'run_process',process):
            for arm in ARMS:
                for c in m['cases']:
                    app = read(out/'prepared'/arm/f"{c['program']}.json")
                    rows[arm][c['id']] = engine.execute_one(out,m,c,arm,app['program'],None,ledger)
        write_new(out/'matrix.json', rows)
        write_new(out/'results.json', {'status':'finished','manifest_sha256':m['sha256'],
            'matrix_sha256':sha(out/'matrix.json'),'budget':ledger.summary()})


def audit(out,destination):
    prerequisite(); m=verify(out,True)
    with registered(baseline.distribution.direct.replay.MAPPING), patch.object(execution_audit,'specification',specification), patch.object(execution_audit,'transformed_action',transformed_action):
        snapshot=execution_audit.audit(out,implementation())
    matrix, terminal=read(out/'matrix.json'),read(out/'results.json')
    ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner']).summary()
    if (terminal['status']!='finished' or terminal['manifest_sha256']!=m['sha256']
            or terminal['matrix_sha256']!=sha(out/'matrix.json') or terminal['budget']!=ledger
            or ledger['unsettled'] or ledger['consumed']!=m['limits'] or set(matrix)!=set(ARMS)):
        raise ValueError('complete native accounting required')
    records=[]
    for arm in ARMS:
        if set(matrix[arm])!={c['id'] for c in m['cases']}: raise ValueError('complete case coverage required')
        for c in m['cases']:
            cid=c['id']; row=matrix[arm][cid]; directory=out/arm/cid; reference=SOURCE/'fixed_progress'/cid
            app=read(out/'prepared'/arm/f"{c['program']}.json"); job=read(out/arm/(cid+'-job.json'))
            result=read(directory/'result.json') if (directory/'result.json').exists() else None
            if (job['program']!=app['program'] or job['policy'] is not None or job['case']['seed']!=c['seed']
                    or job['scenario_parameters']!=c['parameters'] or row['result']!=result
                    or row['receipt']!=read(directory/'receipt.json') or row['valid']!=row['receipt']['valid']
                    or row['result_path']!=f'{arm}/{cid}/result.json'):
                raise ValueError('planned attempt differs')
            checks={'native_valid':row['valid']}; errors=runtime_errors(directory)
            if row['valid']:
                old=read(reference/'result.json')
                checks['outcome_cost_initial_parity']=all(result[k]==old[k] for k in
                    ('success','env_steps','public_state_queries','initial_scene_sha256','initial_observation_sha256'))
                checks['all_actions_final_state_parity']=all(read(directory/p)==read(reference/p) for p in ('actions.json','final_state.json'))
                checks['all_public_trace_parity']=semantic_trace(directory)==semantic_trace(reference)
                try:
                    checks['all_progress_decisions_parity']=load_events(directory)==load_events(reference)
                    checks['decisions_replay']=replay(read(directory/'public_trace.json'),load_events(directory))['all_decisions_replayed']
                    events=logged(directory,'MONITOR_EVENT'); previous=logged(reference,'MONITOR_EVENT')
                    without=[{k:v for k,v in e.items() if k!='continuation'} for e in events]
                    checks['original_monitor_events_parity']=without==previous
                    sites=app['runtime_suffix']['sites']
                    checks['actual_runtime_context_matches_source']=all(
                        e.get('continuation')==([False,[]] if arm=='masked' else sites[e['index']]['descriptor'])
                        for e in events)
                except (ValueError,KeyError,TypeError,IndexError) as exc:
                    errors.append({'stage':'runtime_context_replay','error_type':type(exc).__name__})
            checks['runtime_errors_absent']=not errors
            records.append({'arm':arm,'case':cid,'qualified':all(checks.values()),'checks':checks,
                'runtime_errors':errors,'success':result.get('success') if result else None,
                'steps':result.get('env_steps') if result else None,'queries':result.get('public_state_queries') if result else None})
    expected={arm+'/'+c['id'] for arm in ARMS for c in m['cases']}
    if (len(records)!=24 or {r['path'] for r in snapshot['episode_rows']}!=expected
            or len(list(out.rglob('*-job.json')))!=24): raise ValueError('extra or missing execution')
    report=seal({'schema':'runtime-suffix-preflight-audit-v1','complete_accounting':True,
        'all_case_parity':all(r['qualified'] for r in records),'records':records,
        'manifest_sha256':m['sha256'],'terminal_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
        'snapshot':snapshot,'costs':{'native_attempts':24,'model_calls':0,
            'known_steps':sum(r['steps'] or 0 for r in records),'known_queries':sum(r['queries'] or 0 for r in records),
            'unknown_cost_attempts':sum(r['steps'] is None or r['queries'] is None for r in records)},
        'raw_inputs':{p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'scope':m['scope'],'learned_method_admitted':False})
    write_new(destination,report)
    print(json.dumps({k:report[k] for k in ('complete_accounting','all_case_parity','costs')}),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare',action='store_true');g.add_argument('--run',action='store_true');g.add_argument('--audit',type=Path)
    a=p.parse_args();out=a.out.resolve()
    if a.prepare:prepare(out)
    elif a.run:run(out)
    else:audit(out,a.audit.resolve())
