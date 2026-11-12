"""Evaluate already frozen whole-program controls on the adaptive monitor bank.

This extension never generates or selects programs. Its three 220-case arms use
the exact applications audited in the earlier whole-program transfer study.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal, validate_program
from repro.program_learning.budget import BudgetLedger
from repro.adaptive_monitor.engine import execute_one
from repro.adaptive_monitor.scenarios import ECM, CLEAN, STRONG, NOVEL, specification
from repro.repair_transfer.proposal import ARMS
from repro.paired.suite import suite_lock, TASKS
from scripts.run_adaptive_monitor_factorial import implementation as native_implementation

MONITOR = 'runs/adaptive-monitor-factorial-v1-20261112'
SOURCE = 'runs/repair-transfer-controls-v2-20261112'
SOURCE_AUDIT = 'results/repair-transfer-controls-v2-20261112/final-audit.json'


def implementation():
    return {'native': native_implementation(),
            'control_files': {Path(__file__).relative_to(ROOT).as_posix(): sha(__file__)}}


def check_bank(cases, parents):
    """Require the declared 100 clean + 60 strong + 60 novel physical cases."""
    if set(parents) != set(range(3, 13)) or {p['task'] for p in parents.values()} != set(TASKS):
        raise ValueError('evaluation source/task coverage differs')
    expected = []
    for i, parent in sorted(parents.items()):
        conditions = [('clean', CLEAN)]
        if parent['task'] not in ECM: conditions += [('strong', STRONG), ('novel', NOVEL)]
        for seed in range(1310, 1320):
            for name, parameters in conditions:
                spec = specification(parameters, parent['task'], parent['max_episode_steps'])
                expected.append({'id': f'evaluation-p{i}-s{seed}-{name}', 'split': 'evaluation',
                    'program': i, 'seed': seed, 'condition': spec['condition'], 'condition_group': name,
                    'parameters': parameters, 'cluster': f'p{i}-s{seed}'})
    if cases != expected or len(cases) != 220: raise ValueError('physical evaluation bank differs')


def check_application(parent, app):
    program = app['program']
    validate_program(program)
    for key in ('task', 'source', 'bundle_path', 'bundle_file_sha256', 'source_policy_sha256', 'max_episode_steps'):
        if program[key] != parent[key]: raise ValueError('control source/contract differs: '+key)
    if app['status'] == 'original_fallback':
        if program != parent: raise ValueError('fallback changed original program')
    elif app['status'] == 'generated':
        if program['parent_program_sha256'] != parent['sha256']: raise ValueError('control parent differs')
    else: raise ValueError('unrecognized control disposition')


def summarize(rows, cases):
    def totals(subset):
        values = list(subset)
        return {'episodes': len(values), 'valid': sum(bool(v['valid']) for v in values),
            'successes': sum(bool(v['valid'] and v['result']['success']) for v in values),
            'known_steps': sum((v['result'] or {}).get('env_steps', 0) or 0 for v in values),
            'unknown_steps': sum((v['result'] or {}).get('env_steps') is None for v in values),
            'known_queries': sum((v['result'] or {}).get('public_state_queries', 0) or 0 for v in values),
            'unknown_queries': sum((v['result'] or {}).get('public_state_queries') is None for v in values),
            'known_episode_seconds': sum((v['result'] or {}).get('total_wall_s', 0) or 0 for v in values),
            'unknown_episode_seconds': sum((v['result'] or {}).get('total_wall_s') is None for v in values)}
    if set(rows) != {c['id'] for c in cases}: raise ValueError('matrix coverage differs')
    return {**totals(rows.values()), 'conditions': {name: totals(rows[c['id']] for c in cases if c['condition_group'] == name)
            for name in ('clean', 'strong', 'novel')}}


def prepare(out):
    source, monitor = ROOT/SOURCE, ROOT/MONITOR
    old_audit = read(ROOT/SOURCE_AUDIT)
    if not (old_audit['audit_valid'] and old_audit['complete_valid']
            and old_audit['results_sha256'] == sha(source/'results.json')
            and old_audit['auditor_sha256'] == sha(ROOT/'scripts/report_repair_transfer_controls.py')):
        raise ValueError('current complete control audit required')
    mm = verify_seal(read(monitor/'manifest.json'))
    sm = verify_seal(read(source/'manifest.json'))
    if mm['implementation'] != native_implementation(): raise ValueError('monitor implementation drift')
    parents = {i: read(source/'parents'/f'{i}.json') for i in range(3, 13)}
    cases = [c for c in mm['cases'] if c['split'] == 'evaluation']
    check_bank(cases, parents)
    external = {}
    def register(path):
        external[path.relative_to(ROOT).as_posix()] = sha(path)
    for p in (source/'manifest.json', source/'results.json', source/'evaluation-plan.json',
              monitor/'manifest.json', ROOT/SOURCE_AUDIT, ROOT/'scripts/report_repair_transfer_controls.py'):
        register(p)
    apps = {}
    for i, parent in parents.items():
        if read(monitor/'parents'/f'{i}.json') != parent: raise ValueError('paired source differs')
        validate_program(parent)
        for base in (source, monitor): register(base/'parents'/f'{i}.json')
        for arm in ARMS:
            path = source/'applications'/arm/f'p{i}.json'
            app = read(path)
            check_application(parent, app)
            apps[(arm, i)] = app
            register(path)
    # Freeze the previously paid request costs without reading new monitor outcomes.
    prior_costs = {}
    for arm in ARMS:
        models = [r for r in old_audit['model_results'] if r['path'].startswith('search/'+arm+'/')]
        prior_costs[arm] = {'model_requests': len(models),
            'known_tokens': sum(r['tokens']['total_tokens'] for r in models if r['tokens']),
            'unknown_token_requests': sum(r['tokens'] is None for r in models),
            'model_request_seconds': sum(r['wall_s'] for r in models)}
    out.mkdir(parents=True, exist_ok=False)
    for i, parent in parents.items(): write_new(out/'parents'/f'{i}.json', parent)
    for (arm, i), app in apps.items(): write_new(out/'applications'/arm/f'p{i}.json', app)
    write_new(out/'historical-generation-costs.json', prior_costs)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*.json')}
    m = seal({'schema': 'adaptive-monitor-whole-program-controls-v1', 'implementation': implementation(),
        'inputs': inputs, 'external_inputs': external, 'cases': cases, 'arms': list(ARMS),
        'source_study': SOURCE, 'source_manifest_sha256': sm['sha256'], 'source_audit': SOURCE_AUDIT,
        'monitor_study': MONITOR, 'monitor_manifest_sha256': mm['sha256'],
        'limits': {'rollout': 660, 'model_call': 0}, 'budget_owner': 'adaptive_monitor_controls_v1',
        'workers': 2, 'watchdog_s': 150, 'model_timeout_s': 75,
        'notes': [
            'Post-registration extension: reuse all thirty already audited whole-program controls without any revision, selection, new prompt or model request.',
            'Same ten evaluation source programs and exact 220 scene/perturbation specifications as the expanded adaptive monitor experiment.',
            'Each arm executes all 100 clean, 60 strong and 60 novel-attenuation cases. Invalid runs and task failures retain their slots; no retries.',
            'All thirty applications are fixed before this extension executes. No monitor development or evaluation outcome is read during preparation or execution.',
            'All tasks execute the historical generated whole program, including ECM. Unlike monitor-learning arms, these controls have no special ECM-original fallback unless the historical proposal itself was rejected.',
            'No new baseline executions are charged here. Paired comparison will reuse and verify the monitor original arm after it exists.',
            'Historical generation costs are disclosed separately and not counted as new spending. Memory construction and prior search costs are not equalized across algorithms.',
            'These are whole-program generation/retrieval adaptations, not full ASPIRE or PyRUA-REAL reproductions.',
            'Program source and native task horizon are fixed. Only public native observations are available to executing code; host perturbation metadata is not a policy input.',
            'Two independent studies may run concurrently. Wall-clock episode durations include contention and are descriptive; action/query/token counts are primary resource comparisons.',
            'No monitor-risk claims are made for these non-monitoring controls. Final success is always the independent native task evaluator.']})
    write_new(out/'manifest.json', m)
    print(json.dumps({'prepared': True, 'manifest_sha256': m['sha256'], 'cases_per_arm': len(cases), 'limits': m['limits']}), flush=True)


def dispatch(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation(): raise ValueError('implementation drift')
    for p, h in m['inputs'].items():
        if sha(out/p) != h: raise ValueError('frozen input drift')
    for p, h in m['external_inputs'].items():
        if sha(ROOT/p) != h: raise ValueError('external input drift')
    if json.loads(subprocess.check_output(['git', 'show', 'origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()], cwd=ROOT)) != m:
        raise ValueError('publish protocol before execution')
    check_bank(m['cases'], {i: read(out/'parents'/f'{i}.json') for i in range(3, 13)})
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        scores = {}
        for arm in m['arms']:
            programs = {i: read(out/'applications'/arm/f'p{i}.json')['program'] for i in range(3, 13)}
            def job(c):
                return c['id'], execute_one(out, m, c, 'evaluation/'+arm, programs[c['program']], None, ledger)
            with ThreadPoolExecutor(max_workers=m['workers']) as executor: rows = dict(executor.map(job, m['cases']))
            write_new(out/'matrices/evaluation'/(arm+'.json'), rows)
            scores[arm] = summarize(rows, m['cases'])
            print(json.dumps({'arm_completed': arm, 'summary': scores[arm]}), flush=True)
        write_new(out/'results.json', {'schema': 'adaptive-monitor-whole-program-control-results-v1',
            'status': 'finished', 'manifest_sha256': m['sha256'], 'scores': scores, 'budget': ledger.summary(),
            'historical_generation_costs_sha256': sha(out/'historical-generation-costs.json')})
        print(json.dumps({'finished': True, 'scores': scores}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--run', action='store_true')
    args = p.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT): raise ValueError('output outside repository')
    dispatch(out) if args.run else prepare(out)


if __name__ == '__main__': main()
