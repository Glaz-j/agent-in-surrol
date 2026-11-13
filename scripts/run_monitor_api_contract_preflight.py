"""Frozen 18-execution parity check for the isolated online API transport.

Three PSM programs, clean/strong scenes, and old/abbreviated/native transports.
No model calls; this is execution validation, not algorithm performance evidence.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from repro.program_learning.artifacts import read, write_new, sha, digest, seal, verify_seal, validate_program
from repro.program_learning.budget import BudgetLedger
from repro.paired.process_watchdog import run_process
from repro.paired.suite import suite_lock
from repro.adaptive_monitor.proposal import compile_candidate
from repro.adaptive_monitor.scenarios import CLEAN, STRONG, specification
from repro.adaptive_monitor.evidence import alarms
from repro.monitor_learning.learning import runtime_valid
from repro.monitor_factorial.transport import FactorialTransport
from repro.monitor_api_contract.transport import ContractFactorialTransport, online_system
from repro.efficiency.scenarios import transformed_action
from scripts.run_adaptive_monitor_factorial import implementation as parent_implementation
from scripts.run_monitor_factorial import pair_check

PRIOR = 'runs/adaptive-monitor-factorial-v1-20261112'
ARMS = ('old', 'abbreviated', 'native')
POLICY = {'kind': 'fixed', 'action': 'check', 'max_model_calls': 0}


def implementation():
    files = [Path(__file__).resolve(), *sorted((ROOT/'repro/monitor_api_contract').glob('*.py'))]
    return {'parent': parent_implementation(),
            'api_contract': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def prepare(out):
    out.mkdir(parents=True, exist_ok=False)
    source = ROOT/PRIOR/'evaluation-plan.json'
    candidate = read(source)['random_search']['candidate']
    write_new(out/'candidate.json', candidate)
    external = {source.relative_to(ROOT).as_posix(): sha(source)}
    reference = {'kind': 'posthoc_transport_parity', 'path': source.relative_to(ROOT).as_posix(), 'sha256': sha(source)}
    cases = []
    for pid in range(3):
        path = ROOT/PRIOR/'parents'/f'{pid}.json'
        parent = read(path)
        external[path.relative_to(ROOT).as_posix()] = sha(path)
        write_new(out/'parents'/f'{pid}.json', parent)
        write_new(out/'applications'/f'{pid}.json', compile_candidate(parent, candidate, reference))
        for condition, parameters in (('clean', CLEAN), ('strong', STRONG)):
            cases.append({'id': f'p{pid}-s1470-{condition}', 'program': pid, 'seed': 1470,
                          'condition_group': condition, 'parameters': parameters})
    m = seal({'schema': 'monitor-api-contract-preflight-v1', 'implementation': implementation(),
              'cases': cases, 'arms': list(ARMS), 'policy': POLICY, 'candidate_ref': reference,
              'inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*.json'))},
              'external_inputs': external, 'limits': {'rollout': 18, 'model_call': 0},
              'budget_owner': 'monitor_api_contract_preflight_v1', 'workers': 2,
              'watchdog_s': 180, 'model_timeout_s': 75,
              'scope': 'Post-hoc native execution parity only. All transports receive the same compiled historical candidate and fixed checks. No model generation, learning, selection or performance claim.'})
    write_new(out/'manifest.json', m)
    print(json.dumps({'prepared': True, 'manifest_sha256': m['sha256'], 'limits': m['limits']}), flush=True)


def verify_inputs(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation(): raise ValueError('implementation drift')
    for path, expected in m['inputs'].items():
        if sha(out/path) != expected: raise ValueError('frozen input drift: '+path)
    for path, expected in m['external_inputs'].items():
        if sha(ROOT/path) != expected: raise ValueError('external input drift: '+path)
    return m


def execute_one(out, m, arm, case, ledger):
    program = read(out/'applications'/f"{case['program']}.json")['program']
    spec = specification(case['parameters'], program['task'], program['max_episode_steps'])
    dest = out/'evaluation'/arm/case['id']
    physical_case = {'id': dest.relative_to(out).as_posix(), 'seed': case['seed'], 'condition': spec['condition']}
    claim = ledger.claim('rollout', digest({'program': program['sha256'], 'case': physical_case,
                                          'policy': POLICY, 'scenario_sha256': digest(spec), 'arm': arm}))
    job = {'program': program, 'case': physical_case, 'policy': POLICY, 'scenario_parameters': case['parameters'],
           'implementation': m['implementation'], 'manifest_sha256': m['sha256'], 'claim': claim,
           'out': dest.relative_to(ROOT).as_posix(), 'budget_path': (out/'budget').relative_to(ROOT).as_posix(),
           'budget_limits': m['limits'], 'budget_owner': m['budget_owner'], 'model_timeout_s': m['model_timeout_s']}
    if arm != 'old': job['contract_mode'] = arm
    jp = dest.parent/(dest.name+'-job.json')
    write_new(jp, job)
    worker = 'repro.adaptive_monitor.episode' if arm == 'old' else 'repro.monitor_api_contract.episode'
    process = run_process([sys.executable, '-m', worker, '--job', str(jp)], ROOT, dest/'process.log', m['watchdog_s'])
    write_new(dest/'process.json', process)
    result = read(dest/'result.json') if (dest/'result.json').exists() else None
    valid = runtime_valid(dest, result, process)
    receipt = {'job_sha256': sha(jp), 'process_sha256': sha(dest/'process.json'),
               'result_sha256': sha(dest/'result.json') if result else None, 'valid': valid}
    write_new(dest/'receipt.json', receipt)
    ledger.settle(claim, status=('completed' if result['success'] else 'task_failure') if valid else 'runtime_error',
                  evidence_sha256=sha(dest/'receipt.json'),
                  costs={key: result.get(key) if result else None for key in ('env_steps', 'public_state_queries', 'total_wall_s')})
    print(json.dumps({'arm': arm, 'case': case['id'], 'valid': valid, 'success': result.get('success') if result else None}), flush=True)
    return case['id'], {'result': result, 'valid': valid, 'receipt': receipt,
                        'result_path': (dest/'result.json').relative_to(out).as_posix()}


def run(out):
    with suite_lock(out):
        m = verify_inputs(out)
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        for arm in ARMS:
            with ThreadPoolExecutor(max_workers=m['workers']) as pool:
                rows = dict(pool.map(lambda case: execute_one(out, m, arm, case, ledger), m['cases']))
            write_new(out/'matrices'/f'{arm}.json', rows)
        write_new(out/'results.json', {'status': 'finished', 'budget': ledger.summary()})


def replay_no_models(dest, job, arm):
    transcript = read(dest/'native_runtime/messages.json')
    assert not list((dest/'allocation/models').glob('*'))
    with tempfile.TemporaryDirectory(prefix='api-contract-audit-') as directory:
        options = {} if arm == 'old' else {'contract_mode': arm}
        cls = FactorialTransport if arm == 'old' else ContractFactorialTransport
        transport = cls(job['program'], POLICY, Path(directory)/'allocation', None, **options)
        for index, message in enumerate(transcript):
            if message.get('role') != 'assistant': continue
            _, response = transport('', {'messages': transcript[:index]}, job['model_timeout_s'])
            assert response['choices'][0]['message'] == message
        assert transport.summary() == read(dest/'allocation-summary.json')
        assert transport.journal.read_bytes() == (dest/'allocation/dispatch.jsonl').read_bytes()
        for folder in ('decisions', 'support'):
            assert {p.name: read(p) for p in (transport.out/folder).glob('*.json')} == {
                p.name: read(p) for p in (dest/'allocation'/folder).glob('*.json')}
        if arm != 'old':
            assert read(transport.out/'api-contract.json') == read(dest/'allocation/api-contract.json')


def audit(out):
    m = verify_inputs(out)
    result = read(out/'results.json')
    assert result['status'] == 'finished'
    ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    assert ledger == result['budget'] and ledger['consumed'] == m['limits'] and ledger['unsettled'] == 0
    entries = {x['claim']['sha256']: x for x in ledger['attempts']}
    seen = set()
    matrices = {arm: read(out/'matrices'/f'{arm}.json') for arm in ARMS}
    for pid in range(3):
        app = compile_candidate(read(out/'parents'/f'{pid}.json'), read(out/'candidate.json'), m['candidate_ref'])
        assert app == read(out/'applications'/f'{pid}.json')
        validate_program(app['program'], verify_native=True)
    rows_out = []
    for arm, rows in matrices.items():
        assert set(rows) == {c['id'] for c in m['cases']}
        for case in m['cases']:
            dest = out/'evaluation'/arm/case['id']
            jp = dest.parent/(dest.name+'-job.json')
            job = read(jp)
            claim = verify_seal(job['claim'])
            entry = entries[claim['sha256']]
            assert claim['sha256'] not in seen
            seen.add(claim['sha256'])
            program = read(out/'applications'/f"{case['program']}.json")['program']
            spec = specification(case['parameters'], program['task'], program['max_episode_steps'])
            physical_case = {'id': dest.relative_to(out).as_posix(), 'seed': case['seed'], 'condition': spec['condition']}
            expected_job = {'program': program, 'case': physical_case, 'policy': POLICY, 'scenario_parameters': case['parameters'],
                            'implementation': m['implementation'], 'manifest_sha256': m['sha256'], 'claim': claim,
                            'out': dest.relative_to(ROOT).as_posix(), 'budget_path': (out/'budget').relative_to(ROOT).as_posix(),
                            'budget_limits': m['limits'], 'budget_owner': m['budget_owner'], 'model_timeout_s': m['model_timeout_s']}
            if arm != 'old': expected_job['contract_mode'] = arm
            assert job == expected_job and claim['proposal_sha256'] == digest({
                'program': program['sha256'], 'case': physical_case, 'policy': POLICY, 'scenario_sha256': digest(spec), 'arm': arm})
            actual, process = read(dest/'result.json'), read(dest/'process.json')
            valid = runtime_valid(dest, actual, process)
            receipt = {'job_sha256': sha(jp), 'process_sha256': sha(dest/'process.json'),
                       'result_sha256': sha(dest/'result.json'), 'valid': valid}
            assert receipt == read(dest/'receipt.json') == rows[case['id']]['receipt']
            assert rows[case['id']] == {'result': actual, 'valid': valid, 'receipt': receipt,
                                       'result_path': (dest/'result.json').relative_to(out).as_posix()}
            assert entry['receipt']['evidence_sha256'] == sha(dest/'receipt.json')
            assert entry['receipt']['costs'] == {key: actual[key] for key in ('env_steps', 'public_state_queries', 'total_wall_s')}
            assert entry['receipt']['status'] == (('completed' if actual['success'] else 'task_failure') if valid else 'runtime_error')
            assert valid, str(dest)
            for path, expected in actual['evidence_sha256'].items(): assert sha(dest/path) == expected, path
            assert read(dest/'program.json') == program and actual['program_sha256'] == program['sha256']
            assert read(dest/'scenario.json') == spec and actual['scenario_sha256'] == digest(spec)
            assert read(dest/'implementation.json') == m['implementation'] and actual['implementation_sha256'] == digest(m['implementation'])
            assert actual['id'] == physical_case['id'] and actual['seed'] == case['seed']
            assert actual['model_calls'] == actual['model_tokens'] == 0
            actions = read(dest/'actions.json')
            assert len(actions) == actual['env_steps'] <= program['max_episode_steps']
            assert [x['step'] for x in actions] == list(range(len(actions)))
            for action in actions: assert np.array_equal(transformed_action(action['requested'], action['step'], spec), action['applied'])
            assert actual['public_state_queries'] == sum(x['name'] == 'view_env_state' for x in read(dest/'public_trace.json'))
            if arm != 'old':
                contract = read(dest/'allocation/api-contract.json')
                assert contract['system_text'] == online_system(arm)
                assert contract['system_sha256'] == hashlib.sha256(contract['system_text'].encode()).hexdigest()
                assert actual['contract_mode'] == arm
            replay_no_models(dest, job, arm)
            evidence = alarms(dest)
            assert evidence['unknown_monitor_results'] == 0
            rows_out.append({'arm': arm, 'case': case['id'], 'success': actual['success'],
                             'steps': actual['env_steps'], 'queries': actual['public_state_queries'],
                             'repair_invocations': evidence['repair_invocations'],
                             'intervention_steps': sum(x['steps'] for x in evidence['events'])})
    assert seen == set(entries)
    for case in m['cases']:
        base = out/'evaluation/old'/case['id']
        reference = matrices['old'][case['id']]['result']
        for arm in ARMS[1:]:
            dest = out/'evaluation'/arm/case['id']
            actual = matrices[arm][case['id']]['result']
            pair_check(reference, actual)
            assert all(reference[k] == actual[k] for k in ('success', 'env_steps', 'public_state_queries'))
            assert all(read(base/name) == read(dest/name) for name in ('actions.json', 'final_state.json'))
            assert alarms(base) == alarms(dest)
    return {'schema': 'monitor-api-contract-preflight-audit-v1', 'audit_valid': True,
            'manifest_sha256': m['sha256'], 'auditor_sha256': sha(__file__),
            'native_executions': 18, 'invalid_executions': 0, 'new_model_requests': 0,
            'physical_query_and_intervention_parity': True, 'episodes': rows_out,
            'scope': m['scope']}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('action', choices=('prepare', 'run', 'audit'))
    p.add_argument('--report', type=Path)
    args = p.parse_args()
    out = args.root.resolve()
    if args.action == 'prepare': prepare(out)
    elif args.action == 'run': run(out)
    else:
        if args.report is None: p.error('--report is required for audit')
        report = audit(out)
        write_new(args.report, report)
        print(json.dumps({k: v for k, v in report.items() if k != 'episodes'}))


if __name__ == '__main__': main()
