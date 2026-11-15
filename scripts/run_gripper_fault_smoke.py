"""Freeze six paired native attempts to qualify a gripper-only command fault."""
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
from repro.recovery_gripper_fault.scenarios import specification, transformed_action, TASKS
from repro.recovery_search import engine, execution_audit
from scripts import run_fresh_source_replay as replay

SOURCE = ROOT/'runs/recovery-fresh-source-replay-v1-20261116'
PROOF = ROOT/'results/recovery-fresh-source-replay-v1-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-gripper-fault-smoke-v1.md'


def implementation():
    return {'native': replay.implementation(), 'smoke': sha(__file__),
            'fault': {p.relative_to(ROOT).as_posix(): sha(p)
                      for p in sorted((ROOT/'repro/recovery_gripper_fault').glob('*.py'))}}


def planned(prior):
    cases = []
    for original in prior['cases']:
        if original['source'] != 100: continue
        if original['task'] not in TASKS or original['seed'] != 4100:
            raise ValueError('reviewed successful source cohort required')
        for enabled in (False, True):
            cases.append({**original, 'id': original['id']+('-fault' if enabled else '-clean'),
                'reference_case': original['id'],
                'parameters': {'enabled': enabled, 'arm': int(original['task'] == 'BiPegTransfer'),
                               'start': 22, 'duration': 3}})
    if len(cases) != 6: raise ValueError('six-case cohort required')
    return cases


def prepare(out):
    prior = replay.verify(SOURCE); proof = verify_seal(read(PROOF))
    if not (proof['replay_qualification_passed'] and proof['complete_accounting']
            and proof['manifest_sha256'] == prior['sha256']
            and proof['terminal_sha256'] == sha(SOURCE/'results.json')):
        raise ValueError('qualified native source replay required')
    for p, h in proof['raw_inputs'].items():
        if sha(SOURCE/p) != h: raise ValueError('prior replay evidence drift')
    cases = planned(prior)
    for c in cases:
        result = read(SOURCE/'original'/c['reference_case']/'result.json')
        if result['success'] is not True: raise ValueError('clean replay must already succeed')
    out.mkdir(parents=True, exist_ok=False)
    for pid in sorted({c['program'] for c in cases}):
        write_new(out/'parents'/f'{pid}.json', read(SOURCE/'parents'/f'{pid}.json'))
    external = [PROTOCOL, PROOF, SOURCE/'manifest.json', SOURCE/'results.json']
    write_new(out/'manifest.json', seal({'schema': 'gripper-command-fault-smoke-v1',
        'implementation': implementation(), 'cases': cases,
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'limits': {'rollout': 6, 'model_call': 0}, 'budget_owner': 'gripper_fault_smoke_v1',
        'watchdog_s': 240, 'model_timeout_s': 75,
        'scope': 'Gripper command-fault interface qualification; no recovery algorithm claim.'}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation() or m['limits'] != {'rollout': 6, 'model_call': 0}:
        raise ValueError('implementation or budget drift')
    for root, paths in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for p, h in paths.items():
            if sha(root/p) != h: raise ValueError('frozen input drift')
    if m['cases'] != planned(verify_seal(read(SOURCE/'manifest.json'))):
        raise ValueError('case schedule drift')
    for c in m['cases']:
        if read(out/'parents'/f"{c['program']}.json") != read(SOURCE/'parents'/f"{c['program']}.json"):
            raise ValueError('original source changed')
    return m


def run(out):
    m = verify(out)
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original = engine.run_process
        def process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']:
                raise ValueError('unexpected worker')
            return original([*command[:2], 'repro.recovery_gripper_fault.episode', *command[3:]], *args, **kwargs)
        rows = {}
        with registered(replay.MAPPING), patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', process):
            for c in m['cases']:
                rows[c['id']] = engine.execute_one(out, m, c, 'original',
                    read(out/'parents'/f"{c['program']}.json"), None, ledger)
        write_new(out/'matrices/original.json', rows)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
            'matrix_sha256': sha(out/'matrices/original.json'), 'budget': ledger.summary()})


def audit(out, dest):
    m = verify(out)
    proof = verify_seal(read(PROOF))
    for p, h in proof['raw_inputs'].items():
        if sha(SOURCE/p) != h: raise ValueError('prior replay evidence drift')
    with registered(replay.MAPPING), patch.object(execution_audit, 'specification', specification), \
            patch.object(execution_audit, 'transformed_action', transformed_action):
        snapshot = execution_audit.audit(out, implementation())
    terminal = read(out/'results.json'); matrix = read(out/'matrices/original.json')
    ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    expected = {c['id'] for c in m['cases']}
    if (terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']
            or terminal['matrix_sha256'] != sha(out/'matrices/original.json') or terminal['budget'] != ledger
            or ledger['unsettled'] or ledger['consumed'] != m['limits'] or set(matrix) != expected
            or len(list(out.rglob('*-job.json'))) != 6
            or {r['path'] for r in snapshot['episode_rows']} != {'original/'+c for c in expected}):
        raise ValueError('complete attempt accounting required')
    rows = []
    for c in m['cases']:
        cid = c['id']; directory = out/'original'/cid; row = matrix[cid]
        job = read(directory.parent/(cid+'-job.json'))
        result = read(directory/'result.json') if (directory/'result.json').exists() else None
        if (job['program'] != read(out/'parents'/f"{c['program']}.json") or job['policy'] is not None
                or job['case']['seed'] != c['seed'] or job['scenario_parameters'] != c['parameters']
                or row['result'] != result or row['receipt'] != read(directory/'receipt.json')
                or row['valid'] != row['receipt']['valid'] or row['result_path'] != f'original/{cid}/result.json'):
            raise ValueError('matrix/job does not bind planned execution')
        checks = {'native_valid': row['valid']}; observed = None
        if row['valid']:
            actions = read(directory/'actions.json'); events = read(directory/'gripper-fault-events.json')
            observed = read(directory/'gripper-fault-status.json')
            spec = specification(c['parameters'], c['task'], job['program']['max_episode_steps'])
            fault = spec['jaw_override']; arm = fault['arm']
            expected_steps = [a['step'] for a in actions if fault['enabled'] and 22 <= a['step'] < 25]
            checks.update(plan=read(directory/'gripper-fault-plan.json') == fault,
                          event_coverage=[e['step'] for e in events] == expected_steps,
                          goals_unchanged=all(e['goal_unchanged'] and e['goal_before'] == e['goal_after'] for e in events),
                          event_actions=all(e['arm'] == arm and
                              e['requested_jaw'] == actions[e['step']]['requested'][5*arm+4] and
                              e['applied_jaw'] == actions[e['step']]['applied'][5*arm+4] and
                              e['command_changed'] == (e['requested_jaw'] != e['applied_jaw']) for e in events))
            checks['status_matches_events'] = (observed['scheduled'] == fault and
                observed['observed_window_steps'] == len(events) and
                observed['changed_command_steps'] == sum(e['command_changed'] for e in events) and
                observed['holding_loss_steps'] == [e['step'] for e in events
                    if e['before'][arm]['holding'] and not e['after'][arm]['holding']])
            reference = (out/'original'/(c['reference_case']+'-clean') if fault['enabled']
                         else SOURCE/'original'/c['reference_case'])
            other = read(reference/'result.json'); other_actions = read(reference/'actions.json')
            checks['same_initial_state'] = all(result[k] == other[k]
                for k in ('initial_scene_sha256', 'initial_observation_sha256'))
            if fault['enabled']:
                checks['same_pre_fault_actions'] = actions[:22] == other_actions[:22]
                checks['same_first_fault_request'] = (len(actions) <= 22 or len(other_actions) <= 22
                    or actions[22]['requested'] == other_actions[22]['requested'])
            else:
                checks['clean_replay_parity'] = (actions == other_actions and
                    read(directory/'final_state.json') == read(reference/'final_state.json') and
                    replay.semantic_calls(directory/'calls.jsonl') == replay.semantic_calls(reference/'calls.jsonl') and
                    all(result[k] == other[k] for k in ('success', 'env_steps', 'public_state_queries')))
        rows.append({'case': cid, 'checks': checks, 'qualified': all(checks.values()),
                     'success': result.get('success') if result else None,
                     'steps': result.get('env_steps') if result else None,
                     'queries': result.get('public_state_queries') if result else None, 'observed_fault': observed})
    result = seal({'schema': 'gripper-command-fault-smoke-audit-v1',
        'manifest_sha256': m['sha256'], 'auditor_sha256': sha(__file__),
        'terminal_sha256': sha(out/'results.json'), 'complete_accounting': True,
        'interface_qualified': all(r['qualified'] for r in rows), 'rows': rows, 'snapshot': snapshot,
        'raw_inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'scope': 'Interface qualification only; actual holding-loss evidence reported separately; no recovery efficacy claim.'})
    write_new(dest, result)
    print(json.dumps({'interface_qualified': result['interface_qualified'], 'rows': rows}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true')
    g.add_argument('--audit', type=Path); args = p.parse_args(); out = args.out.resolve()
    if args.prepare: prepare(out)
    elif args.run: run(out)
    else: audit(out, args.audit)


if __name__ == '__main__': main()
