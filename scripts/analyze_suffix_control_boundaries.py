"""Locate exact shared observable prefixes without claiming intervention labels."""
import argparse
import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, seal, verify_seal, write_new
from scripts.analyze_suffix_control_context import analyze as context_analysis, RUN, PROOF
from scripts.run_suffix_pair_controls import ARMS
from scripts.run_recovery_refresh_probe_preflight import semantic_trace
from scripts.analyze_grasp_refinement_controls import recovery_witnesses


def shared_boundary(episodes):
    """Require complete trace equality before the first differing public call."""
    if len(episodes) < 2:
        raise ValueError('at least two full episodes required')
    traces = [e['trace'] for e in episodes]
    index = 0
    while all(index < len(t) for t in traces) and all(t[index] == traces[0][index] for t in traces):
        index += 1
    common = traces[0][:index]
    result = {'shared_public_prefix_length': index, 'shared_public_prefix_sha256': digest(common),
              'shared_prefix_queries': sum(e['name'] == 'view_env_state' for e in common),
              'matched_observable_boundary': False}
    if any(index == len(t) for t in traces):
        result['status'] = ('identical_complete_public_traces' if all(index == len(t) for t in traces)
                            else 'one_or_more_traces_exhausted')
        return result
    states = [t[index]['before'] for t in traces]
    if any(not s or len({x['step'] for x in s}) != 1 or
           any(type(x['step']) is not int or x['step'] < 0 for x in s) for s in states):
        raise ValueError('one nonnegative shared physical clock per episode required')
    steps = [s[0]['step'] for s in states]
    prefixes = []
    for episode, step in zip(episodes, steps):
        actions = episode['actions']
        if len(actions) < step or any(a['step'] != i for i, a in enumerate(actions[:step])):
            raise ValueError('physical prefix must cover every executed step')
        prefixes.append(actions[:step])
    initial = [(e['initial_scene_sha256'], e['initial_observation_sha256']) for e in episodes]
    checks = {'same_initial_scene_and_observation': all(x == initial[0] for x in initial),
              'same_clock': len(set(steps)) == 1,
              'same_public_boundary_states': all(s == states[0] for s in states),
              'same_requested_and_applied_action_prefix': all(p == prefixes[0] for p in prefixes)}
    result.update(status='first_public_trace_difference', checks=checks, steps=steps,
                  matched_observable_boundary=all(checks.values()),
                  boundary_state_sha256=[digest(s) for s in states],
                  physical_prefix_sha256=[digest(p) for p in prefixes],
                  next_calls=[{'name': t[index]['name'], 'arguments': t[index]['arguments']} for t in traces])
    return result


def analyze():
    context = context_analysis()  # Complete audit, implementation, and all raw hashes.
    proof = verify_seal(read(PROOF)); manifest = verify_seal(read(RUN/'manifest.json'))
    if not proof['comparison_valid']:
        raise ValueError('complete valid controller study required')
    episodes, physical = {}, []
    for row in proof['records']:
        directory = RUN/row['arm']/row['case']; native = read(directory/'result.json')
        episodes[row['arm'], row['case']] = {
            'trace': semantic_trace(directory), 'actions': read(directory/'actions.json'),
            'initial_scene_sha256': native['initial_scene_sha256'],
            'initial_observation_sha256': native['initial_observation_sha256']}
        physical.append({'arm': row['arm'], 'case': row['case'],
                         'qualified_success': row['qualified_success'],
                         'recoveries': recovery_witnesses(directory, row['repairs'])})
    if len(episodes) != 64:
        raise ValueError('complete unique 64-slot inventory required')
    records = []
    for pair in sorted({c['pair'] for c in manifest['cases']}):
        for condition in ('clean', 'fault'):
            for arms in [(a,) for a in ARMS]+list(itertools.combinations(ARMS, 2)):
                keys = [(a, pair+'-'+v+'-'+condition) for a in arms for v in ('snapshot', 'inline')]
                records.append({'pair': pair, 'condition': condition, 'controllers': list(arms),
                                'episodes': [list(k) for k in keys],
                                **shared_boundary([episodes[k] for k in keys]),
                                'matched_local_intervention_established': False})
    return seal({'schema': 'suffix-controls-observable-prefix-boundaries-v1',
                 'script_sha256': sha(__file__), 'primary_audit_sha256': sha(PROOF),
                 'recovery_witness_implementation_sha256': sha(ROOT/'scripts/analyze_grasp_refinement_controls.py'),
                 'context_analysis_sha256': context['sha256'], 'records': records,
                 'physical_recovery_witnesses': physical,
                 'new_native_attempts': 0, 'new_model_calls': 0,
                 'scope': 'All four same-controller variant pairs and six two-controller quartets per source/condition. '
                          'Exact public execution prefixes and requested/applied actions are audit evidence only. '
                          'A first differing call need not be a recovery decision; equality here does not isolate '
                          'one repair, establish equal hidden program memory, or identify the optimal repair. '
                          'No source selection, new intervention labels, or transfer claim is made.'})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); report = analyze(); write_new(args.out, report)
    print(json.dumps({'comparisons': len(report['records']), 'matching_observable_boundaries': sum(
        r['matched_observable_boundary'] for r in report['records']), 'new_native_attempts': 0}), flush=True)


if __name__ == '__main__': main()
