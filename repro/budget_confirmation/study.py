"""Freeze and dispatch 100 matched scenes without changing the selected method."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import random
import sys

from repro.online_methods.study import ROOT, TASKS, read, sha, digest
from repro.online_methods.gepa_adapter import write_new

SCREEN = 'results/native-budget-screen-v1-20261116'
SEEDS = tuple(range(860020, 860030))
ORDER_SEED = 20261116100


def methods():
    return {f'native_{effort}': {'effort': effort, 'candidate': {'operating_policy': ''}}
            for effort in ('high', 'low')}


def matrix():
    rng = random.Random(ORDER_SEED)
    scenes = []
    for task in TASKS:
        firsts = ['native_high', 'native_low'] * 5
        rng.shuffle(firsts)
        scenes.extend((task, seed, first) for seed, first in zip(SEEDS, firsts))
    rng.shuffle(scenes)
    cases = []
    for block, (task, seed, first) in enumerate(scenes):
        order = [first, 'native_low' if first == 'native_high' else 'native_high']
        for position, method in enumerate(order):
            cases.append({'id': f'{task}_s{seed}_{method}', 'task': task, 'seed': seed,
                          'condition': 'clean', 'split': 'budget_confirmation', 'method': method,
                          'scene_block': block, 'within_block_position': position})
    return cases


def sources():
    paths = [*Path(__file__).parent.glob('*.py'), *(ROOT / 'repro/online_methods').glob('*.py'),
             *(ROOT / 'repro/budget_pilot').glob('*.py'),
             ROOT / 'scripts/run_with_local_proxy.py', ROOT / 'repro/paired/process_watchdog.py',
             ROOT / 'scripts/audit_budget_confirmation.py', ROOT / 'scripts/audit_gepa_development.py',
             ROOT / 'scripts/audit_budget_pilot.py']
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(paths)}


def freeze(out, exposure_path):
    from repro.confirmation.protocol import implementation
    from scripts.audit_online_screen import audit
    screen = audit(ROOT / SCREEN / 'protocol.json', ROOT / 'runs/native-budget-screen-v1-20261116')
    if screen != read(ROOT / SCREEN / 'audit.json'):
        raise ValueError('screen audit differs from complete raw evidence')
    comp = screen['comparisons']['native_low']
    if not comp['gate_passed'] or not comp['componentwise_cost_nonincrease']:
        raise ValueError('development evidence does not justify confirmation spending')
    exposure_path = Path(exposure_path).resolve()
    exposure = read(exposure_path)
    if (not exposure['no_matching_local_metadata'] or exposure['matches'] or exposure['errors']
            or not exposure['includes_ignored_and_hidden']
            or exposure['range_start'] > min(SEEDS) or exposure['range_stop_exclusive'] <= max(SEEDS)):
        raise ValueError('fresh-scene inventory is incomplete or has exposure hits')
    value = {'schema': 'native-fixed-budget-confirmation-v1', 'methods': methods(), 'cases': matrix(),
             'sources': sources(), 'native_implementation': implementation(), 'new_episodes': 200,
             'seeds': list(SEEDS), 'scene_order_seed': ORDER_SEED,
             'development': {'audit_path': SCREEN + '/audit.json', 'audit_sha256': sha(ROOT / SCREEN / 'audit.json'),
                             'screen_protocol_sha256': sha(ROOT / SCREEN / 'protocol.json'),
                             'selection': 'fixed low selected before any confirmation scene execution; no new prompt or router'},
             'exposure': {'path': exposure_path.relative_to(ROOT).as_posix(), 'sha256': sha(exposure_path),
                          'inventory_sha256': exposure['inventory_sha256'], 'files_inspected': exposure['files_inspected'],
                          'includes_ignored_and_hidden': True, 'scope': exposure['scope']},
             'limits': {'model_calls_per_episode': 40, 'native_timeout_s': 900, 'outer_timeout_s': 930,
                        'requested_max_tokens': 8192, 'total_episode_cap': 200},
             'order': 'shuffle 100 matched scene blocks; exactly 5 high-first and 5 low-first blocks per task; each pair serial',
             'adoption_gate': {'quality': 'zero new environment OR protocol losses relative to matched high',
                               'efficiency': 'at least 10 percent fewer output tokens; no more total model calls or total input tokens',
                               'cost': 'all reported uncached input, cached input and output buckets known and non-increasing; at least one strictly decreases'},
             'statistics': {'binary_endpoints': ['environment', 'protocol'],
                            'paired_risk_difference': 'low success minus high success; conservative 95 percent interval from Bonferroni simultaneous Clopper-Pearson discordance intervals',
                            'assumption': 'binomial summaries assume independent draws from a common task-mixture distribution; fixed balanced task coverage is also reported by task',
                            'formal_noninferiority_claim': False,
                            'interpretation': 'zero observed new failures is an adoption rule, not proof of zero population success-rate loss',
                            'continuous': 'all attempted costs and times; goal and fixed-horizon endpoints separate; failed goal completion penalized at 900 seconds, raw times retained'},
             'failure_policy': 'retain all attempts; stop on provider/host fault; no automatic retry, resampling, replacement or outcome-dependent task removal',
             'upstream_hard_token_cap_verified': False, 'upstream_internal_attempts_known': False,
             'final_confirmation_test': True, 'cross_environment_test': False}
    value['sha256'] = digest(value)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    write_new(Path(out), value)
    return value


def validate(path):
    from repro.confirmation.protocol import implementation
    value = read(path)
    if value['schema'] != 'native-fixed-budget-confirmation-v1' or value['sha256'] != digest({k: v for k, v in value.items() if k != 'sha256'}):
        raise ValueError('confirmation freeze changed')
    if value['sources'] != sources() or value['native_implementation'] != implementation():
        raise ValueError('confirmation implementation changed')
    if value['cases'] != matrix() or value['methods'] != methods() or value['new_episodes'] != 200:
        raise ValueError('confirmation design changed')
    for relative, checksum in ((value['development']['audit_path'], value['development']['audit_sha256']),
                               (value['exposure']['path'], value['exposure']['sha256'])):
        if sha(ROOT / relative) != checksum:
            raise ValueError('confirmation qualification changed')
    return value


def run(path, out):
    from repro.paired.process_watchdog import run_process
    path, out = Path(path).resolve(), Path(out).resolve()
    frozen = validate(path)
    out.mkdir(parents=True, exist_ok=False)
    write_new(out / 'freeze.json', frozen)
    rows, status = [], 'interrupted'
    try:
        for case in frozen['cases']:
            validate(path)
            folder = out / case['id']
            folder.mkdir()
            dispatch = folder / 'dispatch.json'
            write_new(dispatch, {'case': case, 'freeze': str(path)})
            write_new(folder / 'host_load.json', {'loadavg_before': list(os.getloadavg()) if hasattr(os, 'getloadavg') else None})
            row = {'case': case, 'status': 'claimed', 'result_sha256': None}
            rows.append(row)
            command = [sys.executable, str(ROOT / 'scripts/run_with_local_proxy.py'),
                       'repro.budget_confirmation.episode', '--dispatch', str(dispatch), '--out', str(folder / 'episode')]
            process = run_process(command, ROOT, folder / 'process.log', frozen['limits']['outer_timeout_s'])
            write_new(folder / 'process.json', process)
            result_path = folder / 'episode/result.json'
            if process['timed_out'] or not result_path.exists():
                row['status'] = 'outer_failure'
                break
            result = read(result_path)
            row.update(status=result['status'], result_sha256=sha(result_path), success=result['success'],
                       model_calls=result.get('model_calls'), provider_failed=result['provider_failed'],
                       infrastructure_failed=result['infrastructure_failed'])
            print(json.dumps({'case': case['id'], **{k: v for k, v in row.items() if k != 'case'}}), flush=True)
            if result['provider_failed'] or result['infrastructure_failed'] or process['exit_code'] != 0:
                break
        else:
            status = 'completed'
    finally:
        write_new(out / 'summary.json', {'schema': 'native-fixed-budget-confirmation-summary-v1', 'status': status,
                  'freeze_sha256': frozen['sha256'], 'attempts': rows, 'automatic_replacements': 0})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['freeze', 'run'])
    parser.add_argument('--freeze')
    parser.add_argument('--exposure')
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    if args.mode == 'freeze':
        print(json.dumps({'sha256': freeze(args.out, args.exposure)['sha256']}))
    else:
        run(args.freeze, args.out)
