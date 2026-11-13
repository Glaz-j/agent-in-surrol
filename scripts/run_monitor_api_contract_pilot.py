"""Matched online-repair documentation probes on two new initial seeds.

Engineering diagnostic only: frozen historical joint candidate, paid full-prefix
controls, then one model intervention at the same public checkpoint per prompt.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, digest, seal, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.paired.process_watchdog import run_process
from repro.paired.suite import suite_lock
from repro.adaptive_monitor.proposal import compile_candidate
from repro.adaptive_monitor.scenarios import STRONG, MIXED, specification
from repro.monitor_learning.learning import runtime_valid
from scripts.run_monitor_factorial import NONE, points, select_points
from scripts.run_monitor_api_contract_preflight import implementation as base_implementation

PRIOR = 'runs/adaptive-monitor-factorial-v1-20261112'
ARMS = ('abbreviated', 'native')
SEEDS = (1500, 1501)


def implementation():
    files = [Path(__file__).resolve(), ROOT/'scripts/report_monitor_api_contract_pilot.py']
    return {'preflight': base_implementation(), 'pilot': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def prepare(out):
    audit_path = ROOT/'results/monitor-api-contract-preflight-v1-20261113/final-audit.json'
    audit = read(audit_path)
    if not (audit['audit_valid'] and audit['physical_query_and_intervention_parity']):
        raise ValueError('native parity prerequisite failed')
    out.mkdir(parents=True, exist_ok=False)
    prior_manifests = {}
    for path in sorted((ROOT/'runs').glob('*/manifest.json')):
        data = read(path)
        if any(isinstance(case, dict) and case.get('seed') in SEEDS for case in data.get('cases', [])):
            raise ValueError('pilot seed already used in a root manifest: '+str(path))
        prior_manifests[path.relative_to(ROOT).as_posix()] = sha(path)
    write_new(out/'seed-inventory.json', {'checked_root_manifests': prior_manifests,
                                       'seeds': list(SEEDS), 'matching_case_seeds': [],
                                       'scope': 'Explicit seed fields in cases of the checked root manifests only; not a claim of no prior researcher task exposure.'})
    source = ROOT/PRIOR/'search/joint/selection.json'
    selected = read(source)['selected']
    record_path = ROOT/PRIOR/'learning/joint'/selected/'record.json'
    candidate = read(record_path)['candidate']
    assert candidate['pair']['id'] == selected
    write_new(out/'candidate.json', candidate)
    external = {p.relative_to(ROOT).as_posix(): sha(p) for p in (audit_path, source, record_path)}
    reference = {'kind': 'frozen_joint_candidate_documentation_probe', 'path': record_path.relative_to(ROOT).as_posix(),
                 'sha256': sha(record_path)}
    cases = []
    for pid in range(3):
        path = ROOT/PRIOR/'parents'/f'{pid}.json'
        parent = read(path)
        external[path.relative_to(ROOT).as_posix()] = sha(path)
        write_new(out/'parents'/f'{pid}.json', parent)
        write_new(out/'applications'/f'{pid}.json', compile_candidate(parent, candidate, reference))
        for seed in SEEDS:
            for condition, parameters in (('strong', STRONG), ('mixed', MIXED)):
                cases.append({'id': f'p{pid}-s{seed}-{condition}', 'program': pid, 'seed': seed,
                              'condition_group': condition, 'parameters': parameters})
    manifest = seal({'schema': 'monitor-api-contract-pilot-v1', 'implementation': implementation(),
                     'cases': cases, 'arms': list(ARMS), 'candidate_ref': reference,
                     'inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*.json'))},
                     'external_inputs': external, 'limits': {'rollout': 36, 'model_call': 24},
                     'budget_owner': 'monitor_api_contract_pilot_v1', 'control_workers': 2,
                     'watchdog_s': 180, 'model_timeout_s': 75,
                     'checkpoint_rule': 'select_points(control public checkpoints, 1): allowed, remaining >= 6, empty-held flag then unmet target then lowest index',
                     'request_order': 'sequential within case; abbreviated/native for even case index, native/abbreviated for odd index',
                     'scope': 'Post-hoc engineering diagnostic. Same historical joint code, same paid full-prefix control and public checkpoint for both prompts. Full API documentation varies, not only one bound. No learned-allocator or A+B performance claim. Fresh listed initial seeds do not erase prior task exposure.',
                     'failure_policy': 'Every attempted request consumes a slot; no retries, output repair or argument clamping. No eligible control checkpoint means both arms run with no intervention and remain in the case denominator. All paid prefix/suffix executions count.'})
    write_new(out/'manifest.json', manifest)
    print(json.dumps({'prepared': True, 'manifest_sha256': manifest['sha256'], 'limits': manifest['limits'],
                      'cases': len(cases), 'checked_root_manifests': len(prior_manifests)}), flush=True)


def verify_inputs(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation(): raise ValueError('implementation drift')
    for path, expected in m['inputs'].items():
        if sha(out/path) != expected: raise ValueError('frozen input drift: '+path)
    for path, expected in m['external_inputs'].items():
        if sha(ROOT/path) != expected: raise ValueError('external input drift: '+path)
    return m


def execute_one(out, m, label, case, policy, mode, ledger):
    program = read(out/'applications'/f"{case['program']}.json")['program']
    spec = specification(case['parameters'], program['task'], program['max_episode_steps'])
    dest = out/label/case['id']
    physical_case = {'id': dest.relative_to(out).as_posix(), 'seed': case['seed'], 'condition': spec['condition']}
    claim = ledger.claim('rollout', digest({'program': program['sha256'], 'case': physical_case,
                                          'policy': policy, 'scenario_sha256': digest(spec)}))
    job = {'program': program, 'case': physical_case, 'policy': policy, 'scenario_parameters': case['parameters'],
           'contract_mode': mode, 'implementation': m['implementation'], 'manifest_sha256': m['sha256'], 'claim': claim,
           'out': dest.relative_to(ROOT).as_posix(), 'budget_path': (out/'budget').relative_to(ROOT).as_posix(),
           'budget_limits': m['limits'], 'budget_owner': m['budget_owner'], 'model_timeout_s': m['model_timeout_s']}
    jp = dest.parent/(dest.name+'-job.json')
    write_new(jp, job)
    process = run_process([sys.executable, '-m', 'repro.monitor_api_contract.episode', '--job', str(jp)],
                          ROOT, dest/'process.log', m['watchdog_s'])
    write_new(dest/'process.json', process)
    result = read(dest/'result.json') if (dest/'result.json').exists() else None
    valid = runtime_valid(dest, result, process)
    models = [read(p) for p in sorted((dest/'allocation/models').glob('*/result.json'))]
    wall = sum(v['wall_s'] for v in models) if result and len(models) == result['model_calls'] else None
    receipt = {'job_sha256': sha(jp), 'process_sha256': sha(dest/'process.json'),
               'result_sha256': sha(dest/'result.json') if result else None, 'valid': valid,
               'model_result_hashes': {p.relative_to(dest).as_posix(): sha(p) for p in sorted((dest/'allocation/models').glob('*/result.json'))}}
    write_new(dest/'receipt.json', receipt)
    ledger.settle(claim, status=('completed' if result['success'] else 'task_failure') if valid else 'runtime_error',
                  evidence_sha256=sha(dest/'receipt.json'), costs={
                      'env_steps': result.get('env_steps') if result else None,
                      'public_state_queries': result.get('public_state_queries') if result else None,
                      'episode_wall_s_including_model_wait': result.get('total_wall_s') if result else None})
    print(json.dumps({'label': label, 'case': case['id'], 'valid': valid,
                      'success': result.get('success') if result else None, 'model_calls': len(models)}), flush=True)
    return case['id'], {'result': result, 'valid': valid, 'receipt': receipt, 'model_wall_s': wall,
                        'result_path': (dest/'result.json').relative_to(out).as_posix()}


def selected_policy(point):
    return NONE if point is None else {'kind': 'probe', 'checkpoint': point['index'], 'action': 'model', 'max_model_calls': 1}


def run(out):
    with suite_lock(out):
        m = verify_inputs(out)
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        with ThreadPoolExecutor(max_workers=m['control_workers']) as pool:
            controls = dict(pool.map(lambda case: execute_one(out, m, 'control', case, NONE, 'abbreviated', ledger), m['cases']))
        write_new(out/'matrices/control.json', controls)
        selected = {}
        for case in m['cases']:
            candidates = select_points(points(out, controls[case['id']]), 1)
            selected[case['id']] = candidates[0] if candidates else None
        write_new(out/'checkpoint-selection.json', selected)
        rows = {arm: {} for arm in ARMS}
        for index, case in enumerate(m['cases']):
            policy = selected_policy(selected[case['id']])
            for arm in (ARMS if index % 2 == 0 else ARMS[::-1]):
                cid, row = execute_one(out, m, 'evaluation/'+arm, case, policy, arm, ledger)
                rows[arm][cid] = row
        for arm in ARMS: write_new(out/'matrices'/f'{arm}.json', rows[arm])
        write_new(out/'results.json', {'status': 'finished', 'budget': ledger.summary()})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('action', choices=('prepare', 'run'))
    args = p.parse_args()
    if args.action == 'prepare': prepare(args.root.resolve())
    else: run(args.root.resolve())


if __name__ == '__main__': main()
